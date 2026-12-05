import subprocess

import pytest

from tools import cloud_reports


class Calendar:
    def __init__(self, dates):
        self.dates = dates

    def fetch(self, domain, start, end, _skip=()):
        assert domain == "calendar"
        assert _skip == ("local_calendar",)
        return self.dates


class Pipeline:
    def __init__(self, date, dates):
        self.date = date
        self.r = Calendar(dates)

    def resolve_asof(self):
        return self.date


def test_latest_skips_existing_report(tmp_path, monkeypatch):
    path = tmp_path / cloud_reports.report_path("20261204")
    path.parent.mkdir(parents=True)
    path.write_text("existing", encoding="utf-8")
    monkeypatch.setattr(cloud_reports.subprocess, "run",
                        lambda *args, **kwargs: pytest.fail("unexpected execution"))
    cloud_reports.run_latest(Pipeline("20261204", []), tmp_path)


def test_latest_generates_missing_report(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(cloud_reports.subprocess, "run",
                        lambda args, **kwargs: calls.append((args, kwargs)))
    cloud_reports.run_latest(Pipeline("20261204", []), tmp_path)
    assert calls[0][0][1:] == [str(tmp_path / "run_daily.py"), "--asof", "20261204"]
    assert calls[0][1]["check"] is True


def test_recover_committed_report_and_warn_about_unrecoverable(tmp_path, monkeypatch, capsys):
    def git(*args):
        return subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    path = cloud_reports.report_path("20261201")
    target = tmp_path / path
    target.parent.mkdir(parents=True)
    target.write_text("original report", encoding="utf-8")
    git("add", str(path))
    git("-c", "user.name=Test", "-c", "user.email=test@example.com",
        "-c", "commit.gpgsign=false", "commit", "-qm", "report", "-m",
        "Co-authored-by: copilot-swe-agent[bot] <198982749+Copilot@users.noreply.github.com>")
    target.unlink()

    summary = tmp_path / "summary"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    cloud_reports.recover_history(Pipeline("20261202", ["20261201", "20261202"]), tmp_path)
    assert target.read_text(encoding="utf-8") == "original report"
    assert "::warning::" in capsys.readouterr().out
    assert "20261202" in summary.read_text(encoding="utf-8")


def test_git_errors_are_not_downgraded(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(128, args[0])

    monkeypatch.setattr(cloud_reports.subprocess, "run", fail)
    with pytest.raises(subprocess.CalledProcessError):
        cloud_reports.recover_history(Pipeline("20261201", ["20261201"]), tmp_path)


def test_calendar_errors_are_not_downgraded(tmp_path):
    def fail(*args, **kwargs):
        raise RuntimeError("calendar failed")

    pipeline = Pipeline("20261201", [])
    pipeline.r.fetch = fail
    with pytest.raises(RuntimeError, match="calendar failed"):
        cloud_reports.recover_history(pipeline, tmp_path)
