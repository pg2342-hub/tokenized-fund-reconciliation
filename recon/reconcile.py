"""Reconcile a tokenized fund's onchain record against itself and against the fund's published figures.

Four checks, each one a question a fund's transfer agent or auditor would ask:

1. Coverage: did every chain the issuer lists return a reading?
2. Supply roll: on each chain, does the token's supply today equal every mint minus every burn since
   launch? A gap means the event history is missing something, so nothing built on it can be trusted.
3. Chain moves: a burn on one chain and a mint of the same amount on another, close in time, is a holder
   moving shares between chains, not a subscription and a redemption. Counting both double counts flows.
4. Fund tie: onchain supply on each published date cannot exceed the fund's shares outstanding; the
   difference is held offchain in the transfer agent's book.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

MOVE_WINDOW = timedelta(hours=24)
REL_TOL = 1e-9  # token amounts are exact integers onchain; this only absorbs float rounding
REVIEW_MIN = 1_000_000  # shares; smaller daily mismatches are noise against a $1B fund


def _t(s: str) -> datetime:
    return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")


def _close(a: float, b: float, scale: float = 1.0) -> bool:
    return abs(a - b) <= max(0.01, REL_TOL * max(abs(a), abs(b), scale))


def pair_chain_moves(events: list[dict]) -> list[tuple[dict, dict]]:
    """Greedy match: each burn takes the nearest unmatched mint of the same amount on another chain within
    the window, preferring the same holder address."""
    burns = sorted((e for e in events if e["kind"] == "burn"), key=lambda e: e["time"])
    mints = [e for e in events if e["kind"] == "mint"]
    used, pairs = set(), []
    for b in burns:
        bt = _t(b["time"])
        best, best_key = None, None
        for i, m in enumerate(mints):
            if i in used or m["chain"] == b["chain"] or not _close(m["amount"], b["amount"]):
                continue
            gap = abs(_t(m["time"]) - bt)
            if gap > MOVE_WINDOW:
                continue
            key = (m.get("holder") != b.get("holder"), gap)
            if best_key is None or key < best_key:
                best, best_key = i, key
        if best is not None:
            used.add(best)
            pairs.append((b, mints[best]))
    return pairs


def reconcile(snapshot: dict, book: list[dict]) -> dict:
    readings = snapshot["readings"]
    findings: list[dict] = []
    ok = [r for r in readings if r.get("status") == "ok"]

    # 1. Coverage
    for r in readings:
        if r["status"] == "ok" and r.get("supply", 0) > 0:
            continue
        if r["status"] == "ok":
            sev, title = "info", f"{r['chain']}: listed by the issuer, contract live, zero supply"
        elif r["status"] == "no_contract":
            sev, title = "review", f"{r['chain']}: listed by the issuer, but no token found at the listed address"
        else:
            sev, title = "break", f"{r['chain']}: no reading ({r['status']})"
        findings.append(
            {"check": "coverage", "chain": r["chain"], "severity": sev, "title": title, "detail": r.get("error") or r.get("note", "")}
        )

    # 2. Supply roll
    rolls = []
    for r in ok:
        minted = sum(e["amount"] for e in r["events"] if e["kind"] == "mint")
        burned = sum(e["amount"] for e in r["events"] if e["kind"] == "burn")
        row = {"chain": r["chain"], "supply": r["supply"], "minted": minted, "burned": burned, "history": r.get("history")}
        if r.get("history") == "window":
            # Mints and burns are known from history_from on; supply before that is an opening balance.
            row["status"] = "opening balance"
            row["opening_balance"] = r["supply"] - (minted - burned)
            row["history_from"] = r.get("history_from")
            findings.append(
                {
                    "check": "supply_roll",
                    "chain": r["chain"],
                    "severity": "review",
                    "title": (
                        f"{r['chain']}: public history starts {str(r.get('history_from'))[:10]}; "
                        f"{row['opening_balance']:,.2f} shares were issued before then"
                    ),
                    "detail": (
                        "The public node keeps a rolling window, so the roll ties only from that date. "
                        "Confirm the opening balance against the transfer agent or a full-history source."
                    ),
                    "amount": row["opening_balance"],
                }
            )
        elif r.get("history") != "full":
            row["status"] = "no history"
            findings.append(
                {
                    "check": "supply_roll",
                    "chain": r["chain"],
                    "severity": "review",
                    "title": f"{r['chain']}: supply read, but no mint and burn history from this source",
                    "detail": "Supply counts in the fund tie; this chain's flows are not in the daily view.",
                    "amount": r["supply"],
                }
            )
        else:
            gap = r["supply"] - (minted - burned)
            row["gap"] = gap
            row["status"] = "ties" if _close(gap, 0, r["supply"]) else "break"
            if row["status"] == "break":
                findings.append(
                    {
                        "check": "supply_roll",
                        "chain": r["chain"],
                        "severity": "break",
                        "title": f"{r['chain']}: supply is {gap:+,.2f} shares off its own mint and burn history",
                        "detail": "Events are missing from the history (or the token mints outside Transfer events).",
                        "amount": gap,
                    }
                )
        rolls.append(row)

    # 3. Chain moves
    events = [e for r in ok if r.get("history") in ("full", "window") for e in r["events"]]
    pairs = pair_chain_moves(events)
    moved = {id(e) for p in pairs for e in p}
    daily = defaultdict(lambda: {"mint": 0.0, "burn": 0.0, "move": 0.0, "n": 0})
    for e in events:
        d = daily[e["time"][:10]]
        d["n"] += 1
        if id(e) in moved:
            d["move"] += e["amount"] / 2  # each move is a burn and a mint; count the shares once
        else:
            d[e["kind"]] += e["amount"]
    days = [{"date": k, **v, "net_new": v["mint"] - v["burn"]} for k, v in sorted(daily.items())]
    move_total = sum(b["amount"] for b, _ in pairs)
    if pairs:
        findings.append(
            {
                "check": "chain_moves",
                "chain": "all",
                "severity": "info",
                "title": f"{len(pairs)} chain moves ({move_total:,.0f} shares) reclassified out of subscriptions and redemptions",
                "detail": "Counted as mints and burns, these would overstate both sides of the fund's onchain flows.",
                "amount": move_total,
            }
        )

    # 4. Fund tie, on every published date
    ties = []
    for row in sorted(book, key=lambda x: x["date"]):
        at = row["date"]
        onchain, partial = 0.0, []
        for r in ok:
            after = sum((e["amount"] if e["kind"] == "mint" else -e["amount"]) for e in r["events"] if e["time"][:10] > at)
            onchain += r["supply"] - after
            window_ok = r.get("history") == "window" and at >= str(r.get("history_from", ""))[:10]
            if r.get("history") != "full" and not window_ok and r["supply"] > 0:
                partial.append(r["chain"])
        out = float(row["shares_outstanding"])
        tie = {
            "date": at,
            "shares_outstanding": out,
            "onchain": onchain,
            "offchain": out - onchain,
            "share_onchain": onchain / out if out else None,
            "approx_chains": partial,
        }
        ties.append(tie)
        if onchain > out * (1 + 1e-9):
            findings.append(
                {
                    "check": "fund_tie",
                    "chain": "all",
                    "severity": "break",
                    "title": f"{at}: {onchain - out:,.0f} more shares onchain than the fund reports outstanding",
                    "detail": "Tokens exist that the official register does not count.",
                    "amount": onchain - out,
                }
            )

    # Daily review: onchain net new shares against the fund's change in shares outstanding.
    by_date = {r["date"]: float(r["shares_outstanding"]) for r in book}
    dates = sorted(by_date)
    for prev, cur in zip(dates, dates[1:], strict=False):
        fund_delta = by_date[cur] - by_date[prev]
        onchain_new = sum(d["net_new"] for d in days if prev < d["date"] <= cur)
        if abs(onchain_new) >= REVIEW_MIN and (onchain_new > 0) != (fund_delta > 0) and abs(onchain_new) > abs(fund_delta):
            findings.append(
                {
                    "check": "fund_tie",
                    "chain": "all",
                    "severity": "review",
                    "title": f"{cur}: {onchain_new:+,.0f} net new shares onchain, fund shares outstanding moved {fund_delta:+,.0f}",
                    "detail": (
                        "Possible only if offchain holders moved the other way by more; "
                        "ask the transfer agent for that day's offchain activity."
                    ),
                    "amount": onchain_new,
                }
            )

    breaks = [f for f in findings if f["severity"] == "break"]
    return {
        "fetched_at": snapshot.get("fetched_at"),
        "status": "ties" if not breaks else f"{len(breaks)} break" + ("s" if len(breaks) != 1 else ""),
        "chains_listed": len(readings),
        "chains_read": len(ok),
        "supply_total": sum(r["supply"] for r in ok),
        "rolls": rolls,
        "chain_moves": [{"burn": b, "mint": m} for b, m in pairs],
        "days": days,
        "ties": ties,
        "findings": findings,
    }
