# -*- coding: utf-8 -*-
"""Generate the latest cloud report and recover previously committed reports."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ivdata.pipeline import Pipeline  # noqa: E402

FIRST_REPORT = "20261201"


def report_path(date: str) -> Path:
    return Path("reports") / f"{date[:4]}-{date[4:6]}" / f"index_val_report_{date}.html"


def run_latest(pipeline: Pipeline, root: Path = ROOT) -> None:
    date = pipeline.resolve_asof()
    path = root / report_path(date)
    if path.is_file():
        print(f"正式报告已存在：{date}；继续检查历史报告和部署", flush=True)
        return
    subprocess.run([sys.executable, str(root / "run_daily.py"), "--asof", date],
                   cwd=root, check=True)


def recover_history(pipeline: Pipeline, root: Path = ROOT) -> None:
    end = pipeline.resolve_asof()
    if end < FIRST_REPORT:
        return
    calendar = pipeline.r.fetch("calendar", FIRST_REPORT, end, _skip=("local_calendar",))
    dates = sorted({str(c["cal_date"] if isinstance(c, dict) else c) for c in calendar})
    missing = []
    for date in dates:
        if not (FIRST_REPORT <= date <= end):
            continue
        path = report_path(date)
        destination = root / path
        if destination.is_file():
            continue
        revision = subprocess.run(
            ["git", "log", "-1", "--diff-filter=A", "--format=%H", "--", str(path)],
            cwd=root, check=True, capture_output=True, text=True,
        ).stdout.strip()
        if not revision:
            missing.append(date)
            continue
        content = subprocess.run(
            ["git", "show", f"{revision}:{path.as_posix()}"],
            cwd=root, check=True, capture_output=True,
        ).stdout
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        print(f"已从 Git 历史恢复报告：{date}", flush=True)
    if missing:
        message = "缺少无法从 Git 历史恢复的报告：" + ", ".join(missing)
        print(f"::warning::{message}", flush=True)
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"### 历史报告缺失\n\n{message}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("latest", "recover"))
    args = parser.parse_args()
    pipeline = Pipeline()
    if args.action == "latest":
        run_latest(pipeline)
    else:
        recover_history(pipeline)


if __name__ == "__main__":
    main()
