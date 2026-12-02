# -*- coding: utf-8 -*-
"""生成 reports/local_browser.html —— 本地归档浏览页（不参与发布，gitignore）。

用法：python tools/build_local_browser.py

扫描 reports/YYYY-MM/ 下全部正式报告，按月份 optgroup 分组写死进 HTML；
默认显示最新一期，下拉切换用 iframe 加载。纯静态，双击即可用，不依赖服务器/云端。
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS = os.path.join(BASE, "reports")
OUT = os.path.join(REPORTS, "local_browser.html")
PAT = re.compile(r"^index_val_report_(\d{8})\.html$")

TPL = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" type="image/svg+xml" href="../assets/favicon.svg">
<title>本地报告归档 · 全部日期</title>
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
       padding:7px 10px;min-width:150px;cursor:pointer;font-variant-numeric:tabular-nums;}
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
    <h1>宽基指数 · 本地归档</h1>
    <span class="sub">全部历史报告 · 按月分组</span>
    <span class="spacer"></span>
    <label class="pick">报告日期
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
    opt.textContent = it.d.slice(8);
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
    for dirpath, dirnames, filenames in os.walk(REPORTS):
        dirnames[:] = [d for d in dirnames if d != "misc"]  # 排除 misc/
        for fn in filenames:
            m = PAT.match(fn)
            if m:
                d = m.group(1)
                rel = os.path.relpath(os.path.join(dirpath, fn), REPORTS)
                items.append(("%s-%s-%s" % (d[:4], d[4:6], d[6:]), rel.replace("\\", "/")))
    items.sort(reverse=True)
    return items


def main():
    items = collect()
    if not items:
        raise SystemExit("!! reports/ 下没有正式报告")
    payload = ",\n  ".join(
        '{"d":"%s","f":"%s"}' % (iso, rel) for iso, rel in items)
    html = TPL.replace("__ITEMS__", "[\n  %s\n]" % payload)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("  [local-browser] %s 已生成（%d 期，按月 optgroup 分组）" % (os.path.basename(OUT), len(items)))


if __name__ == "__main__":
    main()
