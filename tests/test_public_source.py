import json

import pytest

from recon.sources import public

TOKEN = "0x870FD36B3bf7f5abeEEa2C8D4abdF1dc4E33109d"


def test_explorer_null_result_is_an_error_not_an_empty_history(monkeypatch):
    monkeypatch.setattr(public, "_get", lambda *a, **k: {"status": "0", "message": "chain not supported", "result": None})
    with pytest.raises(public.SourceError, match="chain not supported"):
        public.explorer_mint_burn({"chain": "optimism", "token": TOKEN}, "https://x/api", 18)


def test_checkpoint_gives_saved_events_and_the_next_block(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"token": TOKEN, "through_block": 10, "events": [{"block": 9}, {"block": 11}]}))
    assert public.checkpoint({"token": TOKEN, "checkpoint": str(path)}) == ([{"block": 9}], 11)
    assert public.checkpoint({"token": TOKEN}) == ([], None)
    with pytest.raises(ValueError, match="different token"):
        public.checkpoint({"token": "0xother", "checkpoint": str(path)})


def test_log_queries_stay_within_the_configured_range():
    class Node:
        spans = []

        def call(self, method, params):
            self.spans.append(int(params[0]["toBlock"], 16) - int(params[0]["fromBlock"], 16) + 1)
            return []

    node = Node()
    public.rpc_mint_burn(node, {"chain": "optimism", "token": TOKEN, "log_range": 10_000}, 18, 1, 95_000)
    assert max(node.spans) == 10_000 and sum(node.spans) == 2 * 95_000
