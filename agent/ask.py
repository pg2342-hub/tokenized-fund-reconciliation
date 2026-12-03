"""An analyst agent: answers a fund operations question by querying the reconciliation tables.

Every number in an answer must come from a query it ran; the last line is `ANSWER: <value>` so the
eval can score it, and the reply lists the SQL behind the number. The tables are filled from public
chains today and from Allium with a key (recon/sources), so the agent's job does not change with the source.

    python -m agent.ask "How many shares moved between chains in October 2026?"
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
import time

from recon.store import DESCRIBE

MODEL = "claude-opus-5-5"
PRICE_IN, PRICE_OUT = 4.00 / 1e6, 20.00 / 1e6  # $ per token, Claude Opus 5.5 list price

SYSTEM = f"""You answer questions from a fund operations analyst about a tokenized US Treasury money market fund
whose shares exist on several blockchains and in an offchain register kept by the fund's transfer agent.

{DESCRIBE}
Rules:
- Use the run_sql tool for every number. Never estimate, and never use a number you did not query.
- Amounts are shares; at the fund's $1.00 NAV target one share is about one dollar, but say shares.
- Subscriptions and redemptions exclude chain moves (is_chain_move = 1) unless the question asks about moves.
- If the tables cannot answer the question (a chain with no history, a date outside the data), say so plainly
  and answer `n/a`. Do not fill the gap.
- Keep the answer to a few sentences, then list the SQL you used, then end with one line: `ANSWER: <value>`
  where value is a plain number (no commas or units), a short word, or n/a."""

TOOL = {
    "name": "run_sql",
    "description": "Run one read-only SQLite query (SELECT or WITH) against the reconciliation tables. Returns up to 50 rows as JSON.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {"sql": {"type": "string", "description": "A single SELECT or WITH statement."}},
        "required": ["sql"],
        "additionalProperties": False,
    },
}


def run_sql(db: sqlite3.Connection, sql: str) -> dict:
    s = sql.strip().rstrip(";")
    if not re.match(r"(?is)^\s*(select|with)\b", s) or ";" in s:
        return {"error": "only one SELECT or WITH statement is allowed"}
    try:
        cur = db.execute(s)
        cols = [c[0] for c in cur.description or []]
        rows = cur.fetchmany(50)
        return {"columns": cols, "rows": rows, "truncated": len(rows) == 50}
    except sqlite3.Error as e:
        return {"error": str(e)}


def ask(db: sqlite3.Connection, question: str, client=None, max_turns: int = 8) -> dict:
    import anthropic

    client = client or anthropic.Anthropic(max_retries=10)  # the key is shared; ride out 429s
    messages = [{"role": "user", "content": question}]
    queries, tin, tout, t0 = [], 0, 0, time.time()
    for _ in range(max_turns):
        resp = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM,
            tools=[TOOL],
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=messages,
        )
        tin += resp.usage.input_tokens
        tout += resp.usage.output_tokens
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "refusal":
            break
        uses = [b for b in resp.content if b.type == "tool_use"]
        if resp.stop_reason != "tool_use" or not uses:
            break
        results = []
        for u in uses:
            sql = u.input.get("sql", "") if isinstance(u.input, dict) else ""
            out = run_sql(db, sql)
            queries.append({"sql": sql, "ok": "error" not in out})
            results.append(
                {"type": "tool_result", "tool_use_id": u.id, "content": json.dumps(out, default=str), "is_error": "error" in out}
            )
        messages.append({"role": "user", "content": results})
    text = (
        "\n".join(b.text for b in messages[-1]["content"] if getattr(b, "type", None) == "text")
        if messages[-1]["role"] == "assistant"
        else ""
    )
    m = re.findall(r"ANSWER:\s*([^\n]+)", text)
    return {
        "question": question,
        "text": text,
        "answer": m[-1].strip() if m else None,
        "queries": queries,
        "stop_reason": resp.stop_reason,
        "input_tokens": tin,
        "output_tokens": tout,
        "cost_usd": round(tin * PRICE_IN + tout * PRICE_OUT, 4),
        "seconds": round(time.time() - t0, 1),
    }


if __name__ == "__main__":
    from agent.data import load_db

    print(json.dumps(ask(load_db(), " ".join(sys.argv[1:])), indent=1, default=str))
