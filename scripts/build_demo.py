"""Build the GitHub Pages demo in docs/index.html from data/report.json and data/agent_eval.json.

The page reads like an operations check: the tie status and the day count first, then one square per
published business day (the signature visual), then the chains, the fund tie, the days that do not tie,
chain moves, and the analyst agent's eval.
"""

from __future__ import annotations

import html
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DOCS = ROOT / "docs"
REPO_NAME = "tokenized-fund-reconciliation"
REPO = f"https://github.com/pg2342-hub/{REPO_NAME}"
CHAIN_NAMES = {
    "ethereum": "Ethereum",
    "arbitrum": "Arbitrum",
    "avalanche": "Avalanche",
    "base": "Base",
    "optimism": "Optimism",
    "plume": "Plume",
    "solana": "Solana",
    "stellar": "Stellar",
}
STATUS_LABEL = {
    "ties": "Ties to the dollar",
    "near": "Within $1,000",
    "timing": "Timing, reverses within a week",
    "differs": "Does not tie",
    "duplicate row": "Repeated weekend row",
    "not yet published": "Not yet published",
}


def esc(x) -> str:
    return html.escape(str(x))


def sh(x: float, dp: int = 0) -> str:
    return f"{x:,.{dp}f}"


def signed(x: float, dp: int = 2) -> str:
    return ("+" if x > 0 else "-" if x < 0 else "") + f"{abs(x):,.{dp}f}"


def within(gap: float) -> str:
    return "to the share" if abs(gap) < 0.5 else f"to within {abs(gap):,.0f} shares"


def nice_date(d: str) -> str:
    return date.fromisoformat(d).strftime("%b %-d, %Y")


# ---------------------------------------------------------------- the day grid (signature visual)


def day_grid(rows: list[dict]) -> str:
    """One square per published business day, weeks across, Monday to Friday down, drawn as HTML cells.
    Months label the columns where they start."""
    by_date = {r["date"]: r for r in rows if r["status"] != "duplicate row"}
    if not by_date:
        return ""
    first = date.fromisoformat(min(by_date))
    last = date.fromisoformat(max(by_date))
    start = first - timedelta(days=first.weekday())
    weeks = (last - start).days // 7 + 1
    cells, months, seen = [], [], set()
    for w in range(weeks):
        monday = start + timedelta(days=7 * w)
        key = (monday + timedelta(days=4)).strftime("%Y-%m")
        if key not in seen and (monday + timedelta(days=4)).day <= 7:
            seen.add(key)
            months.append(f'<span style="grid-column:{w + 1}">{(monday + timedelta(days=4)).strftime("%b")}</span>')
        for d in range(5):
            day = monday + timedelta(days=d)
            ds = day.isoformat()
            r = by_date.get(ds)
            pos = f"grid-column:{w + 1};grid-row:{d + 1}"
            if not r:
                cells.append(f'<span class="day none" style="{pos}" aria-hidden="true"></span>')
                continue
            cls = {"ties": "tie", "near": "near", "timing": "timing", "differs": "diff", "not yet published": "pend"}[r["status"]]
            pub = "not yet published" if r["published"] is None else f"{signed(r['published'])} published"
            oc = f"{signed(r['onchain'])} onchain"
            label = f"{nice_date(ds)}: {STATUS_LABEL[r['status']]}. {pub}, {oc}."
            data = json.dumps(
                {
                    "d": nice_date(ds),
                    "s": STATUS_LABEL[r["status"]],
                    "p": None if r["published"] is None else signed(r["published"]),
                    "o": signed(r["onchain"]),
                    "x": None if r["diff"] is None else signed(r["diff"]),
                    "q": nice_date(r["pair"]) if r.get("pair") else None,
                }
            )
            cells.append(
                f'<button type="button" class="day {cls}" style="{pos}" aria-label="{esc(label)}" data-day=\'{esc(data)}\'></button>'
            )
    return (
        f'<div class="gridscroll"><div class="gridwrap"><div class="months" style="grid-template-columns:repeat({weeks},minmax(10px,1fr))">{"".join(months)}</div>'
        f'<div class="days" style="grid-template-columns:repeat({weeks},minmax(10px,1fr))" role="group" '
        f'aria-label="Each published business day, by week">{"".join(cells)}</div>'
        '<div class="wd" aria-hidden="true"><span>Mon</span><span></span><span>Wed</span><span></span><span>Fri</span></div></div></div>'
    )


# ---------------------------------------------------------------- agent eval card


def eval_card(ev: dict | None) -> str:
    if not ev:
        return '<p class="note">The eval has not been run yet. It runs in GitHub Actions with the repo\'s API key (agent-eval.yml).</p>'
    squares = []
    for c in ev["cases"]:
        cls = "pass" if c["pass"] else "crit" if c["critical"] else "fail"
        word = "passed" if c["pass"] else "critical failure" if c["critical"] else "failed"
        squares.append(f'<a class="cell {cls}" href="#{c["id"]}" aria-label="{c["id"]} {word}"></a>')
    go = ev["verdict"] == "GO"
    rows = []
    for c in ev["cases"]:
        cls = "ok" if c["pass"] else "bad crit" if c["critical"] else "bad"
        res = "Pass" if c["pass"] else "Critical" if c["critical"] else "Fail"
        sql = "\n\n".join(q["sql"] for q in c.get("queries", []) if q.get("sql"))
        text = c.get("text", "").split("ANSWER:")[0].strip()
        rows.append(
            f'<tr id="{c["id"]}"><td class="n">{c["id"]}</td><td class="tx">{esc(c["q"])}'
            f"<details><summary>Answer and SQL</summary><p>{esc(text)}</p><pre>{esc(sql)}</pre></details></td>"
            f'<td class="n">{esc(c["expected"])}</td><td class="n">{esc(c["got"])}</td><td class="v {cls}">{res}</td></tr>'
        )
    return f"""<div class="verdict ev">
  <div class="vhead"><h2>20 analyst questions, scored against SQL</h2><p>Gate: <b>{esc(ev["gate"])}</b></p></div>
  <div class="vrow">
    <div class="vwho"><b>Analyst agent</b><span>Claude Opus 5.5, one read-only SQL tool over these tables</span></div>
    <div class="strip" role="group" aria-label="Every question">{"".join(squares)}</div>
    <div class="vscore"><b>{ev["passed"]}</b><span>of {ev["total"]} passed<br>{ev["critical"]} critical</span></div>
    <span class="gate {"go" if go else "nogo"}">{"GO" if go else "NO-GO"}</span>
  </div>
  <div class="legend"><span><i class="pass"></i>Passed</span><span><i class="fail"></i>Failed</span><span><i class="crit"></i>Critical: a number where the data has none</span><span>${ev["cost_usd"]:.2f} for all 20, median {ev["median_seconds"]} s a question</span></div>
</div>
<div class="scroll"><table class="t" id="cases"><thead><tr><th>#</th><th>Question</th><th>Expected</th><th>Agent</th><th>Result</th></tr></thead><tbody>
{"".join(rows)}
</tbody></table></div>"""


def run1_note() -> str:
    p = ROOT / "data/agent_eval_run1.json"
    if not p.exists():
        return ""
    r1 = json.loads(p.read_text())
    refused = [c["id"] for c in r1["cases"] if not c["pass"] and str(c["got"]).lower() == "n/a"]
    if not refused:
        return ""
    return (
        f'<p class="note">The first run scored {r1["passed"]} of {r1["total"]} with {r1["critical"]} critical. On {", ".join(refused)} the agent '
        "declined to give an all-chain total because Base and Solana have no mint and burn history in this data, and said so. "
        "That was the right call, so those questions were rescoped to the chains with a history and the eval was run again. "
        "Both runs are in the repo.</p>"
    )


# ---------------------------------------------------------------- page


def main() -> None:
    rep = json.loads((ROOT / "data/report.json").read_text())
    snap = json.loads((ROOT / "data/snapshot.json").read_text())
    ev_path = ROOT / "data/agent_eval.json"
    ev = json.loads(ev_path.read_text()) if ev_path.exists() else None
    readings = {r["chain"]: r for r in snap["readings"]}

    flows = rep.get("flow_tie", [])
    checked = [r for r in flows if r["status"] in ("ties", "near", "timing", "differs")]
    n = len(checked)
    n_tie = sum(r["status"] == "ties" for r in checked)
    n_near = sum(r["status"] == "near" for r in checked)
    n_timing = sum(r["status"] == "timing" for r in checked)
    differs = [r for r in checked if r["status"] == "differs"]
    dups = [r for r in flows if r["status"] == "duplicate row"]
    tie = rep["ties"][-1]
    breaks = [f for f in rep["findings"] if f["severity"] == "break"]
    ok_status = rep["status"] == "ties"
    start = checked[0]["date"] if checked else ""
    end = checked[-1]["date"] if checked else ""
    gap = tie["onchain"] - tie["shares_outstanding"]
    worst = max((t["onchain"] - t["shares_outstanding"] for t in rep["ties"]), key=abs)
    moves = rep["chain_moves"]
    move_total = sum(m["burn"]["amount"] for m in moves)
    pending = [r for r in flows if r["status"] == "not yet published"]

    # chains
    chain_rows = []
    for roll in rep["rolls"]:
        r = readings[roll["chain"]]
        st = roll["status"]
        chip = {
            "ties": '<span class="chip ok">Ties</span>',
            "break": '<span class="chip brk">Break</span>',
            "no history": '<span class="chip part">Supply only</span>',
            "opening balance": '<span class="chip part">Window</span>',
        }[st]
        gap_cell = (
            sh(roll.get("gap", 0), 2)
            if st in ("ties", "break")
            else (f"{sh(roll['opening_balance'], 0)} opening" if st == "opening balance" else "n/a")
        )
        src = r.get("events_from") or (
            f"Horizon, history from {nice_date(r['history_from'][:10])}"
            if r.get("history_from")
            else "Horizon"
            if r["chain"] == "stellar"
            else "node, supply only"
        )
        chain_rows.append(
            f'<tr><td>{CHAIN_NAMES[r["chain"]]}<div class="ch">{esc(src)}</div></td><td class="num">{sh(roll["supply"], 2)}</td>'
            f'<td class="num">{sh(roll["minted"], 0)}</td><td class="num">{sh(roll["burned"], 0)}</td>'
            f'<td class="num">{gap_cell}</td><td class="st">{chip}</td></tr>'
        )
    for c, r in readings.items():
        if r["status"] != "ok":
            chain_rows.append(
                f'<tr class="break"><td>{CHAIN_NAMES[c]}<div class="ch">{esc(str(r.get("error", ""))[:90])}</div></td>'
                f'<td class="num">no reading</td><td></td><td></td><td></td><td class="st"><span class="chip brk">Break</span></td></tr>'
            )

    tie_rows = "".join(
        f'<tr><td>{nice_date(t["date"])}</td><td class="num">{sh(t["shares_outstanding"])}</td><td class="num">{sh(t["onchain"], 2)}</td>'
        f'<td class="num">{signed(t["onchain"] - t["shares_outstanding"], 2)}</td></tr>'
        for t in rep["ties"]
    )
    diff_rows = "".join(
        f'<tr><td>{nice_date(r["date"])}</td><td class="num">{signed(r["published"])}</td><td class="num">{signed(r["onchain"])}</td>'
        f'<td class="num">{signed(r["diff"])}</td></tr>'
        for r in sorted(differs, key=lambda x: -abs(x["diff"]))
    )
    timing_rows = "".join(
        f'<tr><td>{nice_date(r["date"])} and {nice_date(r["pair"])}</td><td class="num">{signed(r["diff"])}</td></tr>'
        for r in checked
        if r["status"] == "timing" and r["date"] < r["pair"]
    )
    move_rows = "".join(
        f"<tr><td>{nice_date(m['burn']['time'][:10])}</td><td>{CHAIN_NAMES[m['burn']['chain']]} to {CHAIN_NAMES[m['mint']['chain']]}</td>"
        f'<td class="num">{sh(m["burn"]["amount"], 2)}</td></tr>'
        for m in sorted(moves, key=lambda m: -m["burn"]["amount"])[:8]
    )
    missing = [CHAIN_NAMES[c] for c, r in readings.items() if r["status"] != "ok" or r.get("history") == "none"]

    status_chip = '<span class="chip ok big">Ties</span>' if ok_status else f'<span class="chip brk big">{esc(rep["status"])}</span>'
    status_line = (
        f"All 8 chains read; every chain with a history matches its own mints and burns, and onchain supply matches the fund's published shares outstanding {within(worst)}"
        if ok_status
        else "; ".join(f["title"] for f in breaks)
    )
    pct = 100 * n_tie / n if n else 0
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tokenized fund reconciliation</title>
<meta name="description" content="A tokenized money market fund's shares on eight blockchains, tied each business day to the fund's own published flows: {n_tie} of {n} days tie to the dollar.">
<style>{CSS}</style></head><body><main>
<div class="head">
<h1>Tokenized fund reconciliation</h1>
<p class="lead">A tokenized money market fund keeps its official register offchain and mirrors every share as a token on eight blockchains. This check reads every chain, makes sure each one adds up, and ties each day's onchain flows to the figures the fund publishes.</p>
</div>

<section class="verdict" aria-label="Result">
  <div class="vtop">{status_chip}<p>{esc(status_line)}</p></div>
  <div class="vbody">
    <div class="vnum"><b>{n_tie} of {n}</b><span>business days from {nice_date(start)} to {nice_date(end)} where onchain net new shares match the fund's published net cash flow to the dollar</span></div>
    <div class="vsay">
      <p class="vline">{pct:.0f}% of days tie exactly, {n_near} more are within $1,000, and {n_timing} are timing that the next few days reverse. {len(differs)} days are left for the transfer agent to explain.</p>
      <p>Onchain supply on {nice_date(tie["date"])} was {sh(tie["onchain"])} shares against {sh(tie["shares_outstanding"])} outstanding, a match {within(gap)}. The fund trades at $1.00, so a dollar of cash flow is a share.</p>
    </div>
  </div>
  <div class="vfoot"><b>Two things a summed report would get wrong:</b> {len(moves)} chain moves ({sh(move_total)} shares) are shares moving from one chain to another, not a subscription and a redemption, and {len(dups)} month-end weekend rows on the fund page repeat the Friday before them.</div>
</section>

<div class="layout">
<div class="content">

<h2 id="days">Every published day</h2>
<p class="note">One square per business day the fund published a net shareholder cash flow, from the first day every chain with an event history covers. Select a day to see both numbers.</p>
<div class="chart">
  {day_grid(flows)}
  <div class="legend" aria-hidden="true"><span><i class="tie"></i>Ties to the dollar</span><span><i class="near"></i>Within $1,000</span><span><i class="timing"></i>Timing</span><span><i class="diff"></i>Does not tie</span></div>
  <div class="dayinfo" aria-live="polite"><p class="dhint">Select a day.</p></div>
</div>

<h2 id="chains">Each chain adds up on its own</h2>
<p class="note">A chain's supply today should equal every mint less every burn since its launch. A gap means the history is missing events, and nothing built on it can be trusted.</p>
<div class="scroll"><table class="ledger"><thead><tr><th>Chain</th><th class="num">Supply now</th><th class="num">Minted</th><th class="num">Burned</th><th class="num">Gap</th><th class="st">Status</th></tr></thead><tbody>
{"".join(chain_rows)}
</tbody></table></div>
<p class="note">Stellar's public node keeps a rolling window of history, so its roll starts mid-life with an opening balance. Base and Solana gave supply only: Base's public explorers and nodes refused log queries on this pull, and Solana's public node keeps no decoded history. These gaps are what a paid data source closes.</p>

<h2 id="fund">Onchain against the register</h2>
<p class="note">Onchain supply rolled back to each date the fund published shares outstanding. More shares onchain than in the register would be a break.</p>
<div class="scroll"><table class="ledger"><thead><tr><th>Date</th><th class="num">Shares outstanding</th><th class="num">Onchain</th><th class="num">Difference</th></tr></thead><tbody>
{tie_rows}
</tbody></table></div>

<h2 id="exceptions">Days that do not tie</h2>
<p class="note">Each is a question for the transfer agent: which holders moved that day, and on which chain. {("No event history from " + ", ".join(missing) + ", so flows there show up here.") if missing else ""}</p>
<div class="scroll"><table class="ledger"><thead><tr><th>Day</th><th class="num">Published</th><th class="num">Onchain</th><th class="num">Difference</th></tr></thead><tbody>
{diff_rows}
</tbody></table></div>
{f'<h3>Timing pairs</h3><p class="note">A difference that another day within a week reverses: booked on one day, settled on the other.</p><div class="scroll"><table class="ledger"><thead><tr><th>Days</th><th class="num">Difference</th></tr></thead><tbody>{timing_rows}</tbody></table></div>' if timing_rows else ""}
{f'<p class="note">{nice_date(pending[0]["date"])} shows {signed(pending[0]["onchain"])} shares onchain; the fund publishes that day&#39;s flow a day later.</p>' if pending else ""}

<h2 id="moves">Chain moves</h2>
<p class="note">A burn on one chain matched to a mint of the same amount on another within 24 hours, preferring the same holder. {len(moves)} moves, {sh(move_total)} shares. The largest:</p>
<div class="scroll"><table class="ledger"><thead><tr><th>Day</th><th>From and to</th><th class="num">Shares</th></tr></thead><tbody>
{move_rows}
</tbody></table></div>

<h2 id="agent">Ask the data</h2>
<p class="note">An analyst agent answers questions like "what were onchain subscriptions in October, excluding chain moves" from the same tables, and shows the SQL behind every number. Three questions have no answer in the data; answering one with a number is a critical failure.</p>
{eval_card(ev)}
{run1_note()}
</div>

<aside class="side" aria-label="About this build">
  <nav aria-label="On this page"><a href="#days">Every published day</a><a href="#chains">Each chain</a><a href="#fund">Against the register</a><a href="#exceptions">Days that do not tie</a><a href="#moves">Chain moves</a><a href="#agent">Ask the data</a></nav>
  <div><h3>Data</h3><p>Real, public data, pulled {esc(rep["fetched_at"][:10])}. Token history from public block explorers (Blockscout, Routescan) and nodes, Stellar Horizon and Solana RPC. Daily net shareholder cash flow and shares outstanding from the fund's public fund page. Nothing is synthetic. The data layer swaps to Allium's Explorer API with a key.</p></div>
  <div><h3>Run it yourself</h3><p>Python 3.11+.</p><pre>pip install -e ".[dev,agent]"
python scripts/pull.py
python scripts/run_recon.py
python -m agent.eval</pre></div>
  <div><a class="pill" href="{REPO}">Code on GitHub</a></div>
</aside>
</div>
</main>
<script>{JS}</script></body></html>
"""
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(page)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "demo_chrome.py"), str(DOCS / "index.html"), "--repo", REPO_NAME], check=True)
    print("wrote", DOCS / "index.html")


CSS = """
.head h1{margin:40px 0 14px}
.head .lead{max-width:40em}
.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.note{color:var(--ink-2);font-size:15px;max-width:44em;margin-top:14px}
h2+.note{margin-top:0}
.chip{display:inline-flex;align-items:center;gap:6px;min-height:24px;padding:0 10px;border-radius:999px;font:500 12px/1 var(--mono);letter-spacing:.04em;white-space:nowrap;border:1px solid transparent}
.chip.ok{background:var(--green-wash);color:var(--green)}
.chip.ok::before{content:"";width:8px;height:4px;border-left:1.5px solid currentColor;border-bottom:1.5px solid currentColor;transform:translateY(-2px) rotate(-45deg)}
.chip.brk{background:var(--ink);color:var(--paper)}
.chip.brk::before{content:"";width:7px;height:7px;border-radius:2px;background:var(--paper);transform:rotate(45deg)}
.chip.part{border-color:var(--ink);color:var(--ink);background:repeating-linear-gradient(135deg,transparent 0 4px,rgb(27 26 23/.08) 4px 6px)}
.chip.big{min-height:32px;padding:0 14px;font-size:13px}
.verdict{margin:36px 0 0;border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;overflow:hidden}
.vtop{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;padding:16px 24px;border-bottom:1px solid var(--rule)}
.vtop p{margin:0;color:var(--ink-2);font-size:15px;flex:1 1 18em}
.vbody{display:grid;grid-template-columns:minmax(0,17em) minmax(0,1fr);gap:28px 40px;padding:28px 24px;align-items:start}
.vnum b{display:block;white-space:nowrap;font:300 58px/1 var(--serif);letter-spacing:-.01em;font-variant-numeric:tabular-nums}
.vnum span{display:block;margin-top:10px;color:var(--ink-2);font-size:14px;line-height:1.45;max-width:17em}
.vline{font:300 25px/1.3 var(--serif);margin:0 0 12px;text-wrap:pretty}
.vsay p:last-child{color:var(--ink-2);margin:0;max-width:40em}
.vfoot{padding:14px 24px;border-top:1px solid var(--rule);font-size:15px;color:var(--ink-2)}
.vfoot b{color:var(--ink);font-weight:500}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 270px;gap:56px;align-items:start;margin-top:8px}
.side{position:sticky;top:24px;margin-top:64px;display:grid;gap:22px;font-size:14px;color:var(--ink-2)}
.side h3{margin:0 0 6px;font:500 13px/1.3 var(--sans);color:var(--ink)}
.side p{margin:0}
.side nav a{display:block;padding:5px 0;color:var(--ink-2);text-decoration:none;border-bottom:1px solid var(--rule-soft)}
.side nav a:hover{color:var(--ink)}
.side pre{font-size:12px;margin:6px 0 0}
h2[id]{scroll-margin-top:24px}
/* the day grid */
.chart{border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;padding:18px 24px 16px}
.gridscroll{overflow-x:auto;padding-bottom:4px}
.gridwrap{min-width:0;display:grid;grid-template-columns:minmax(0,1fr) 2.6em;grid-template-rows:auto auto;column-gap:8px}
.months{display:grid;grid-column:1;font:400 11px/1 var(--mono);color:var(--ink-2);margin-bottom:6px}
.months span{white-space:nowrap;overflow:visible}
.days{display:grid;grid-column:1;grid-row:2;grid-template-rows:repeat(5,auto);gap:3px}
.wd{grid-column:2;grid-row:2;display:grid;grid-template-rows:repeat(5,minmax(0,1fr));gap:3px;font:400 11px/1 var(--mono);color:var(--ink-2);align-items:center}
.day{display:block;aspect-ratio:1;width:100%;height:auto;min-height:0;min-width:0;padding:0;border-radius:3px;border:1.5px solid transparent;background:transparent;cursor:pointer}
.day.none{cursor:default}
.day.tie{background:var(--green)}
.day.near{background:var(--green-wash);border-color:var(--green)}
.day.timing{border-color:var(--ink);background:repeating-linear-gradient(135deg,transparent 0 2px,rgb(27 26 23/.35) 2px 3px)}
.day.diff{background:var(--ink)}
.day.pend{border:1.5px dashed var(--ink-2)}
.day.lit,.day:focus-visible{outline:2px solid var(--ink);outline-offset:1px}
.legend{display:flex;flex-wrap:wrap;gap:6px 20px;margin-top:14px;color:var(--ink-2);font-size:13px}
.legend span{display:inline-flex;align-items:center;gap:8px}
.legend i{width:12px;height:12px;border-radius:3px;border:1.5px solid transparent}
.legend .tie,.legend .pass{background:var(--green)}
.legend .near{background:var(--green-wash);border-color:var(--green)}
.legend .timing{border-color:var(--ink);background:repeating-linear-gradient(135deg,transparent 0 2px,rgb(27 26 23/.35) 2px 3px)}
.legend .diff,.legend .crit{background:var(--ink)}
.legend .fail{border-color:var(--ink)}
.dayinfo{margin-top:12px;border-top:1px solid var(--rule);padding-top:12px;min-height:3.2em;font-size:15px}
.dayinfo p{margin:0}
.dayinfo b{font-weight:500}
.dayinfo .dn{display:flex;flex-wrap:wrap;gap:4px 22px;font-variant-numeric:tabular-nums;color:var(--ink-2);margin-top:4px}
.dhint{color:var(--ink-2)}
/* ledgers */
.ledger td,.ledger th{padding-left:0}
.ledger td+td,.ledger th+th{padding-left:16px}
.ledger .st{text-align:right;width:1%;white-space:nowrap}
.ledger tr.break td{background:rgb(27 26 23/.045)}
.ch{font-size:12.5px;color:var(--ink-2);margin-top:2px;font-family:var(--mono)}
h3{margin:28px 0 6px}
/* agent eval card */
.ev{margin-top:20px}
.vhead{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 24px;padding:18px 24px;border-bottom:1px solid var(--rule)}
.vhead h2{all:unset;font:300 22px/1.2 var(--serif)}
.vhead p{margin:0;color:var(--ink-2);font-size:15px}
.vhead p b{color:var(--ink);font-weight:500}
.vrow{display:grid;grid-template-columns:minmax(0,13em) minmax(0,1fr) 7.5em 5.5em;align-items:center;gap:20px;padding:22px 24px}
.vwho b{display:block;font:300 20px/1.2 var(--serif)}
.vwho span{display:block;color:var(--ink-2);font-size:14px;line-height:1.4;margin-top:4px}
.strip{display:grid;grid-template-columns:repeat(20,minmax(0,1fr));gap:4px}
.cell{display:block;aspect-ratio:1;border-radius:4px;border:1.5px solid transparent}
.cell.pass{background:var(--green)}.cell.fail{background:var(--paper);border-color:var(--ink)}.cell.crit{background:var(--ink)}
.vscore b{font:300 44px/1 var(--serif)}
.vscore span{display:block;color:var(--ink-2);font-size:13px;line-height:1.35;margin-top:4px}
.gate{justify-self:end;display:inline-flex;align-items:center;justify-content:center;min-height:32px;padding:0 14px;border-radius:999px;font:500 13px/1 var(--mono);letter-spacing:.06em}
.gate.go{background:var(--green-wash);color:var(--green)}.gate.nogo{background:var(--ink);color:var(--paper)}
.ev .legend{margin:0;padding:14px 24px;border-top:1px solid var(--rule)}
#cases{margin-top:18px}
#cases .n{font-family:var(--mono);font-size:13px;white-space:nowrap}
#cases .tx{max-width:380px}
#cases details{margin-top:6px;font-size:13px;color:var(--ink-2)}
#cases details pre{white-space:pre-wrap;font-size:12px}
.v{white-space:nowrap;font-weight:500}.v.ok{color:var(--green)}
@media (max-width:1000px){
 .layout{grid-template-columns:minmax(0,1fr);gap:0}
 .side{position:static;margin-top:48px}
 .vrow{grid-template-columns:minmax(0,1fr) auto;gap:14px 16px}
 .vrow .strip{grid-column:1/-1;grid-row:2}
 .vscore{grid-row:3}.vrow .gate{grid-row:3}
}
@media (max-width:760px){
 .vbody{grid-template-columns:minmax(0,1fr);gap:18px}
 .vnum b{font-size:52px}
 .vline{font-size:21px}
}
@media (max-width:640px){
 .vtop,.vbody,.vfoot,.vhead,.vrow{padding-left:18px;padding-right:18px}
 .chart{padding:14px 12px}
 .days,.wd{gap:2px}
 .day{border-radius:2px;border-width:1px}
 .gridwrap{width:max-content}
 .days,.months{grid-auto-columns:11px}
 .ledger .ch{display:none}
 .ledger td+td,.ledger th+th{padding-left:10px}
 .ledger{font-size:13px}
}
"""

JS = """
const info=document.querySelector('.dayinfo');
const days=[...document.querySelectorAll('.day[data-day]')];
function show(b){
 days.forEach(x=>x.classList.toggle('lit',x===b));
 const d=JSON.parse(b.dataset.day);
 const parts=[];
 parts.push('<span>Published '+(d.p===null?'not yet':d.p)+'</span>');
 parts.push('<span>Onchain '+d.o+'</span>');
 if(d.x!==null)parts.push('<span>Difference '+d.x+'</span>');
 if(d.q)parts.push('<span>Reversed on '+d.q+'</span>');
 info.innerHTML='<p><b>'+d.d+'</b>, '+d.s.toLowerCase()+'</p><p class="dn">'+parts.join('')+'</p>';
}
days.forEach(b=>{b.addEventListener('click',()=>show(b));b.addEventListener('focus',()=>show(b));});
const gs=document.querySelector('.gridscroll');if(gs)gs.scrollLeft=gs.scrollWidth;
const firstDiff=document.querySelector('.day.diff')||days[days.length-1];
if(firstDiff)show(firstDiff);
"""

if __name__ == "__main__":
    main()
