"""Pull chain data and write data/snapshot.json. Runs in GitHub Actions, one job per chain.

python scripts/pull.py --only ethereum --out data/readings     # one chain, one file
python scripts/pull.py --combine data/readings                 # merge files, refresh the fund page
python scripts/pull.py                                         # everything in one go (slow)
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from recon import fund_book  # noqa: E402
from recon.sources.allium import allium_reading  # noqa: E402
from recon.sources.public import read_deployment  # noqa: E402

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(cfg: dict, args) -> list[dict]:
    start_ts = int(datetime.strptime(args.since, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
    out = []
    for dep in cfg["deployments"]:
        if args.only and dep["chain"] not in args.only:
            continue
        r = allium_reading(dep, start_ts) if args.source == "allium" else read_deployment(dep, start_ts)
        r["read_at"] = NOW
        n = len(r.get("events", []))
        how, err = r.get("events_from", ""), r.get("error", "")
        print(f"{dep['chain']:10} {r['status']:12} supply={r.get('supply')} events={n} {r.get('seconds', '')}s {how} {err}")
        out.append(r)
    return out


def fund_page(cfg: dict) -> dict:
    book_path = ROOT / "data/fund_book.csv"
    try:
        req = urllib.request.Request(cfg["fund"]["source"], headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print("fund page fetch failed:", e)
        return {"error": str(e)[:300]}
    (ROOT / "data/raw").mkdir(exist_ok=True)
    (ROOT / "data/raw/fund_page.html").write_text(html)
    row = fund_book.parse_page(html)
    print("fund page:", row or "layout not recognised; no row added")
    if row:
        rows = fund_book.load(book_path)
        if row["date"] not in {r["date"] for r in rows}:
            row.update(source=cfg["fund"]["source"], captured=NOW[:10])
            fund_book.save(book_path, rows + [row])
    flows = fund_book.parse_flows(html)
    if flows:
        path = ROOT / "data/fund_flows.csv"
        known = fund_book.load_flows(path)
        have = {r["date"] for r in known}
        new = [dict(f, source=cfg["fund"]["source"], captured=NOW[:10]) for f in flows if f["date"] not in have]
        fund_book.save_flows(path, known + new)
        print(f"fund flows: {len(flows)} rows on the page, {len(new)} new")
    return {"parsed": row, "flow_rows": len(flows), "bytes": len(html)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="public", choices=["public", "allium"])
    ap.add_argument("--since", default="2023-10-01", help="history start for node reads; the fund launched 2023-11-07")
    ap.add_argument("--only", nargs="*", help="chains to read (default: all listed)")
    ap.add_argument("--out", help="write one file per chain into this folder instead of a snapshot")
    ap.add_argument("--combine", help="merge the per-chain files in this folder into data/snapshot.json")
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "recon/fund.yml").read_text())

    if args.combine:
        files = {p.stem: json.loads(p.read_text()) for p in Path(args.combine).rglob("*.json")}
        readings = []
        for dep in cfg["deployments"]:
            r = files.get(dep["chain"]) or {"chain": dep["chain"], "status": "error", "error": "no reading file (job failed or timed out)"}
            readings.append(r)
    else:
        readings = read(cfg, args)
        if args.out:
            Path(args.out).mkdir(parents=True, exist_ok=True)
            for r in readings:
                (Path(args.out) / f"{r['chain']}.json").write_text(json.dumps(r))
            return 0

    snap = {"fetched_at": NOW, "source": args.source, "fund": cfg["fund"], "readings": readings}
    snap["fund_page"] = fund_page(cfg)
    (ROOT / "data/snapshot.json").write_text(json.dumps(snap, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
