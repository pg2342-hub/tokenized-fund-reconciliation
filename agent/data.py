"""Open the reconciliation tables from the committed snapshot."""

from __future__ import annotations

import json
from pathlib import Path

from recon import fund_book
from recon.reconcile import reconcile
from recon.store import build

ROOT = Path(__file__).resolve().parents[1]


def load_db(snapshot_path: Path | None = None):
    snap = json.loads((snapshot_path or ROOT / "data/snapshot.json").read_text())
    book = fund_book.load(ROOT / "data/fund_book.csv")
    flows = fund_book.load_flows(ROOT / "data/fund_flows.csv")
    return build(snap, reconcile(snap, book, flows), book, flows)
