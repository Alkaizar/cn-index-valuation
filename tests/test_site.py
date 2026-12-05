# -*- coding: utf-8 -*-
"""Pages 门户与报告模板的静态护栏。

不联网、不构建站点，只确认模板里关键结构还在，避免以后改版时
把「日期下拉 / 移动端补丁 / 标题 / favicon」中的某一环悄悄弄丢。
"""
import os
from pathlib import Path

from ivdata import paths
from tools import smoke_pages_deployment


def _read(rel):
    with open(paths.ROOT + "/" + rel, encoding="utf-8") as f:
        return f.read()


def test_portal_uses_single_dropdown():
    tpl = _read("tools/build_pages_portal.py")
    assert 'id="daypick"' in tpl              # 顶部下拉（PC 与手机共用）
    assert 'id="list"' not in tpl             # 移动端 chips 已移除
    assert 'daypick.onchange' in tpl          # 切换联动
    assert 'pick(parseInt(daypick.value, 10), true)' in tpl   # 主动切换才写 hash
    assert 'pick(start, false)' in tpl        # 初始加载不写 hash
    assert '.top{flex-wrap:nowrap;gap:6px 8px;padding:8px 10px;}' in tpl  # 顶栏回一行
    assert '.top .spacer{display:block;flex:1 1 auto;min-width:4px;}' in tpl  # 移动端留白：右侧贴右
    assert 'opt.textContent = it.d;' in tpl  # 完整日期
    assert '__ITEMS__' in tpl                  # 静态清单占位符未丢


def test_template_has_mobile_patch_markers():
    tpl = _read("scripts/template2.html")
    for marker in ("MOBILE_CSS_BEGIN", "MOBILE_CSS_END",
                   "MOBILE_JS_BEGIN", "MOBILE_JS_END"):
        assert marker in tpl
    assert "position:sticky;left:0;z-index:2" in tpl   # 首列固定
    assert "@media(max-width:380px)" in tpl            # 超窄屏

    # v2.8.0：所有新移动规则都必须在标记块内（PC 零影响）
    css = tpl.split("MOBILE_CSS_BEGIN", 1)[1].split("MOBILE_CSS_END", 1)[0]
    for rule in ("grid-template-columns:1fr", "mob-cards", ".note.folded",
                 "header .idxlist{display:none;}", ".sec-title .en{display:none;}",
                 "#tb-fut td.fut-name", "#t-fut td:first-child:not(.fut-name)",
                 "#t-matrix.mob-cards tr{display:block;}",
                 "#t-matrix.mob-cards td:nth-child(5){border-bottom:0;}",
                 "details.mob-fold>summary::after"):
        assert rule in css, rule

    # 护栏：标记块内的每一条 CSS 规则都必须落在 @media 里，防止 PC 端被误伤。
    import re
    bare = css
    for m in list(re.finditer(r"@media\([^)]*\)\s*\{", css)):
        start = m.end()
        depth = 1
        i = start
        while i < len(css) and depth:
            if css[i] == "{":
                depth += 1
            elif css[i] == "}":
                depth -= 1
            i += 1
        bare = bare[:m.start()] + " " * (i - m.start()) + bare[i:]
    bare = re.sub(r"/\*.*?\*/", "", bare, flags=re.S)
    assert "{" not in bare, "MOBILE_CSS 块内有裸规则（会污染 PC 端）"
    js = tpl.split("MOBILE_JS_BEGIN", 1)[1].split("MOBILE_JS_END", 1)[0]
    assert "MOBILE_CHART" in js and "classList.add('mob-cards')" in js

    # v2.9.0：移动端折叠块 / 信号矩阵隐列 / 表头底色 / 字号，全部落在正确作用域
    for rule in ("#t-matrix th:nth-child(6),#t-matrix td:nth-child(6){display:none !important;}",
                 "#sum-card p:not(.note){font-size:12px;line-height:1.68;}",
                 "background:linear-gradient(180deg,#16345f,#12294b);}"):
        assert rule in css, rule
    assert "d.open = false;" in js               # 移动端默认收起 .mob-fold
    # v2.10.2：核心表两级表头，第二行首列 PE(TTM) 不能被 sticky 误命中；
    # 用结构选择器（不带 id）才能让历史站点副本也生效
    assert '<table id="t-val">' in tpl
    assert ".tblwrap table thead tr+tr th:first-child{position:static;left:auto;z-index:auto;box-shadow:none;}" in css
    # v2.10.2：卡片化必须等数据渲染完再跑，否则 data-lbl 全空、矩阵只剩裸 pill
    assert "function initMobileCards()" in js
    assert "document.addEventListener('DOMContentLoaded', initMobileCards);" in js
    assert js.index("function initMobileCards()") < js.index("classList.add('mob-cards')")
    # 折叠结构：foot 两端折叠（无 open）；四处 mob-fold 带 open（PC 展开）
    assert '<details class="foot-fold">' in tpl
    assert tpl.count('<details class="mob-fold" open>') == 4
    # 矩阵卡片短标签（去掉表头括号注释）
    assert "s.replace(/（[^）]*）/g, '')" in js
    # v2.9.3：图例色点删除，分档文字并入 note（纯文字、只出现一次）
    assert 'id="lg-val"' not in tpl
    assert "document.getElementById('lg-val')" not in tpl
    assert "估值状态</b>按 <b>PE(TTM) 近10年分位</b>判定：" in tpl
    _vnote = tpl.split('· <b>估值状态</b>', 1)[1].split('</div>', 1)[0]
    for level in ("低估(&lt;20%)", "偏低(20–40%)", "适中(40–60%)", "偏高(60–80%)", "高估(&gt;80%)"):
        assert _vnote.count(level) == 1, level
    assert "分档见下方图例" not in tpl
    # 估值走势小字：来源移到 footer 折叠区，图下不再重复
    assert "估值带收盘价</b>：2015~2019 为一次性回填的历史序列" in tpl
    assert "收盘价来源：2015~2019" not in tpl
    # 情绪面 hint 精简、机构展望 hint 移除（非一手来源已在 footer）
    assert "情绪越偏乐观</span>" in tpl and "看跌保护需求越弱" not in tpl
    assert "外资投行观点（按机构）</summary>" in tpl
    # 总结改用 sec-title 作 summary，sum-hint 已移除
    assert '<summary class="sec-title">总结' in tpl
    assert "sum-hint" not in tpl
    # 措辞：偏低估已改偏低（模板图例 + gen2 状态函数）
    assert "偏低估" not in tpl
    gen2 = _read("scripts/gen2.py")
    assert 'return ("偏低", "s2")' in gen2
    # 观点基准快照已入库（work/ 被忽略，云端读不到 → 曾导致每次全标「新增」）
    assert 'VIEWS_SNAP = BASE + "snapshots/latest/views_snapshot.json"' in gen2
    assert "work/views_snapshot.json" not in gen2
    assert os.path.exists(paths.p("snapshots", "latest", "views_snapshot.json"))
    import json as _json
    _snap = _json.load(open(paths.p("snapshots", "latest", "views_snapshot.json"), encoding="utf-8"))
    for k in ("basis", "current", "last_asof"):
        assert k in _snap, k
    # 章节标题：资金面去「变化」、情绪面去括号
    assert "二、资金面：ETF 基金份额 <span" in tpl
    assert "三、情绪面：持仓 PCR <span" in tpl


def test_pages_portal_is_static_no_cloud():
    """GitHub Pages 构建器：从正式报告生成静态产物，无绿点/云 SDK。"""
    src = _read("tools/build_pages_portal.py")
    assert "pages_build" in src and "DATE_FROM" in src
    assert "id=\"daypick\"" in src and "iframe" in src
    for absent in ("cloud-sdk", "WorkBuddyCloud", "#sync", "badge", "CLOUD", "#open"):
        assert absent not in src, absent
    assert "location.pathname" in src and "'#' + it.d" in src  # hash 深链，选回最新清 hash
    wf = _read(".github/workflows/daily.yml")
    assert "python tools/build_pages_portal.py" in wf
    assert "pages_build" in wf


def test_report_title_unified():
    """标题统一为「宽基指数 · 多维分析报告」，报告模板与 Pages 门户一致。"""
    expected = "宽基指数 · 多维分析报告"
    for f in ("scripts/template2.html", "tools/build_pages_portal.py"):
        assert expected in _read(f), f
        assert "多维度分析图" not in _read(f), f


def test_local_browser_page():
    """本地归档浏览页：扫月份目录、optgroup 分组、gitignore 不入库。"""
    src = _read("tools/build_local_browser.py")
    assert 'local_browser.html' in src
    assert 'optgroup' in src and "g.label = ym" in src
    assert "opt.textContent = it.d;" in src  # 完整日期（非只显示日）
    assert "min-width:120px" in src          # 下拉框收窄
    assert 'd != "misc"' in src  # 排除 misc/
    # 产物落在 reports/ 下，被本地 .git/info/exclude 的 reports/ 整体覆盖，不入库
    # 不断言产物文件存在：它是本地产物，云端 checkout 后没有（2026-12-02 CI 踩坑）


def test_favicon_svg_wired():
    """favicon 用仓库内 SVG，报告与 Pages 门户都引用，无 PNG 兜底。"""
    fav = paths.p("assets", "favicon.svg")
    assert os.path.exists(fav)
    svg = _read("assets/favicon.svg")
    assert svg.lstrip().startswith("<svg") and 'xmlns="http://www.w3.org/2000/svg"' in svg
    assert "#173f74" in svg and "#dcae44" in svg       # 报告头蓝 + 报告金
    assert 'rel="icon" type="image/svg+xml"' in _read("scripts/template2.html")
    assert 'href="../assets/favicon.svg"' in _read("scripts/template2.html")
    src = _read("tools/build_pages_portal.py")
    assert 'rel="icon" type="image/svg+xml"' in src
    assert 'href="assets/favicon.svg"' in src
    assert 'shutil.copyfile' in src  # 复制进 pages_build/assets/


def test_cloud_authoritative_workflow():
    """v2.12.0：云端是 main 唯一写入者，Pages 用 Actions 模式，无 actions 分支。"""
    src = _read("tools/build_pages_portal.py")
    assert "DATE_FROM = \"20261201\"" in src          # 只保留 12-01 起
    assert "os.walk(REPORTS)" in src                  # 递归扫正式报告
    assert "optgroup" in src and "g.label = ym" in src
    assert "opt.textContent = it.d;" in src           # 完整日期
    wf = _read(".github/workflows/daily.yml")
    assert "cron: '16 16 * * *'" in wf                # 每天 UTC 16:16
    assert "tools/cloud_reports.py latest" in wf and "--tag cloud" not in wf
    assert "git push origin main" in wf               # 云端写 main
    assert "git add -A" in wf and "git add -f" not in wf  # 普通 add 即可，报告过滤只在本地 exclude
    assert "actions/upload-pages-artifact@v5" in wf   # Pages 直接部署
    assert "actions/deploy-pages@v5" in wf
    assert "pages: write" in wf and "id-token: write" in wf
    for gone in ("origin/actions", "checkout -B actions", "push origin actions --force"):
        assert gone not in wf, gone                    # 不再推 actions 分支
    gi = _read(".gitignore")
    assert "pages_build/" in gi
    assert "reports/" not in gi                       # 报告过滤不能进 .gitignore（会连累云端）
    # 本地过滤规则在 .git/info/exclude（私有、不入库），CI clone 后没有该文件，
    # 故不能写进测试断言——否则 CI 必然失败（2026-12-03 踩坑）。
    assert "tools/smoke_pages_deployment.py" in wf
    assert "steps.deploy.outputs.page_url" in wf


def test_pages_smoke_retries_until_latest_report_is_deployed(tmp_path, monkeypatch):
    report_name = "index_val_report_20261203_cloud.html"
    report_path = f"reports/{report_name}"
    (tmp_path / "index.html").write_text(
        f'{{"d":"2026-12-03","f":"{report_path}"}}', encoding="utf-8"
    )
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()
    (reports_dir / report_name).write_text(
        '<title>宽基指数 · 多维分析报告</title>'
        '<script src="../assets/echarts.min.js"></script>',
        encoding="utf-8",
    )

    class FakeResponse:
        status = 200

        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return self.body

    good_portal = f'{{"d":"2026-12-03","f":"{report_path}"}}'.encode()
    good_report = (
        '<title>宽基指数 · 多维分析报告</title>'
        '<script src="../assets/echarts.min.js"></script>'
    ).encode()
    responses = iter([
        FakeResponse(b'{"d":"2026-12-02"}'),
        FakeResponse(good_report),
        FakeResponse(b"echarts"),
        FakeResponse(good_portal),
        FakeResponse(good_report),
        FakeResponse(b"echarts"),
    ])
    calls = []

    def fake_urlopen(request, timeout):
        calls.append(request.full_url)
        return next(responses)

    monkeypatch.setattr(smoke_pages_deployment, "urlopen", fake_urlopen)
    smoke_pages_deployment.verify_deployment(
        "https://example.github.io/project/", build_dir=Path(tmp_path),
        attempts=2, retry_delay=0,
    )
    assert len(calls) == 6


def test_readme_no_digest():
    """README 不放版本摘要（CHANGELOG 全是内部技术条目，对访客无意义）。"""
    readme = _read("README.md")
    assert "变更记录摘要" not in readme
    assert "CHANGELOG_DIGEST" not in readme
    assert "[docs/CHANGELOG.md](docs/CHANGELOG.md)" in readme  # 文档导航里保留指针
    assert not os.path.exists(paths.p("tools", "sync_readme.py"))
