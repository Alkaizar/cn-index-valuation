# -*- coding: utf-8 -*-
"""构建 GitHub Pages 静态站点产物到 pages_build/（云端权威模式，v2.12.0）。

用法（daily.yml 在推送 main 之后调用）：
    python tools/build_pages_portal.py

行为
----
* 递归扫 reports/YYYY-MM/index_val_report_YYYYMMDD.html（正式报告），
  只取 DATE_FROM（2026-12-01）起——更早的报告不进 Pages；
* 复制为 reports/index_val_report_<date>_cloud.html 并本地化 echarts CDN；
* 生成根 index.html：日期下拉（<optgroup> 按月分组、完整日期）+ iframe；
* 复制 assets/（echarts + favicon）、latest.html、.nojekyll；
* 全部写进 pages_build/，供 workflow 用 upload-pages-artifact 部署。

不再依赖 actions 分支：Pages 已切 GitHub Actions 模式，产物由 workflow 直接上传。
"""
import os
import re
import shutil

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS = os.path.join(BASE, "reports")
OUT = os.path.join(BASE, "pages_build")
DATE_FROM = "20261201"          # 云端只保留 2026-12-01 起的报告
PAT = re.compile(r"^index_val_report_(\d{8})\.html$")
CDN = "https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"
CND_LOCAL = "../assets/echarts.min.js"

TPL = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" type="image/svg+xml" href="assets/favicon.svg">
<title>宽基指数 · 多维分析报告（云端观察线）</title>
<style>
  :root{--ink:#20334c;--muted:#7b8a9e;--line:#e3e9f2;--bg:#eef2f7;--card:#fff;}
  *{box-sizing:border-box;}
  html,body{height:100%;margin:0;}
  body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",
       "Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink);}
  .app{display:flex;flex-direction:column;height:100vh;height:100dvh;min-height:0;}
  .top{display:flex;align-items:center;gap:14px;flex:0 0 auto;
       padding:10px 16px;background:var(--card);border-bottom:1px solid var(--line);}
  .top h1{margin:0;font-size:15px;letter-spacing:.3px;white-space:nowrap;}
  .top .sub{font-size:11.5px;color:var(--muted);white-space:nowrap;}
  .top .spacer{flex:1;min-width:8px;}
  .pick{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--muted);white-space:nowrap;}
  select#daypick{font:600 13px/1.2 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
       color:var(--ink);background:#fff;border:1px solid var(--line);border-radius:6px;
       padding:7px 10px;min-width:160px;cursor:pointer;font-variant-numeric:tabular-nums;}
  select#daypick:focus{outline:2px solid rgba(201,162,39,.45);outline-offset:1px;}
  iframe{flex:1;min-height:0;width:100%;border:0;background:var(--card);}
  @media(max-width:820px){
    .top{flex-wrap:nowrap;gap:6px 8px;padding:8px 10px;}
    .top h1{flex:0 1 auto;min-width:0;font-size:13px;overflow:hidden;
      text-overflow:ellipsis;white-space:nowrap;}
    .top .sub{display:none;}
    .top .spacer{display:block;flex:1 1 auto;min-width:4px;}
    .pick{flex:0 0 auto;gap:4px;font-size:11px;}
    select#daypick{width:auto;min-width:0;font:600 11px/1.2 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
      padding:5px 6px;}
  }
</style>
</head>
<body>
<div class="app">
  <div class="top">
    <h1>宽基指数 · 多维分析报告</h1>
    <span class="sub">GitHub 云端观察线 · 每日独立取数</span>
    <span class="spacer"></span>
    <label class="pick">数据日期
      <select id="daypick" aria-label="选择报告日期"></select>
    </label>
  </div>
  <iframe id="frame" src="" title="报告"></iframe>
</div>
<script>
var SNAPSHOT = __ITEMS__;
var daypick = document.getElementById('daypick');
var frame = document.getElementById('frame');

function pick(i, byUser) {
  if (!SNAPSHOT.length) return;
  var it = SNAPSHOT[i];
  frame.src = it.f;
  daypick.value = String(i);
  if (byUser && history.replaceState) {
    history.replaceState(null, '', i === 0 ? location.pathname : '#' + it.d);
  }
}

(function () {
  var groups = {};
  SNAPSHOT.forEach(function (it, i) {
    var ym = it.d.slice(0, 7);
    if (!groups[ym]) {
      var g = document.createElement('optgroup');
      g.label = ym;
      daypick.appendChild(g);
      groups[ym] = g;
    }
    var opt = document.createElement('option');
    opt.value = String(i);
    opt.textContent = it.d;
    groups[ym].appendChild(opt);
  });
  daypick.onchange = function () { pick(parseInt(daypick.value, 10), true); };
  var start = 0;
  if (location.hash) {
    var h = location.hash.slice(1);
    for (var j = 0; j < SNAPSHOT.length; j++) if (SNAPSHOT[j].d === h) { start = j; break; }
  }
  pick(start, false);
})();
</script>
</body>
</html>
"""


def collect():
    """正式报告（递归月份目录），只取 DATE_FROM 起，按日期倒序。"""
    items = []
    for dirpath, dirnames, filenames in os.walk(REPORTS):
        dirnames[:] = [d for d in dirnames if d != "misc"]
        for fn in filenames:
            m = PAT.match(fn)
            if m and m.group(1) >= DATE_FROM:
                d = m.group(1)
                items.append(("%s-%s-%s" % (d[:4], d[4:6], d[6:]), d,
                              os.path.join(dirpath, fn)))
    items.sort(key=lambda x: x[1], reverse=True)
    return items


def localize(html, asset_prefix):
    """把 echarts CDN 与 favicon 引用改成本地资源。"""
    html = html.replace(CDN, asset_prefix + "echarts.min.js")
    html = html.replace("../assets/favicon.svg", asset_prefix + "favicon.svg")
    return html


def main():
    items = collect()
    if not items:
        raise SystemExit("!! reports/ 下没有 %s 起的正式报告" % DATE_FROM)

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "reports"))
    os.makedirs(os.path.join(OUT, "assets"))

    # 报告：复制为 _cloud 并本地化 echarts/favicon
    for iso, d, src in items:
        fn = "index_val_report_%s_cloud.html" % d
        txt = open(src, encoding="utf-8").read()
        txt = localize(txt, "../assets/")
        with open(os.path.join(OUT, "reports", fn), "w", encoding="utf-8", newline="\n") as f:
            f.write(txt)

    # 门户
    payload = ",\n  ".join(
        '{"d":"%s","f":"reports/index_val_report_%s_cloud.html"}' % (iso, d)
        for iso, d, _ in items)
    html = TPL.replace("__ITEMS__", "[\n  %s\n]" % payload)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    # assets
    shutil.copyfile(os.path.join(BASE, "assets", "echarts.min.js"),
                    os.path.join(OUT, "assets", "echarts.min.js"))
    shutil.copyfile(os.path.join(BASE, "assets", "favicon.svg"),
                    os.path.join(OUT, "assets", "favicon.svg"))

    # latest.html：最新一期的副本，路径用 ./
    latest_src = items[0][2]
    txt = open(latest_src, encoding="utf-8").read()
    txt = localize(txt, "./assets/")
    with open(os.path.join(OUT, "latest.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)

    open(os.path.join(OUT, ".nojekyll"), "w").close()
    print("  [pages-site] %s 已生成（%d 期，%s 起）" % (os.path.basename(OUT), len(items), DATE_FROM))


if __name__ == "__main__":
    main()
