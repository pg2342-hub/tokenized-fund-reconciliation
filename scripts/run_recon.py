"""Reconcile data/snapshot.json against data/fund_book.csv; write data/report.json and data/report.md.
Exits 1 on any break, so CI shows red when the onchain record stops tying."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from recon import fund_book  # noqa: E402
from recon.reconcile import reconcile  # noqa: E402
from recon.report import markdown  # noqa: E402


def main() -> int:
    snap = json.loads((ROOT / "data/snapshot.json").read_text())
    book = fund_book.load(ROOT / "data/fund_book.csv")
    rep = reconcile(snap, book, fund_book.load_flows(ROOT / "data/fund_flows.csv"))
    (ROOT / "data/report.json").write_text(json.dumps(rep, indent=1))
    (ROOT / "data/report.md").write_text(markdown(rep))
    print(markdown(rep))
    return 1 if rep["status"] != "ties" and "--no-fail" not in sys.argv else 0


if __name__ == "__main__":
    raise SystemExit(main())
