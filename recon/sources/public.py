"""Read a tokenized fund's supply and its mint and burn history from public chain endpoints.

This is the stand-in for Allium's data layer (see allium.py). It returns the same shapes, so the
reconciler does not care which source filled them. Public nodes are slow, rate limited and differ
from chain to chain, which is most of the reason a fund would buy this data instead.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO_TOPIC = "0x" + "0" * 64
UA = {"User-Agent": "tokenized-fund-reconciliation/0.1", "Content-Type": "application/json"}


class SourceError(RuntimeError):
    pass


def _post(url: str, payload: dict, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _get(url: str, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


class Rpc:
    """JSON-RPC with failover across the endpoints listed for a chain."""

    def __init__(self, urls: list[str], tries: int = 3):
        self.urls, self.tries, self.calls = list(urls), tries, 0

    def call(self, method: str, params: list):
        last = None
        for attempt in range(self.tries):
            for url in self.urls:
                self.calls += 1
                try:
                    out = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
                except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                    last = f"{url}: {e}"
                    continue
                if "error" in out:
                    last = f"{url}: {out['error']}"
                    # A range or size error is the caller's to handle; do not retry it elsewhere forever.
                    if _is_range_error(out["error"]):
                        raise RangeTooWide(str(out["error"]))
                    continue
                return out["result"]
            time.sleep(1.5 * (attempt + 1))
        raise SourceError(f"{method} failed: {last}")


class RangeTooWide(Exception):
    pass


def _is_range_error(err) -> bool:
    text = json.dumps(err).lower()
    return any(k in text for k in ("range", "too many", "limit", "exceed", "10000", "response size", "block"))


def _iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- EVM chains


def evm_reading(dep: dict, start_ts: int, max_chunk: int = 2_000_000) -> dict:
    """Current totalSupply (state) and every mint and burn since start_ts (events)."""
    rpc = Rpc(dep["rpc"])
    token = dep["token"]
    head = int(rpc.call("eth_blockNumber", []), 16)
    code = rpc.call("eth_getCode", [token, "latest"])
    if code in ("0x", "0x0", None):
        return {"chain": dep["chain"], "status": "no_contract", "head_block": head, "rpc_calls": rpc.calls}
    decimals = int(rpc.call("eth_call", [{"to": token, "data": "0x313ce567"}, "latest"]), 16)
    supply_raw = int(rpc.call("eth_call", [{"to": token, "data": "0x18160ddd"}, head and hex(head)]), 16)
    start = dep.get("start_block") or block_at(rpc, start_ts, head)

    events, block_ts = [], {}
    lo, chunk = start, min(max_chunk, 50_000)
    while lo <= head:
        hi = min(head, lo + chunk - 1)
        try:
            logs = rpc.call(
                "eth_getLogs",
                [{"address": token, "fromBlock": hex(lo), "toBlock": hex(hi), "topics": [TRANSFER]}],
            )
        except (RangeTooWide, SourceError):
            if chunk <= 500:
                raise
            chunk //= 4
            continue
        for lg in logs:
            frm, to = lg["topics"][1], lg["topics"][2]
            if frm != ZERO_TOPIC and to != ZERO_TOPIC:
                continue
            bn = int(lg["blockNumber"], 16)
            if bn not in block_ts:
                blk = rpc.call("eth_getBlockByNumber", [hex(bn), False])
                block_ts[bn] = int(blk["timestamp"], 16)
            kind = "mint" if frm == ZERO_TOPIC else "burn"
            holder = "0x" + (to if kind == "mint" else frm)[-40:]
            events.append(
                {
                    "chain": dep["chain"],
                    "time": _iso(block_ts[bn]),
                    "block": bn,
                    "tx": lg["transactionHash"],
                    "kind": kind,
                    "amount": int(lg["data"], 16) / 10**decimals,
                    "holder": holder.lower(),
                }
            )
        lo = hi + 1
        chunk = min(max_chunk, chunk * 2)
    return {
        "chain": dep["chain"],
        "status": "ok",
        "decimals": decimals,
        "supply": supply_raw / 10**decimals,
        "head_block": head,
        "start_block": start,
        "events": events,
        "history": "full",
        "rpc_calls": rpc.calls,
    }


def block_at(rpc: Rpc, ts: int, head: int) -> int:
    """The first block at or after a timestamp, by binary search on headers (no archive node needed)."""
    lo, hi = 0, head
    while lo < hi:
        mid = (lo + hi) // 2
        t = int(rpc.call("eth_getBlockByNumber", [hex(mid), False])["timestamp"], 16)
        if t < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


# ---------------------------------------------------------------- Solana


def solana_reading(dep: dict, start_ts: int) -> dict:
    """Supply only. Mint and burn history on Solana means decoding every transaction that touched the mint,
    which a public node rate-limits hard; this is the first thing the Allium adapter replaces."""
    rpc = Rpc(dep["rpc"])
    try:
        res = rpc.call("getTokenSupply", [dep["token"]])
    except SourceError as e:
        if "could not find" in str(e).lower() or "invalid" in str(e).lower():
            return {"chain": dep["chain"], "status": "no_contract", "rpc_calls": rpc.calls, "note": str(e)[:200]}
        raise
    v = res["value"]
    return {
        "chain": dep["chain"],
        "status": "ok",
        "decimals": v["decimals"],
        "supply": int(v["amount"]) / 10 ** v["decimals"],
        "events": [],
        "history": "none",
        "rpc_calls": rpc.calls,
    }


# ---------------------------------------------------------------- Stellar


def stellar_reading(dep: dict, start_ts: int) -> dict:
    """Issued amount from Horizon, plus every payment out of the issuer (a mint) and back to it (a burn)."""
    base = dep["rpc"][0].rstrip("/")
    issuer = dep["issuer"]
    assets = _get(f"{base}/assets?asset_issuer={issuer}&limit=50")["_embedded"]["records"]
    if not assets:
        return {"chain": dep["chain"], "status": "no_contract", "rpc_calls": 1}
    a = assets[0]
    bal = a.get("balances", {})
    supply = sum(float(bal.get(k, 0) or 0) for k in ("authorized", "authorized_to_maintain_liabilities", "unauthorized"))
    supply += float(a.get("claimable_balances_amount", 0) or 0) + float(a.get("liquidity_pools_amount", 0) or 0)
    supply += float(a.get("contracts_amount", 0) or 0)
    events, calls = [], 1
    url = f"{base}/accounts/{issuer}/payments?limit=200&order=asc&include_failed=false"
    while url and calls < 400:
        page = _get(url)
        calls += 1
        recs = page["_embedded"]["records"]
        for p in recs:
            if p.get("asset_code") != a["asset_code"] or p.get("type") not in (
                "payment",
                "path_payment_strict_send",
                "path_payment_strict_receive",
            ):
                continue
            kind = "mint" if p.get("from") == issuer else "burn" if p.get("to") == issuer else None
            if not kind:
                continue
            events.append(
                {
                    "chain": dep["chain"],
                    "time": p["created_at"],
                    "block": None,
                    "tx": p["transaction_hash"],
                    "kind": kind,
                    "amount": float(p["amount"]),
                    "holder": p["to"] if kind == "mint" else p["from"],
                }
            )
        url = page["_links"]["next"]["href"] if len(recs) == 200 else None
    return {
        "chain": dep["chain"],
        "status": "ok",
        "asset_code": a["asset_code"],
        "decimals": 7,
        "supply": supply,
        "events": events,
        "history": "full" if calls < 400 else "partial",
        "rpc_calls": calls,
    }


READERS = {"evm": evm_reading, "solana": solana_reading, "stellar": stellar_reading}


def read_deployment(dep: dict, start_ts: int) -> dict:
    t0 = time.time()
    try:
        out = READERS[dep["kind"]](dep, start_ts)
    except Exception as e:  # noqa: BLE001 - one chain failing must not stop the others
        out = {"chain": dep["chain"], "status": "error", "error": f"{type(e).__name__}: {str(e)[:300]}"}
    out["seconds"] = round(time.time() - t0, 1)
    out["source"] = "public"
    return out
