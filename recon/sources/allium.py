"""Allium adapter: the same readings as public.py, from Allium's Explorer SQL API.

Allium gives API keys through an access request, not self-serve sign-up, so this adapter has not been
run against the live service. It is written against Allium's public docs (docs.allium.so, read
2026-12-03): Explorer queries run asynchronously at
    POST https://api.allium.so/api/v1/explorer/queries/{query_id}/run-async
with the key in an X-API-KEY header, then poll the run's status and fetch its results.

Set ALLIUM_API_KEY and ALLIUM_QUERY_ID (a saved Explorer query that takes chain, token and start
parameters and returns mint and burn rows) and run `python scripts/pull.py --source allium`.
The table and column names inside that saved query are Allium's to confirm; the reconciler only
needs the columns this module returns.
"""

from __future__ import annotations

import json
import os
import time
import urllib.request

BASE = "https://api.allium.so/api/v1/explorer"


def _req(method: str, url: str, key: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"X-API-KEY": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def run_query(query_id: str, params: dict, key: str, wait: int = 300) -> list[dict]:
    run = _req("POST", f"{BASE}/queries/{query_id}/run-async", key, {"parameters": params})
    run_id = run["run_id"]
    t0 = time.time()
    while time.time() - t0 < wait:
        status = _req("GET", f"{BASE}/query-runs/{run_id}/status", key)
        if status in ("success", {"status": "success"}) or (isinstance(status, dict) and status.get("status") == "success"):
            return _req("GET", f"{BASE}/query-runs/{run_id}/results?f=json", key)["data"]
        if isinstance(status, dict) and status.get("status") in ("failed", "canceled"):
            raise RuntimeError(f"Allium query run {run_id} {status['status']}")
        time.sleep(3)
    raise TimeoutError(f"Allium query run {run_id} still running after {wait}s")


def allium_reading(dep: dict, start_ts: int) -> dict:
    key, qid = os.environ.get("ALLIUM_API_KEY"), os.environ.get("ALLIUM_QUERY_ID")
    if not key or not qid:
        return {"chain": dep["chain"], "status": "skipped", "note": "no ALLIUM_API_KEY / ALLIUM_QUERY_ID", "source": "allium"}
    token = dep.get("token") or dep.get("issuer")
    rows = run_query(qid, {"chain": dep["chain"], "token": token, "start_ts": start_ts}, key)
    events = [
        {
            "chain": dep["chain"],
            "time": r["block_timestamp"],
            "block": r.get("block_number"),
            "tx": r["transaction_hash"],
            "kind": r["kind"],
            "amount": float(r["amount"]),
            "holder": (r.get("holder") or "").lower(),
        }
        for r in rows
        if r.get("kind") in ("mint", "burn")
    ]
    supply = next((float(r["supply"]) for r in rows if r.get("kind") == "supply"), None)
    return {"chain": dep["chain"], "status": "ok", "supply": supply, "events": events, "history": "full", "source": "allium"}
