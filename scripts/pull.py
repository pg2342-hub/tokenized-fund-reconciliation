"""Pull every listed deployment's supply and mint/burn history, refresh the fund's published figures,
and write data/snapshot.json. Runs in GitHub Actions (scheduled and on demand).

    python scripts/pull.py [--source public|allium] [--since 2023-10-01]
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="public", choices=["public", "allium"])
    ap.add_argument("--since", default="2023-10-01", help="history start; the fund launched 2023-11-07")
    ap.add_argument("--only", nargs="*", help="chains to read (default: all listed)")
    args = ap.parse_args()

    cfg = yaml.safe_load((ROOT / "recon/fund.yml").read_text())
    start_ts = int(datetime.strptime(args.since, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
    readings = []
    for dep in cfg["deployments"]:
        if args.only and dep["chain"] not in args.only:
            continue
        r = allium_reading(dep, start_ts) if args.source == "allium" else read_deployment(dep, start_ts)
        n = len(r.get("events", []))
        print(f"{dep['chain']:10} {r['status']:12} supply={r.get('supply')} events={n} {r.get('seconds', '')}s {r.get('error', '')}")
        readings.append(r)

    snap = {
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": args.source,
        "since": args.since,
        "fund": cfg["fund"],
        "readings": readings,
    }
    (ROOT / "data/snapshot.json").write_text(json.dumps(snap, indent=1))

    # The fund page: add a row if it shows a date we do not have.
    book_path = ROOT / "data/fund_book.csv"
    try:
        req = urllib.request.Request(cfg["fund"]["source"], headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        (ROOT / "data/raw").mkdir(exist_ok=True)
        (ROOT / "data/raw/fund_page.html").write_text(html)
        row = fund_book.parse_page(html)
        print("fund page:", row or "layout not recognised; no row added")
        snap["fund_page"] = {"parsed": row, "bytes": len(html)}
        (ROOT / "data/snapshot.json").write_text(json.dumps(snap, indent=1))
        if row:
            rows = fund_book.load(book_path)
            if row["date"] not in {r["date"] for r in rows}:
                row.update(source=cfg["fund"]["source"], captured=snap["fetched_at"][:10])
                fund_book.save(book_path, rows + [row])
    except Exception as e:  # noqa: BLE001
        print("fund page fetch failed:", e)
        snap["fund_page"] = {"error": str(e)[:300]}
        (ROOT / "data/snapshot.json").write_text(json.dumps(snap, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
