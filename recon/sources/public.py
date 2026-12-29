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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO_TOPIC = "0x" + "0" * 64
UA = {
    "User-Agent": "tokenized-fund-reconciliation/0.2 (+https://github.com/pg2342-hub/tokenized-fund-reconciliation)",
    "Content-Type": "application/json",
    "Accept": "application/json",
}


class SourceError(RuntimeError):
    pass


def _post(url: str, payload: dict, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _get(url: str, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"], "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


class Rpc:
    """JSON-RPC with failover across the endpoints listed for a chain."""

    def __init__(self, urls: list[str], tries: int = 3):
        self.urls, self.tries, self.calls, self.good = list(urls), tries, 0, 0

    def call(self, method: str, params: list):
        last = None
        for attempt in range(self.tries):
            too_wide = 0
            # Start from the endpoint that last worked; public nodes differ a lot in what they serve.
            for url in self.urls[self.good :] + self.urls[: self.good]:
                self.calls += 1
                try:
                    out = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
                except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                    last = f"{url}: {e}"
                    if method == "eth_getLogs" and "400" in str(e):
                        too_wide += 1
                        if too_wide == len(self.urls):
                            raise RangeTooWide(last) from e
                    if "429" in str(e):
                        time.sleep(2)
                    continue
                if "error" in out:
                    last = f"{url}: {out['error']}"
                    # Only a log query can be "too wide". Nodes set very different limits (50 blocks on one,
                    # unlimited on the next), so try the other nodes before asking the caller to narrow.
                    if method == "eth_getLogs" and _is_range_error(out["error"]):
                        too_wide += 1
                        if too_wide == len(self.urls):
                            raise RangeTooWide(str(out["error"]))
                    continue
                if out.get("result") is None and method == "eth_getBlockByNumber":
                    last = f"{url}: block not served (history expired on this node)"
                    continue
                self.good = self.urls.index(url)
                return out["result"]
            time.sleep(1.5 * (attempt + 1))
        raise SourceError(f"{method} failed: {last}")


class RangeTooWide(Exception):
    pass


def _is_range_error(err) -> bool:
    text = json.dumps(err).lower()
    if "rate" in text or "429" in text:
        return False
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
    events, how, start, supply_block = [], "rpc", None, head
    explorer_errors = []
    for base in dep.get("explorers", []):
        try:
            events, last = explorer_mint_burn(dep, base, decimals)
        except Exception as e:  # noqa: BLE001 - try the next explorer, then the node
            explorer_errors.append(f"{base.split('/')[2]}: {str(e)[:120]}")
            continue
        how = f"explorer ({base.split('/')[2]})"
        # The explorer can trail the chain head by a few blocks. Rather than read that tail with a log
        # query (the thing public nodes refuse most), read supply at the explorer's own last block.
        if last < head:
            try:
                if head - last > 5_000:
                    raise SourceError(f"explorer is {head - last} blocks behind the node")
                supply_raw = int(rpc.call("eth_call", [{"to": token, "data": "0x18160ddd"}, hex(last)]), 16)
                supply_block = last
            except (SourceError, ValueError) as e:
                try:
                    tail, _ = rpc_mint_burn(rpc, dep, decimals, last + 1, head)
                except SourceError as e2:
                    explorer_errors.append(
                        f"{base.split('/')[2]}: supply at its last block failed ({str(e)[:80]}); tail failed ({str(e2)[:80]})"
                    )
                    events, how = [], "rpc"
                    break
                events += tail
                how += " + node tail"
        events = [e for e in events if e["block"] <= supply_block]
        break
    if not how.startswith("explorer"):
        try:
            saved, start = checkpoint(dep)
            start = start or dep.get("start_block") or block_at(rpc, start_ts, head)
            events, _ = rpc_mint_burn(rpc, dep, decimals, start, head)
            events = saved + events
        except SourceError as e:
            # Supply still counts in the fund tie; only this chain's daily flows are lost.
            return {
                "chain": dep["chain"],
                "status": "ok",
                "decimals": decimals,
                "supply": supply_raw / 10**decimals,
                "head_block": head,
                "events": [],
                "history": "none",
                "note": f"history not read: {str(e)[:160]}; explorers: {'; '.join(explorer_errors) or 'none listed'}"[:400],
                "rpc_calls": rpc.calls,
            }
    uniq = {(e["tx"], e["log_index"]): e for e in events}
    events = sorted(uniq.values(), key=lambda e: (e["block"], e["log_index"]))
    return {
        "chain": dep["chain"],
        "status": "ok",
        "decimals": decimals,
        "supply": supply_raw / 10**decimals,
        "head_block": head,
        "supply_block": supply_block,
        "start_block": start,
        "events": events,
        "events_from": how,
        "history": "full",
        "rpc_calls": rpc.calls,
        "explorer_errors": explorer_errors,
    }


def checkpoint(dep: dict) -> tuple[list[dict], int | None]:
    """Mints and burns already read up to a settled block, and the next block to read. Past blocks do not
    change, so a chain whose nodes only serve short log ranges need not be re-read from the start each day.
    The reconciler still compares supply with the full history, so a wrong or short file shows as a break."""
    if not dep.get("checkpoint"):
        return [], None
    saved = json.loads((ROOT / dep["checkpoint"]).read_text())
    if saved["token"].lower() != dep["token"].lower():
        raise ValueError(f"{dep['checkpoint']} is for a different token")
    return [e for e in saved["events"] if e["block"] <= saved["through_block"]], saved["through_block"] + 1


def rpc_mint_burn(rpc: Rpc, dep: dict, decimals: int, start: int, head: int, max_chunk: int = 2_000_000):
    """Mints and burns from eth_getLogs, narrowing the block range whenever a node refuses it."""
    token, events, block_ts = dep["token"], [], {}
    max_chunk = dep.get("log_range", max_chunk)  # ask for what the node serves; each refusal costs seconds
    lo, chunk = start, min(max_chunk, 50_000)
    while lo <= head:
        hi = min(head, lo + chunk - 1)
        try:
            rng = {"address": token, "fromBlock": hex(lo), "toBlock": hex(hi)}
            logs = rpc.call("eth_getLogs", [{**rng, "topics": [TRANSFER, ZERO_TOPIC]}])
            logs += rpc.call("eth_getLogs", [{**rng, "topics": [TRANSFER, None, ZERO_TOPIC]}])
        except RangeTooWide:
            if chunk <= 500:
                raise
            chunk //= 4
            continue
        except SourceError:
            if chunk <= 500:
                raise
            chunk //= 4
            time.sleep(3)
            continue
        for lg in logs:
            frm, to = lg["topics"][1], lg["topics"][2]
            if frm != ZERO_TOPIC and to != ZERO_TOPIC:
                continue
            bn = int(lg["blockNumber"], 16)
            if bn not in block_ts:
                block_ts[bn] = int(rpc.call("eth_getBlockByNumber", [hex(bn), False])["timestamp"], 16)
            events.append(_event(dep, lg, bn, block_ts[bn], decimals))
        lo = hi + 1
        chunk = min(max_chunk, chunk * 2)
    uniq = {(e["tx"], e["log_index"]): e for e in events}
    return sorted(uniq.values(), key=lambda e: (e["block"], e["log_index"])), head


def _event(dep: dict, lg: dict, bn: int, ts: int, decimals: int) -> dict:
    frm, to = lg["topics"][1], lg["topics"][2]
    kind = "mint" if frm == ZERO_TOPIC else "burn"
    holder = "0x" + (to if kind == "mint" else frm)[-40:]
    li = lg.get("logIndex") or "0x0"
    return {
        "chain": dep["chain"],
        "time": _iso(ts),
        "block": bn,
        "tx": lg["transactionHash"],
        "log_index": _hexint(li),
        "kind": kind,
        "amount": int(lg["data"], 16) / 10**decimals,
        "holder": holder.lower(),
    }


def _hexint(v) -> int:
    if isinstance(v, int):
        return v
    v = str(v).strip()
    if v in ("", "0x"):
        return 0  # some explorers write index 0 as a bare "0x"
    return int(v, 16) if v.startswith("0x") else int(v)


def explorer_mint_burn(dep: dict, base: str, decimals: int):
    """Mints and burns from an Etherscan-compatible explorer API (Blockscout, Routescan): Transfer logs
    with the zero address as sender or receiver, paged by block. Far fewer calls than a node."""
    token, events, last = dep["token"], [], 0
    for side in ("topic1", "topic2"):
        frm = 0
        while True:
            q = (
                f"{base}?module=logs&action=getLogs&address={token}&fromBlock={frm}&toBlock=latest"
                f"&topic0={TRANSFER}&{side}={ZERO_TOPIC}&topic0_{side[-1]}_opr=and"
            )
            out = _get(q, timeout=60)
            rows = out.get("result")
            if not isinstance(rows, list):  # null means refused ("chain not supported"), not "no transfers"
                raise SourceError(f"explorer: {str(rows or out.get('message'))[:120]}")
            for lg in rows:
                bn = _hexint(lg["blockNumber"])
                events.append(_event(dep, lg, bn, _hexint(lg["timeStamp"]), decimals))
                last = max(last, bn)
            if len(rows) < 1000:
                break
            frm = _hexint(rows[-1]["blockNumber"])  # re-read that block; duplicates are dropped below
            time.sleep(0.3)
        time.sleep(0.3)
    uniq = {(e["tx"], e["log_index"]): e for e in events}
    status = _get(f"{base}?module=block&action=eth_block_number", timeout=30).get("result")
    try:
        last = max(last, _hexint(status))
    except (TypeError, ValueError):
        pass
    return sorted(uniq.values(), key=lambda e: (e["block"], e["log_index"])), last


def block_at(rpc: Rpc, ts: int, head: int) -> int:
    """The first block at or after a timestamp, by binary search on headers (no archive node needed)."""
    lo, hi = 0, head
    while lo < hi:
        mid = (lo + hi) // 2
        try:
            t = int(rpc.call("eth_getBlockByNumber", [hex(mid), False])["timestamp"], 16)
        except SourceError:
            t = -1  # no node serves this old a block; the token is younger than it anyway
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
    """Issued amount from Horizon, plus every operation that issues the asset (a mint) or takes it back (a burn)."""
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
    # Operations, not just payments: a regulated asset can also be issued into a claimable balance and
    # taken back by clawback, and neither shows up as a payment.
    events, calls, seen, first = [], 1, {}, None
    asset = f"{a['asset_code']}:{issuer}"
    url = f"{base}/accounts/{issuer}/operations?limit=200&order=asc&include_failed=false"
    while url and calls < 600:
        page = _get(url)
        calls += 1
        recs = page["_embedded"]["records"]
        for op in recs:
            t = op.get("type")
            first = first or op
            seen[t] = seen.get(t, 0) + 1
            kind, amount, holder = None, None, None
            if t in ("payment", "path_payment_strict_send", "path_payment_strict_receive"):
                if op.get("asset_code") != a["asset_code"]:
                    continue
                if op.get("from") == issuer and op.get("to") != issuer:
                    kind, holder = "mint", op.get("to")
                elif op.get("to") == issuer and op.get("from") != issuer:
                    kind, holder = "burn", op.get("from")
                amount = op.get("amount")
            elif t == "create_claimable_balance" and op.get("source_account") == issuer and op.get("asset") == asset:
                kind, amount, holder = "mint", op.get("amount"), "claimable_balance"
            elif t == "clawback" and op.get("asset_code") == a["asset_code"]:
                kind, amount, holder = "burn", op.get("amount"), op.get("from")
            if not kind or amount is None:
                continue
            events.append(
                {
                    "chain": dep["chain"],
                    "time": op["created_at"],
                    "block": None,
                    "tx": op["transaction_hash"],
                    "kind": kind,
                    "amount": float(amount),
                    "holder": holder,
                    "op": t,
                }
            )
        url = page["_links"]["next"]["href"] if len(recs) == 200 else None
    out = {
        "chain": dep["chain"],
        "status": "ok",
        "asset_code": a["asset_code"],
        "decimals": 7,
        "supply": supply,
        "events": events,
        "history": "full" if calls < 600 else "partial",
        "operation_types": seen,
        "rpc_calls": calls,
    }
    # Public Horizon keeps a rolling window of history, not the full ledger. If the issuer's own
    # creation is no longer served, the window starts mid-life and supply carries an opening balance
    # this source cannot see. Say so instead of reporting it as a break.
    if first is not None and first.get("type") != "create_account":
        root = _get(f"{base}/")
        out.update(
            history="window",
            history_from=first["created_at"],
            history_elder_ledger=root.get("history_elder_ledger"),
            opening_balance=supply - sum(e["amount"] if e["kind"] == "mint" else -e["amount"] for e in events),
        )
    return out


READERS = {"evm": evm_reading, "solana": solana_reading, "stellar": stellar_reading}


def read_deployment(dep: dict, start_ts: int) -> dict:
    t0 = time.time()
    try:
        out = READERS[dep["kind"]](dep, start_ts)
    except Exception as e:  # noqa: BLE001 - one chain failing must not stop the others
        import traceback

        where = traceback.extract_tb(e.__traceback__)[-1]
        out = {"chain": dep["chain"], "status": "error", "error": f"{type(e).__name__}: {str(e)[:300]} (line {where.lineno})"}
    out["seconds"] = round(time.time() - t0, 1)
    out["source"] = "public"
    return out
