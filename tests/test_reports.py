# -*- coding: utf-8 -*-
"""报告生成路径、保留策略与判重。

这三处是"看不见的规则"：生成即归档（正式进 YYYY-MM/、试运行进 misc/）、
站点保留策略、判重决定定时任务当天跑不跑。写错不会报错，只会悄悄多跑/漏跑。
"""
import os
import time

import pytest

import run_daily
from scripts import cfg
from tools.build_site import select_reports


def _items(dates, suffix=""):
    return [("%s-%s-%s" % (d[:4], d[4:6], d[6:]), "index_val_report_%s%s.html" % (d, suffix))
            for d in dates]


# ---------------------------------------------------------------- 生成路径

def test_report_path_formal_goes_to_month(tmp_path, monkeypatch):
    """正式报告直接生成到 reports/YYYY-MM/（v2.11.7 生成即归档）。"""
    monkeypatch.setattr(cfg, "REPORTS", str(tmp_path / "reports") + os.sep)
    p = cfg.report_path("20261201")
    assert p.endswith("reports%2026-12%index_val_report_20261201.html".replace("%", os.sep))
    assert os.path.isdir(os.path.dirname(p))   # 目录按需创建


def test_report_path_tagged_goes_to_misc(tmp_path, monkeypatch):
    """试运行报告进 reports/misc/。"""
    monkeypatch.setattr(cfg, "REPORTS", str(tmp_path / "reports") + os.sep)
    p = cfg.report_path("20261201", "test")
    assert os.sep + "misc" + os.sep in p
    assert p.endswith("index_val_report_20261201test.html")
    assert os.path.isdir(os.path.dirname(p))


def test_report_path_cloud_stays_in_root(tmp_path, monkeypatch):
    """云端观察线 _cloud 留根目录（workflow/Pages 路径假设依赖它）。"""
    monkeypatch.setattr(cfg, "REPORTS", str(tmp_path / "reports") + os.sep)
    # 实际调用传 REPORT_TAG = "_cloud"（_report_tag 已加下划线）
    p = cfg.report_path("20261201", "_cloud")
    assert os.sep + "misc" + os.sep not in p
    assert os.sep + "2026-12" + os.sep not in p
    assert p.endswith("reports%index_val_report_20261201_cloud.html".replace("%", os.sep))
    assert os.path.isdir(os.path.dirname(p))


# ---------------------------------------------------------------- 保留策略

def test_recent_only_no_anchor():
    """只取最近 N 期，不再保留每月锚点（连续区间）。"""
    dates = ["20261016", "20261019", "20261020", "20261021", "20261022",
             "20261023", "20261026", "20261027", "20261028", "20261029",
             "20261030", "20261102", "20261103"]
    kept = [fn for _, fn in select_reports(_items(dates), recent=3)]
    assert kept == ["index_val_report_20261103.html",
                    "index_val_report_20261102.html",
                    "index_val_report_20261030.html"]
    assert "index_val_report_20261016.html" not in kept


def test_monthly_flag_is_ignored():
    dates = ["20261016", "20261102", "20261103", "20261104"]
    kept = [fn for _, fn in select_reports(_items(dates), recent=2, monthly=True)]
    assert kept == ["index_val_report_20261104.html", "index_val_report_20261103.html"]


def test_selection_is_descending():
    dates = ["20261016", "20261102", "20261103"]
    kept = [iso for iso, _ in select_reports(_items(dates), recent=2)]
    assert kept == sorted(kept, reverse=True)


def test_empty_input():
    assert select_reports([]) == []


# ---------------------------------------------------------------- 判重

def _touch_formal(tmp_path, asof):
    """按新结构在月份目录建正式报告，返回路径。"""
    rep = tmp_path / "reports" / ("%s-%s" % (asof[:4], asof[4:6]))
    rep.mkdir(parents=True, exist_ok=True)
    p = rep / ("index_val_report_%s.html" % asof)
    p.write_text("x", encoding="utf-8")
    return p


def _set_mtime(path, ymd, hhmm):
    t = time.mktime(time.strptime("%s %s" % (ymd, hhmm), "%Y%m%d %H:%M"))
    os.utime(path, (t, t))


def test_missing_report_needs_run(tmp_path):
    (tmp_path / "reports").mkdir()
    need, why = run_daily._report_state("20261112", root=str(tmp_path))
    assert need is True
    assert "缺少" in why


def test_intraday_report_needs_rerun(tmp_path):
    p = _touch_formal(tmp_path, "20261112")
    _set_mtime(p, "20261112", "10:30")
    need, why = run_daily._report_state("20261112", root=str(tmp_path))
    assert need is True
    assert "收盘前" in why


def test_final_report_skips(tmp_path):
    p = _touch_formal(tmp_path, "20261112")
    _set_mtime(p, "20261112", "16:05")
    need, why = run_daily._report_state("20261112", root=str(tmp_path))
    assert need is False
    assert "已定稿" in why


def test_tagged_report_does_not_count(tmp_path):
    """试运行文件（misc/）存在也不算"已定稿"，否则次日会误跳过。"""
    misc = tmp_path / "reports" / "misc"
    misc.mkdir(parents=True)
    (misc / "index_val_report_20261112_test.html").write_text("x", encoding="utf-8")
    need, _ = run_daily._report_state("20261112", root=str(tmp_path))
    assert need is True


@pytest.mark.parametrize("asof", ["20261001"])
def test_reason_mentions_asof(tmp_path, asof):
    (tmp_path / "reports").mkdir()
    _, why = run_daily._report_state(asof, root=str(tmp_path))
    assert asof in why
