"""Verify that the latest Pages portal, report, and chart asset are reachable."""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "pages_build"
REPORT_RE = re.compile(r"^index_val_report_(\d{8})_cloud\.html$")
REPORT_TITLE = "<title>宽基指数 · 多维分析报告</title>"
REPORT_CHART_ASSET = "../assets/echarts.min.js"


class SmokeCheckError(RuntimeError):
    pass


def deployment_target(build_dir: Path) -> tuple[str, str]:
    portal_path = build_dir / "index.html"
    reports_dir = build_dir / "reports"
    if not portal_path.is_file():
        raise SmokeCheckError(f"Pages portal is missing: {portal_path}")

    reports = []
    if reports_dir.is_dir():
        for path in reports_dir.iterdir():
            match = REPORT_RE.match(path.name)
            if match and path.is_file():
                reports.append((match.group(1), path.name))
    if not reports:
        raise SmokeCheckError(f"No cloud reports found in {reports_dir}")

    date, filename = max(reports)
    report_path = f"reports/{filename}"
    portal_html = portal_path.read_text(encoding="utf-8")
    expected_date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
    if expected_date not in portal_html or report_path not in portal_html:
        raise SmokeCheckError(
            f"Pages portal does not reference its latest report: {expected_date} {report_path}"
        )
    return expected_date, report_path


def _fetch(url: str, timeout: float) -> bytes:
    request = Request(url, headers={"User-Agent": "cn-index-valuation-pages-smoke"})
    with urlopen(request, timeout=timeout) as response:
        status = getattr(response, "status", 200)
        if status != 200:
            raise SmokeCheckError(f"HTTP {status}: {url}")
        return response.read()


def _verify_once(site_url: str, targets: tuple[str, str], timeout: float) -> None:
    base_url = site_url.rstrip("/") + "/"
    date, report_path = targets
    portal_url = urljoin(base_url, "")
    report_url = urljoin(base_url, report_path)
    asset_url = urljoin(base_url, "assets/echarts.min.js")

    portal = _fetch(portal_url, timeout).decode("utf-8")
    report = _fetch(report_url, timeout).decode("utf-8")
    asset = _fetch(asset_url, timeout)

    if date not in portal or report_path not in portal:
        raise SmokeCheckError(f"Deployed portal does not reference {date} report: {portal_url}")
    if REPORT_TITLE not in report or REPORT_CHART_ASSET not in report:
        raise SmokeCheckError(f"Deployed report title or chart asset reference is missing: {report_url}")
    if not asset:
        raise SmokeCheckError(f"Deployed chart asset is empty: {asset_url}")


def verify_deployment(site_url: str, build_dir: Path = BUILD, attempts: int = 12,
                      retry_delay: float = 5, timeout: float = 10) -> None:
    parsed = urlparse(site_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise SmokeCheckError(f"Invalid Pages URL: {site_url}")
    if attempts < 1:
        raise SmokeCheckError("attempts must be at least 1")

    targets = deployment_target(build_dir)
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            _verify_once(site_url, targets, timeout)
            print(f"[pages-smoke] OK: {site_url} ({targets[0]})", flush=True)
            return
        except (HTTPError, URLError, TimeoutError, OSError, SmokeCheckError) as exc:
            last_error = exc
            print(f"[pages-smoke] attempt {attempt}/{attempts} failed: {exc}", flush=True)
            if attempt < attempts:
                time.sleep(retry_delay)
    raise SmokeCheckError(f"Pages smoke check failed after {attempts} attempts: {last_error}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site_url", help="Pages URL from the deploy-pages action")
    args = parser.parse_args()
    try:
        verify_deployment(args.site_url)
    except SmokeCheckError as exc:
        print(f"!! {exc}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
