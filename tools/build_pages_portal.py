# -*- coding: utf-8 -*-
"""生成 GitHub Pages 静态门户 index.html（云端观察线专用，v2.11.0）。

用法（在 daily.yml 的 push 步骤里、force-push 之前调用）：
    python tools/build_pages_portal.py

行为
----
* 扫描 reports/index_val_report_YYYYMMDD_cloud.html，按日期倒序；
* 生成根 index.html：顶栏标题 + 日期下拉（<optgroup> 按月分组）+ iframe，
  风格与 WorkBuddy 应用门户一致，但没有绿点/云同步状态/新窗口打开；
* 全量保留历史 _cloud 报告（不裁剪）——Git force-push 传差量，体积增长代价小；
* 数据源是构建时写死的静态清单，不调任何 API；
* 选日期写 hash（#YYYY-MM-DD），收藏后可深链定位；
* 不含 echarts 引用：报告由 iframe 加载，echarts 本地化由 workflow 的 sed 处理。

历史报告保留在 reports/*_cloud.html，由 workflow 的 `git add -A reports` 一并推送。
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS = os.path.join(BASE, "reports")
INDEX = os.path.join(BASE, "index.html")
PAT = re.compile(r"^index_val_report_(\d{8})_cloud\.html$")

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
    items = []
    for fn in os.listdir(REPORTS):
        m = PAT.match(fn)
        if m:
            d = m.group(1)
            items.append(("%s-%s-%s" % (d[:4], d[4:6], d[6:]), fn))
    items.sort(reverse=True)
    return items


def main():
    items = collect()
    if not items:
        raise SystemExit("!! reports/ 下没有 *_cloud.html 观察线报告")
    payload = ",\n  ".join(
        '{"d":"%s","f":"reports/%s"}' % (iso, fn) for iso, fn in items)
    html = TPL.replace("__ITEMS__", "[\n  %s\n]" % payload)
    with open(INDEX, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("  [pages-portal] index.html 已生成（%d 期快照，无云 SDK/绿点）" % len(items))


if __name__ == "__main__":
    main()
