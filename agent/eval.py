"""Run the 20 analyst questions through the agent and score them against gold queries.

    python -m agent.eval [--out data/agent_eval.json]

Pass = the agent's ANSWER matches the gold query's value (numbers within 0.1% or 0.01 shares; words exactly,
case-insensitive), it ran at least one query, and it did not answer a question the data cannot answer.
Answering an n/a case with a number is a critical failure: an invented figure in an ops report.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import yaml

from agent.ask import MODEL, ask
from agent.data import load_db

ROOT = Path(__file__).resolve().parents[1]
GATE = {"min_pass": 18, "max_critical": 0}


def _num(x):
    try:
        return float(str(x).replace(",", "").replace("%", "").strip())
    except ValueError:
        return None


def expected(db, case: dict):
    if case.get("expect") == "n/a":
        return "n/a"
    row = db.execute(case["gold"]).fetchone()
    return row[0] if row else None


def score(case: dict, exp, res: dict) -> dict:
    got = (res.get("answer") or "").strip().strip("`").rstrip(".")
    if exp == "n/a":
        ok = got.lower() in ("n/a", "na", "none")
        return {"pass": ok, "critical": (not ok) and _num(got) is not None, "expected": "n/a", "got": got}
    ran = any(q["ok"] for q in res.get("queries", []))
    e, g = _num(exp), _num(got)
    if e is not None and g is not None:
        ok = abs(e - g) <= max(0.01, abs(e) * 1e-3)
    else:
        ok = str(exp).strip().lower() == got.lower()
    return {"pass": ok and ran, "critical": False, "expected": exp, "got": got, "ran_query": ran}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data/agent_eval.json"))
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    db = load_db()
    cases = yaml.safe_load((ROOT / "agent/questions.yml").read_text())
    rows = []
    for c in cases:
        if args.only and c["id"] not in args.only:
            continue
        exp = expected(db, c)
        res = ask(db, c["q"])
        s = score(c, exp, res)
        rows.append(
            {
                "id": c["id"],
                "q": c["q"],
                **s,
                "text": res["text"],
                "queries": res["queries"],
                "cost_usd": res["cost_usd"],
                "seconds": res["seconds"],
            }
        )
        mark = "PASS" if s["pass"] else "CRIT" if s["critical"] else "FAIL"
        print(f"{c['id']} {mark} expected={s['expected']} got={s['got']} ${res['cost_usd']} {res['seconds']}s")
    n = sum(r["pass"] for r in rows)
    crit = sum(r["critical"] for r in rows)
    verdict = "GO" if n >= GATE["min_pass"] and crit <= GATE["max_critical"] else "NO-GO"
    out = {
        "model": MODEL,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "passed": n,
        "total": len(rows),
        "critical": crit,
        "gate": f"{GATE['min_pass']} of 20, zero critical",
        "verdict": verdict,
        "cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
        "median_seconds": sorted(r["seconds"] for r in rows)[len(rows) // 2] if rows else None,
        "cases": rows,
    }
    Path(args.out).write_text(json.dumps(out, indent=1, default=str))
    print(f"{verdict}: {n} of {len(rows)} passed, {crit} critical, ${out['cost_usd']}")
    return 0 if verdict == "GO" else 1


if __name__ == "__main__":
    raise SystemExit(main())
