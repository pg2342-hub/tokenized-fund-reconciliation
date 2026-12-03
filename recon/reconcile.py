"""Reconcile a tokenized fund's onchain record against itself and against the fund's published figures.

Five checks, each one a question a fund's transfer agent or auditor would ask:

1. Coverage: did every chain the issuer lists return a reading?
2. Supply roll: on each chain, does the token's supply today equal every mint minus every burn since
   launch? A gap means the event history is missing something, so nothing built on it can be trusted.
3. Chain moves: a burn on one chain and a mint of the same amount on another, close in time, is a holder
   moving shares between chains, not a subscription and a redemption. Counting both double counts flows.
4. Fund tie: onchain supply on each published date cannot exceed the fund's shares outstanding; the
   difference is held offchain in the transfer agent's book.
5. Daily flow tie: each business day's net new shares onchain (mints less burns, chain moves left out)
   against the net shareholder cash flow the fund publishes for that day. The fund trades at $1.00, so a
   dollar of net cash flow is a share. A day that does not tie is a question for the transfer agent.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

MOVE_WINDOW = timedelta(hours=24)
MOVE_TOL = 1e-6  # shares; a move burns and mints the same amount (Stellar keeps 7 decimals, EVM tokens more)
REL_TOL = 1e-9  # token amounts are exact integers onchain; this only absorbs float rounding
REVIEW_MIN = 1_000_000  # shares; smaller daily mismatches are noise against a fund this size
FLOW_TIE = 1.00  # dollars; published flows are to the cent, token amounts to 6 or more decimals
FLOW_NEAR = 1_000.00  # dollars; under this a gap is rounding or a fee-sized item, over it a missing flow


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
            if i in used or m["chain"] == b["chain"] or abs(m["amount"] - b["amount"]) > MOVE_TOL:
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


def duplicate_rows(flows: list[dict]) -> set[str]:
    """Weekend rows that repeat the previous published row exactly. The fund page shows month-end
    Saturdays and Sundays with a copy of Friday's flow; summing them would count Friday twice."""
    out, prev = set(), None
    for f in sorted(flows, key=lambda x: x["date"]):
        wd = date.fromisoformat(f["date"]).weekday()
        if prev and wd >= 5 and f["net_shareholder_cash_flow"] == prev["net_shareholder_cash_flow"]:
            out.add(f["date"])
        prev = f
    return out


def flow_tie(days: list[dict], flows: list[dict], start: str, missing: list[str]) -> tuple[list[dict], list[dict]]:
    """Check 5. Compare onchain net new shares to published net shareholder cash flow, day by day, from
    `start` (the first day every chain with event history covers) to the last published day."""
    dup = duplicate_rows(flows)
    onchain = {d["date"]: d["net_new"] for d in days}
    rows, findings = [], []
    for f in sorted(flows, key=lambda x: x["date"]):
        d = f["date"]
        if d < start:
            continue
        pub = float(f["net_shareholder_cash_flow"])
        if d in dup:
            rows.append({"date": d, "published": pub, "onchain": None, "diff": None, "status": "duplicate row"})
            continue
        oc = onchain.get(d, 0.0)
        diff = oc - pub
        st = "ties" if abs(diff) <= FLOW_TIE else "near" if abs(diff) <= FLOW_NEAR else "differs"
        rows.append({"date": d, "published": pub, "onchain": oc, "diff": diff, "status": st})
    # A difference that the next few published days reverse is timing: a trade the register booked on
    # one day and the chain settled on another. What is left after that is unexplained.
    open_ = [r for r in rows if r["status"] == "differs"]
    for i, r in enumerate(open_):
        if r["status"] != "differs":
            continue
        for q in open_[i + 1 : i + 6]:
            gap = (date.fromisoformat(q["date"]) - date.fromisoformat(r["date"])).days
            if q["status"] == "differs" and gap <= 7 and abs(q["diff"] + r["diff"]) <= FLOW_NEAR:
                r["status"] = q["status"] = "timing"
                r["pair"], q["pair"] = q["date"], r["date"]
                break
    last = rows[-1]["date"] if rows else start
    # Onchain days with activity after the last published day: the page publishes a day late.
    for d in sorted(k for k, v in onchain.items() if k > last and abs(v) > FLOW_TIE):
        rows.append({"date": d, "published": None, "onchain": onchain[d], "diff": None, "status": "not yet published"})
    checked = [r for r in rows if r["status"] in ("ties", "near", "timing", "differs")]
    n_tie = sum(r["status"] == "ties" for r in checked)
    n_near = sum(r["status"] == "near" for r in checked)
    n_timing = sum(r["status"] == "timing" for r in checked)
    if checked:
        findings.append(
            {
                "check": "flow_tie",
                "chain": "all",
                "severity": "info",
                "title": (
                    f"{n_tie} of {len(checked)} published days since {start} tie to the dollar; "
                    f"{n_near} more within ${FLOW_NEAR:,.0f}; {n_timing} are timing that reverses within a week"
                ),
                "detail": "Onchain net new shares (chain moves left out) against the fund's daily net shareholder cash flow."
                + (f" No event history from {', '.join(missing)}, so flows there show as differences." if missing else ""),
                "amount": float(n_tie),
            }
        )
    for r in checked:
        if r["status"] == "differs":
            findings.append(
                {
                    "check": "flow_tie",
                    "chain": "all",
                    "severity": "review",
                    "title": (
                        f"{r['date']}: fund published {r['published']:+,.2f}, onchain net new {r['onchain']:+,.2f} ({r['diff']:+,.2f})"
                    ),
                    "detail": "Ask the transfer agent which holders moved that day, and on which chain.",
                    "amount": r["diff"],
                }
            )
    if dup:
        findings.append(
            {
                "check": "flow_tie",
                "chain": "all",
                "severity": "info",
                "title": f"{len(dup)} weekend rows on the fund page repeat the Friday before them",
                "detail": "Month-end Saturdays and Sundays carry a copy of Friday's flow. Left out here; summed, they double count.",
                "amount": sum(float(f["net_shareholder_cash_flow"]) for f in flows if f["date"] in dup),
            }
        )
    return rows, findings


def reconcile(snapshot: dict, book: list[dict], flows: list[dict] | None = None) -> dict:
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
                    "detail": "Supply counts in the fund tie; this chain's flows are not in the daily view. " + r.get("note", ""),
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

    # 5. Daily flow tie
    flow_rows = []
    if flows:
        hist = [r for r in ok if r.get("history") in ("full", "window")]
        start = max([str(r.get("history_from") or "")[:10] for r in hist] + [min(f["date"] for f in flows)])
        missing = [r["chain"] for r in readings if r not in hist and (r.get("status") != "ok" or (r.get("supply") or 0) > 0)]
        flow_rows, ff = flow_tie(days, flows, start, missing)
        findings.extend(ff)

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
        "flow_tie": flow_rows,
        "findings": findings,
    }
