from scripts.freshness import source_dates


def test_actual_dates_are_kept_separately_and_missing_data_is_explicit():
    actual = source_dates(
        ["A"], {"A": "index"}, {"A": "fund"},
        {"index": {
            "daily": [{"trade_date": "20261204"}, {"trade_date": "20261203"}],
            "basic": [{"trade_date": "20261203"}],
        }},
        {"A": {"oi_date": "20261202", "vol_date": "20261203"}},
        {"A": {"date": "20261201"}},
        {"fdaily": {"fund": []}},
        "2026-12-02",
    )
    assert actual == {
        "indexes": [{
            "name": "A", "quote": "20261204", "valuation": "20261203",
            "pcr_oi": "20261202", "pcr_volume": "20261203",
            "shares": "20261201", "etf_quote": "",
        }],
        "bond": "2026-12-02",
    }
