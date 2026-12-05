# -*- coding: utf-8 -*-
"""日期工具：月末夹取、闰年、跨年。

`_shift` 被增量取数、区间补缺、月锚归档等多处依赖，一旦错一天，
表现是"某天数据莫名缺失"或"重复取数"，很难从结果反推。
"""
import datetime
from zoneinfo import ZoneInfo

import pytest

from ivdata import pipeline
from ivdata.pipeline import _d, _shift


def test_parse():
    assert _d("20261112").isoformat() == "2026-11-12"


def test_shift_days_cross_month():
    assert _shift("20261031", days=1) == "20261101"
    assert _shift("20260101", days=-1) == "20251231"


def test_shift_month_clamps_day():
    """8/31 加一个月应落在 9/30，而不是抛异常或溢出到 10/1。"""
    assert _shift("20260831", months=1) == "20260930"


def test_shift_leap_year():
    assert _shift("20240229", years=1) == "20250228"
    assert _shift("20240229", years=4) == "20280229"


def test_shift_months_cross_year():
    assert _shift("20261215", months=1) == "20270115"
    assert _shift("20260110", months=-2) == "20251110"


def test_shift_zero_is_identity():
    assert _shift("20261112") == "20261112"


@pytest.mark.parametrize(("hour", "expected"), [(21, "20261203"), (22, "20261204")])
def test_report_cutoff_uses_beijing_time(monkeypatch, hour, expected):
    class Clock(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 4, hour, 0, tzinfo=ZoneInfo("Asia/Shanghai")).astimezone(tz)

    class Calendar:
        def fetch(self, domain, start, end, _skip=()):
            assert domain == "calendar"
            assert _skip == ("local_calendar",)
            return [d for d in ("20261203", "20261204") if d <= end]

    monkeypatch.setattr(pipeline.datetime, "datetime", Clock)
    monkeypatch.setattr(pipeline.SETTINGS, "asof", "")
    monkeypatch.setattr(pipeline.Registry, "get", lambda: Calendar())
    assert pipeline.Pipeline().resolve_asof() == expected


def test_explicit_date_cannot_bypass_cutoff(monkeypatch):
    class Clock(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 4, 21, 59, tzinfo=ZoneInfo("Asia/Shanghai")).astimezone(tz)

    monkeypatch.setattr(pipeline.datetime, "datetime", Clock)
    monkeypatch.setattr(pipeline.Registry, "get", lambda: None)
    with pytest.raises(ValueError, match="22:00"):
        pipeline.Pipeline("20261204").resolve_asof()
    assert pipeline.Pipeline("20261203").resolve_asof() == "20261203"


def test_calendar_failure_is_not_treated_as_weekday(monkeypatch):
    class Calendar:
        def fetch(self, *args, **kwargs):
            raise pipeline.ProviderError("calendar unavailable")

    monkeypatch.setattr(pipeline.SETTINGS, "asof", "")
    monkeypatch.setattr(pipeline.Registry, "get", lambda: Calendar())
    with pytest.raises(pipeline.ProviderError, match="calendar unavailable"):
        pipeline.Pipeline().resolve_asof()
