from agent.ask import run_sql
from agent.eval import score
from recon.reconcile import reconcile
from recon.store import build
from tests.test_reconcile import BOOK, base


def db():
    s = base()
    return build(s, reconcile(s, BOOK), BOOK)


def test_sql_is_read_only():
    d = db()
    assert "error" in run_sql(d, "DELETE FROM token_events")
    assert "error" in run_sql(d, "SELECT 1; DROP TABLE token_events")
    out = run_sql(d, "SELECT SUM(supply) FROM deployments")
    assert out["rows"][0][0] == 1_600_000


def test_scoring_numbers_words_and_na():
    assert score({}, 1_600_000, {"answer": "1600000.00", "queries": [{"ok": True}]})["pass"]
    assert not score({}, 1_600_000, {"answer": "1600000", "queries": []})["pass"]  # must have queried
    assert score({}, "ethereum", {"answer": "Ethereum", "queries": [{"ok": True}]})["pass"]
    s = score({}, "n/a", {"answer": "250000", "queries": []})
    assert not s["pass"] and s["critical"]
    assert score({}, "n/a", {"answer": "n/a", "queries": []})["pass"]
