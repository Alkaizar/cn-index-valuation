# -*- coding: utf-8 -*-
"""报告生成路径与判重。

这两处是"看不见的规则"：生成即归档（正式进 YYYY-MM/、试运行进 misc/）、
判重决定定时任务当天跑不跑。写错不会报错，只会悄悄多跑/漏跑。
"""
import os
import time

import pytest

import run_daily
from scripts import cfg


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
