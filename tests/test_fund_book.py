from recon.fund_book import parse_page

PAGE = """<div>As of 9/23/2026</div><table><tr><td>Total Net Assets</td><td>$1,225,672,163</td></tr>
<tr><td>Shares Outstanding</td><td>1,225,672,163</td></tr></table><div>As of 9/25/2026</div>"""


def test_parses_latest_date_before_figures():
    row = parse_page(PAGE)
    assert row == {"date": "2026-09-23", "shares_outstanding": 1225672163, "total_net_assets": 1225672163}


def test_changed_layout_returns_none():
    assert parse_page("<p>nothing here</p>") is None
