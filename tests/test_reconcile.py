import copy

from recon.reconcile import pair_chain_moves, reconcile


def ev(chain, time, kind, amount, tx, holder="0xa"):
    return {"chain": chain, "time": time, "block": 1, "tx": tx, "kind": kind, "amount": amount, "holder": holder}


def base():
    eth = [
        ev("ethereum", "2026-09-01T10:00:00Z", "mint", 1_000_000, "t1"),
        ev("ethereum", "2026-09-10T10:00:00Z", "mint", 500_000, "t2"),
        ev("ethereum", "2026-09-20T10:00:00Z", "burn", 200_000, "t3"),
    ]
    arb = [ev("arbitrum", "2026-09-05T10:00:00Z", "mint", 300_000, "a1", "0xb")]
    return {
        "fetched_at": "2026-12-03T00:00:00Z",
        "readings": [
            {"chain": "ethereum", "status": "ok", "supply": 1_300_000, "events": eth, "history": "full"},
            {"chain": "arbitrum", "status": "ok", "supply": 300_000, "events": arb, "history": "full"},
        ],
    }


BOOK = [{"date": "2026-09-23", "shares_outstanding": "5000000", "total_net_assets": "5000000", "source": "x"}]


def checks(rep, sev):
    return [f for f in rep["findings"] if f["severity"] == sev]


def test_clean_ties():
    rep = reconcile(base(), BOOK)
    assert rep["status"] == "ties"
    assert rep["supply_total"] == 1_600_000
    t = rep["ties"][0]
    assert t["onchain"] == 1_600_000 and t["offchain"] == 3_400_000


def test_missing_event_breaks_supply_roll():
    s = base()
    s["readings"][0]["events"].pop(1)  # the indexer dropped a mint
    rep = reconcile(s, BOOK)
    assert rep["status"] == "1 break"
    (b,) = checks(rep, "break")
    assert b["check"] == "supply_roll" and b["chain"] == "ethereum" and round(b["amount"]) == 500_000


def test_chain_move_is_not_a_flow():
    s = base()
    s["readings"][0]["events"].append(ev("ethereum", "2026-09-25T09:00:00Z", "burn", 250_000, "t4"))
    s["readings"][0]["supply"] -= 250_000
    s["readings"][1]["events"].append(ev("arbitrum", "2026-09-25T09:05:00Z", "mint", 250_000, "a2"))
    s["readings"][1]["supply"] += 250_000
    rep = reconcile(s, BOOK)
    assert rep["status"] == "ties"
    assert len(rep["chain_moves"]) == 1
    day = next(d for d in rep["days"] if d["date"] == "2026-09-25")
    assert day["net_new"] == 0 and day["move"] == 250_000


def test_move_needs_other_chain_and_window():
    a = ev("ethereum", "2026-09-25T09:00:00Z", "burn", 10, "x")
    same_chain = ev("ethereum", "2026-09-25T09:01:00Z", "mint", 10, "y")
    too_late = ev("arbitrum", "2026-09-27T09:00:00Z", "mint", 10, "z")
    assert pair_chain_moves([a, same_chain, too_late]) == []


def test_move_prefers_same_holder():
    b = ev("ethereum", "2026-09-25T09:00:00Z", "burn", 10, "x", "0xh")
    near_other = ev("arbitrum", "2026-09-25T09:01:00Z", "mint", 10, "y", "0xz")
    later_same = ev("base", "2026-09-25T12:00:00Z", "mint", 10, "z", "0xh")
    ((_, m),) = pair_chain_moves([b, near_other, later_same])
    assert m["tx"] == "z"


def test_more_onchain_than_outstanding_breaks():
    rep = reconcile(base(), [dict(BOOK[0], shares_outstanding="1000000")])
    (b,) = checks(rep, "break")
    assert b["check"] == "fund_tie" and round(b["amount"]) == 600_000


def test_fund_tie_rolls_supply_back_to_the_book_date():
    s = base()
    s["readings"][0]["events"].append(ev("ethereum", "2026-10-15T10:00:00Z", "mint", 4_000_000, "t9"))
    s["readings"][0]["supply"] += 4_000_000
    rep = reconcile(s, BOOK)  # 5.6M onchain today, but only 1.6M on the 9/23 book date
    assert rep["status"] == "ties"
    assert rep["ties"][0]["onchain"] == 1_600_000


def test_listed_chain_without_contract_is_review_not_break():
    s = base()
    s["readings"].append({"chain": "solana", "status": "no_contract"})
    rep = reconcile(s, BOOK)
    assert rep["status"] == "ties"
    assert any(f["chain"] == "solana" and f["severity"] == "review" for f in rep["findings"])


def test_unreachable_chain_is_a_break():
    s = base()
    s["readings"].append({"chain": "plume", "status": "error", "error": "timeout"})
    assert reconcile(s, BOOK)["status"] == "1 break"


def test_supply_only_chain_counts_in_tie_but_flags_review():
    s = base()
    s["readings"].append({"chain": "stellar", "status": "ok", "supply": 50_000, "events": [], "history": "none"})
    rep = reconcile(s, BOOK)
    assert rep["status"] == "ties"
    assert rep["ties"][0]["onchain"] == 1_650_000
    assert rep["ties"][0]["approx_chains"] == ["stellar"]


def test_daily_review_when_onchain_moves_against_the_fund():
    s = base()
    s["readings"][0]["events"].append(ev("ethereum", "2026-09-24T10:00:00Z", "mint", 3_000_000, "t8"))
    s["readings"][0]["supply"] += 3_000_000
    book = BOOK + [dict(BOOK[0], date="2026-09-24", shares_outstanding="4500000")]
    rep = reconcile(s, book)
    assert any(f["severity"] == "review" and f["check"] == "fund_tie" for f in rep["findings"])


def test_inputs_not_mutated():
    s = base()
    before = copy.deepcopy(s)
    reconcile(s, BOOK)
    assert s == before


def test_history_window_is_a_review_not_a_break():
    snap = base()
    snap["readings"].append(
        {
            "chain": "stellar",
            "status": "ok",
            "supply": 900_000,
            "history": "window",
            "history_from": "2025-10-22T00:00:00Z",
            "events": [ev("stellar", "2026-09-02T10:00:00Z", "mint", 100_000, "s1", "G1")],
        }
    )
    rep = reconcile(snap, BOOK)
    assert rep["status"] == "ties"
    roll = [r for r in rep["rolls"] if r["chain"] == "stellar"][0]
    assert roll["status"] == "opening balance" and roll["opening_balance"] == 800_000
    assert any("issued before then" in f["title"] for f in checks(rep, "review"))
    assert rep["ties"][0]["approx_chains"] == []


def test_flow_tie_days_timing_and_duplicates():
    from recon.reconcile import duplicate_rows, flow_tie

    days = [
        {"date": "2026-05-18", "net_new": 1_000_000.0},
        {"date": "2026-05-19", "net_new": 219_470.80},
        {"date": "2026-05-20", "net_new": 500.0},
        {"date": "2026-05-21", "net_new": -7_000.0},
    ]
    flows = [
        {"date": "2026-05-18", "net_shareholder_cash_flow": "1039215.42"},
        {"date": "2026-05-19", "net_shareholder_cash_flow": "180255.37"},
        {"date": "2026-05-20", "net_shareholder_cash_flow": "500.00"},
        {"date": "2026-05-21", "net_shareholder_cash_flow": "-2000.00"},
        {"date": "2026-05-29", "net_shareholder_cash_flow": "10.00"},
        {"date": "2026-05-30", "net_shareholder_cash_flow": "10.00"},
    ]
    assert duplicate_rows(flows) == {"2026-05-30"}
    rows, findings = flow_tie(days, flows, "2026-05-01", [])
    st = {r["date"]: r["status"] for r in rows}
    assert st["2026-05-18"] == st["2026-05-19"] == "timing"
    assert st["2026-05-20"] == "ties"
    assert st["2026-05-21"] == "differs"
    assert st["2026-05-30"] == "duplicate row"
    assert any(f["severity"] == "review" and f["title"].startswith("2026-05-21") for f in findings)


def test_flow_tie_starts_at_history_window():
    snap = base()
    flows = [
        {"date": "2026-09-01", "net_shareholder_cash_flow": "1000000"},
        {"date": "2026-09-05", "net_shareholder_cash_flow": "300000"},
    ]
    rep = reconcile(snap, BOOK, flows)
    assert [r["status"] for r in rep["flow_tie"]][:2] == ["ties", "ties"]


def test_moves_need_the_same_amount():
    burns = [ev("ethereum", "2026-09-01T10:00:00Z", "burn", 10.0, "b1")]
    mints = [ev("arbitrum", "2026-09-01T11:00:00Z", "mint", 9.99, "m1")]
    assert pair_chain_moves(burns + mints) == []
    mints = [ev("arbitrum", "2026-09-01T11:00:00Z", "mint", 10.0000001, "m2")]
    assert len(pair_chain_moves(burns + mints)) == 1
