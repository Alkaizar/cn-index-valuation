# -*- coding: utf-8 -*-
"""发布门户与移动端补丁的静态护栏。

不联网、不构建站点，只确认模板里关键结构还在，避免以后改版时
把「PC 下拉 / 移动 chips / 历史报告补丁注入」中的某一环悄悄弄丢。
"""
import os

from ivdata import paths


def _read(rel):
    with open(paths.ROOT + "/" + rel, encoding="utf-8") as f:
        return f.read()


def test_portal_uses_single_dropdown():
    tpl = _read("tools/build_site.py")
    assert 'id="daypick"' in tpl              # 顶部下拉（PC 与手机共用）
    assert 'id="list"' not in tpl             # 移动端 chips 已移除
    assert 'daypick.onchange' in tpl          # 切换联动
    assert 'pick(parseInt(daypick.value, 10), true)' in tpl   # 主动切换才写 hash
    assert 'pick(start, false)' in tpl        # 初始加载不写 hash
    assert '#open{display:none;}' in tpl      # v2.9.0 手机端隐藏「新窗口打开」
    assert '.top{flex-wrap:nowrap;gap:6px 8px;padding:8px 10px;}' in tpl  # 顶栏回一行
    assert '.top .spacer{display:block;flex:1 1 auto;min-width:4px;}' in tpl  # 移动端留白：右侧贴右
    assert '#sync{flex:0 0 auto;margin-left:2px;}' in tpl                 # 绿点最右、不与日期重叠
    assert 'opt.textContent = it.d;' in tpl  # v2.10.1 去掉「（最新）」后缀
    assert '（最新）' not in tpl
    assert '__ITEMS__' in tpl and '__CLOUD__' in tpl   # 数据源占位符未丢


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


def test_build_site_injects_mobile_patch_into_copies():
    src = _read("tools/build_site.py")
    assert "def _mobile_blocks" in src
    assert "def _replace_block" in src
    assert "MOBILE_CSS_BEGIN" in src and "MOBILE_JS_BEGIN" in src
    # v2.10.2：已有旧块也要整块替换，否则历史期在手机上仍是坏的（只注入缺失块不够）
    assert '_replace_block(txt, "/* MOBILE_JS_BEGIN */", "/* MOBILE_JS_END */", js_patch)' in src


def test_pages_portal_is_static_no_cloud():
    """GitHub Pages 门户：静态日期清单 + iframe，无绿点/云 SDK。"""
    src = _read("tools/build_pages_portal.py")
    assert "index_val_report_(\\d{8})_cloud\\.html" in src
    assert "id=\"daypick\"" in src and "iframe" in src
    for absent in ("cloud-sdk", "WorkBuddyCloud", "#sync", "badge", "CLOUD", "#open"):
        assert absent not in src, absent
    assert "location.pathname" in src and "'#' + it.d" in src  # hash 深链，选回最新清 hash
    wf = _read(".github/workflows/daily.yml")
    assert "python tools/build_pages_portal.py" in wf
    assert "latest.html" in wf


def test_report_title_unified():
    """标题统一为「宽基指数 · 多维分析报告」（v2.11.8），四处一致。"""
    expected = "宽基指数 · 多维分析报告"
    for f in ("scripts/template2.html", "tools/build_site.py",
              "tools/build_pages_portal.py"):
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
    assert "reports/local_browser.html" in _read(".gitignore")
    # 不断言产物文件存在：它是 gitignore 的本地产物，云端 checkout 后没有（2026-12-02 CI 踩坑）


def test_favicon_svg_wired():
    """favicon 用仓库内 SVG，三处页面都引用，无 PNG 兜底。"""
    fav = paths.p("assets", "favicon.svg")
    assert os.path.exists(fav)
    svg = _read("assets/favicon.svg")
    assert svg.lstrip().startswith("<svg") and 'xmlns="http://www.w3.org/2000/svg"' in svg
    assert "#173f74" in svg and "#dcae44" in svg       # 报告头蓝 + 报告金（v2.11.9 B 方案）
    assert 'rel="icon" type="image/svg+xml"' in _read("scripts/template2.html")
    assert 'href="../assets/favicon.svg"' in _read("scripts/template2.html")
    for f in ("tools/build_site.py", "tools/build_pages_portal.py"):
        src = _read(f)
        assert 'rel="icon" type="image/svg+xml"' in src, f
        assert 'href="assets/favicon.svg"' in src, f
    assert 'shutil.copyfile' in _read("tools/build_site.py")  # 复制进 site/assets/


def test_pages_portal_keeps_history():
    """Pages 门户全量保留历史 _cloud，下拉按月分组显示完整日期；workflow 清理后 force-push。"""
    src = _read("tools/build_pages_portal.py")
    assert "def prune(" not in src and "--prune" not in src  # 不再裁剪
    assert "optgroup" in src and "g.label = ym" in src       # 按月分组
    assert "opt.textContent = it.d;" in src                  # 完整日期（非只显示日）
    wf = _read(".github/workflows/daily.yml")
    assert "git fetch origin actions" in wf           # 捞回历史 _cloud
    assert "git ls-tree -r --name-only origin/actions" in wf
    assert "python tools/build_pages_portal.py" in wf
    assert "--prune" not in wf
    assert "cron: '16 16 * * 1-5'" in wf              # 用户指定 UTC 16:16
    assert "--tag cloud" in wf                        # 后缀改名 gh→cloud
    assert "rm -rf ivdata scripts tests tools docs data snapshots .github" in wf  # 干净分工
    assert "find reports -type f ! -name '*_cloud.html' -delete" in wf
    assert "git add -A\n" in wf  # 全量 add（记录删除的目录）


def test_actions_products_not_ignored():
    """云端 workflow 显式 git add 的产物不能被 .gitignore 拦截（2026-12-01 实测坑）。"""
    gi = _read(".gitignore")
    # 这些路径出现在 daily.yml 的 `git add -A data reports index.html latest.html ...` 中
    for pattern in ("index.html", "latest.html", "reports/*_cloud.html"):
        # 允许出现在注释里作为说明，但不能作为生效规则（行首非 #）
        active = [ln for ln in gi.splitlines()
                  if ln.strip() == pattern and not ln.lstrip().startswith("#")]
        assert not active, "gitignore 不应拦截云端产物: " + pattern


def test_readme_digest_sync_script():
    """README 摘要由 CHANGELOG 自动同步：标记区存在、脚本可导入且渲染出最新三条。"""
    readme = _read("README.md")
    assert "<!-- CHANGELOG_DIGEST_BEGIN -->" in readme
    assert "<!-- CHANGELOG_DIGEST_END -->" in readme
    src = _read("tools/sync_readme.py")
    assert "def latest_entries" in src and "def compute" in src
    # 实际导入并渲染（不写文件），确认能解析出三条且最新在前
    import importlib.util
    spec = importlib.util.spec_from_file_location("sync_readme", paths.p("tools", "sync_readme.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    entries = mod.latest_entries()
    assert len(entries) == 3
    assert entries[0][1] == "v2.11.10" and entries[0][0] == "2026-12-02"
    old, new = mod.compute()
    assert old == new, "README 摘要未同步，请运行 tools/sync_readme.py"
