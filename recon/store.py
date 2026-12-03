"""Load a snapshot and its report into SQLite, the tables the analyst agent queries.

Table names follow the shape a finance team gets from a blockchain data vendor: one row per token
event, one row per chain reading, one row per published fund figure. Swapping the source (public
nodes today, Allium with a key) changes how these tables are filled, not their columns.
"""

from __future__ import annotations

import sqlite3

SCHEMA = """
CREATE TABLE deployments (chain TEXT PRIMARY KEY, status TEXT, supply REAL, decimals INTEGER, history TEXT, source TEXT);
CREATE TABLE token_events (chain TEXT, block_time TEXT, block_date TEXT, block_number INTEGER, tx_hash TEXT,
                           kind TEXT, amount REAL, holder TEXT, is_chain_move INTEGER);
CREATE TABLE fund_book (date TEXT PRIMARY KEY, shares_outstanding REAL, total_net_assets REAL, source TEXT);
CREATE TABLE findings (check_name TEXT, chain TEXT, severity TEXT, title TEXT, amount REAL);
"""

DESCRIBE = """Tables (SQLite):
- deployments(chain, status, supply, decimals, history, source): one row per chain the issuer lists. supply is the
  token supply right now, in shares (1 share = $1.00 target NAV). history = 'full' when every mint and burn is in token_events.
- token_events(chain, block_time, block_date, block_number, tx_hash, kind, amount, holder, is_chain_move): every mint
  (kind='mint') and burn (kind='burn') of the token, amount in shares, block_time in UTC ISO 8601, block_date 'YYYY-MM-DD'.
  is_chain_move = 1 when the event is half of a holder moving shares between chains (a burn on one chain matched to a
  mint of the same amount on another within 24 hours); those are not subscriptions or redemptions.
- fund_book(date, shares_outstanding, total_net_assets, source): the fund's own published figures, from the official
  offchain register. Onchain supply is a subset of shares outstanding.
- findings(check_name, chain, severity, title, amount): the reconciler's output. severity is break, review or info.
"""


def build(snapshot: dict, report: dict, book: list[dict]) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    moved = {(p[k]["chain"], p[k]["tx"], p[k]["kind"]) for p in report["chain_moves"] for k in ("burn", "mint")}
    for r in snapshot["readings"]:
        db.execute(
            "INSERT INTO deployments VALUES (?,?,?,?,?,?)",
            (r["chain"], r["status"], r.get("supply"), r.get("decimals"), r.get("history"), r.get("source")),
        )
        for e in r.get("events", []):
            db.execute(
                "INSERT INTO token_events VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    e["chain"],
                    e["time"],
                    e["time"][:10],
                    e.get("block"),
                    e["tx"],
                    e["kind"],
                    e["amount"],
                    e.get("holder"),
                    int((e["chain"], e["tx"], e["kind"]) in moved),
                ),
            )
    for b in book:
        db.execute(
            "INSERT INTO fund_book VALUES (?,?,?,?)",
            (b["date"], float(b["shares_outstanding"]), float(b["total_net_assets"] or 0) or None, b["source"]),
        )
    for f in report["findings"]:
        db.execute("INSERT INTO findings VALUES (?,?,?,?,?)", (f["check"], f["chain"], f["severity"], f["title"], f.get("amount")))
    db.commit()
    return db
