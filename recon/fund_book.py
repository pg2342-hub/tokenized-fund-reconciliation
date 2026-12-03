"""The fund's own published figures: shares outstanding by date, from the issuer's public fund page.

The page is the only public view of the official (offchain) register. Rows are kept in
data/fund_book.csv with the URL and the date they were captured; scripts/pull.py adds a row whenever
the page shows a newer date.
"""

from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path

FIELDS = ["date", "shares_outstanding", "total_net_assets", "source", "captured"]


def load(path: Path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def save(path: Path, rows: list[dict]) -> None:
    rows = sorted({r["date"]: r for r in rows}.values(), key=lambda r: r["date"])
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def _num(s: str) -> float:
    return float(s.replace("$", "").replace(",", "").strip())


def parse_page(html: str) -> dict | None:
    """Find 'Shares Outstanding' and 'Total (Net) Assets' and the 'As of m/d/yyyy' date nearest before them.
    Returns None when the page layout has changed, so a stale row is never written as new."""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    sh = re.search(r"Shares Outstanding\s*([\d,]{6,})", text, re.I)
    if not sh:
        return None
    na = re.search(r"Total (?:Net )?Assets\s*\$?\s*([\d,]{6,})", text, re.I)
    dates = [m for m in re.finditer(r"As of\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I) if m.start() < sh.start()]
    if not dates:
        return None
    d = datetime.strptime(dates[-1].group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
    return {"date": d, "shares_outstanding": int(_num(sh.group(1))), "total_net_assets": int(_num(na.group(1))) if na else ""}


FLOW_FIELDS = ["date", "net_shareholder_cash_flow", "source", "captured"]


def load_flows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def parse_flows(html: str) -> list[dict]:
    """Daily net shareholder cash flow rows from the fund page's liquidity table, which the page ships
    whole (every day since inception) in its serialized data. Returns [] if the layout has changed."""
    text = html.replace('\\"', '"')
    row = re.compile(r'\["(\d{1,2}/\d{1,2}/\d{4})","[\d.]+%","[\d.]+%","\$?\$[\d.]+","\$?\$[\d.]+","(-?)\$?\$?([\d,]+\.\d\d)"\]')
    out = {}
    for m in row.finditer(text):
        d = datetime.strptime(m.group(1), "%m/%d/%Y").strftime("%Y-%m-%d")
        out.setdefault(d, {"date": d, "net_shareholder_cash_flow": f"{m.group(2)}{m.group(3).replace(',', '')}"})
    return sorted(out.values(), key=lambda r: r["date"])


def save_flows(path: Path, rows: list[dict]) -> None:
    rows = sorted({r["date"]: r for r in rows}.values(), key=lambda r: r["date"])
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FLOW_FIELDS)
        w.writeheader()
        w.writerows(rows)
