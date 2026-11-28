# -*- coding: utf-8 -*-
"""把 docs/CHANGELOG.md 的最新三条版本同步到 README 的「变更记录摘要」。

用法
----
    $PY tools/sync_readme.py          # 写入 README.md（幂等）
    $PY tools/sync_readme.py --check  # 只检查是否已同步，不改文件（退出码 0/1）

规则
----
* 版本条目取自 CHANGELOG 的 `## [vX.Y.Z] — YYYY-MM-DD` 与紧随其后的
  `主题：**...**` 行，文档顺序即最新在前。
* README 里由一对 HTML 注释标记界定摘要区：
  `<!-- CHANGELOG_DIGEST_BEGIN -->` / `<!-- CHANGELOG_DIGEST_END -->`。
  脚本只替换标记之间的内容，标记外的文字（含「完整记录见」指针）不动。
* LF 写入、幂等：重复运行文件内容不变。
"""
from __future__ import annotations

import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANGELOG = os.path.join(BASE, "docs", "CHANGELOG.md")
README = os.path.join(BASE, "README.md")

N = 3
BEGIN = "<!-- CHANGELOG_DIGEST_BEGIN -->"
END = "<!-- CHANGELOG_DIGEST_END -->"

HEAD_RE = re.compile(r"^## \[(v[^\]]+)\]\s+—\s+(\d{4}-\d{2}-\d{2})\s*$", re.M)
TOPIC_RE = re.compile(r"主题：\*\*(.+?)\*\*")


def latest_entries(n: int = N) -> list[tuple[str, str, str]]:
    """返回 [(日期, 版本, 主题), ...]，最新在前，最多 n 条。"""
    text = open(CHANGELOG, encoding="utf-8").read()
    heads = list(HEAD_RE.finditer(text))
    out: list[tuple[str, str, str]] = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        seg = text[m.end():end]
        tm = TOPIC_RE.search(seg)
        topic = tm.group(1).strip().rstrip("。") if tm else "（详见 CHANGELOG）"
        out.append((m.group(2), m.group(1), topic))
        if len(out) >= n:
            break
    return out


def render() -> str:
    return "\n".join(
        "- **%s %s**：%s" % (date, ver, topic)
        for date, ver, topic in latest_entries()
    )


def compute() -> tuple[str, str]:
    old = open(README, encoding="utf-8").read()
    if BEGIN not in old or END not in old:
        raise SystemExit("README 缺少摘要标记 %s / %s" % (BEGIN, END))
    i = old.index(BEGIN) + len(BEGIN)
    j = old.index(END)
    new = old[:i] + "\n" + render() + "\n" + old[j:]
    return old, new


def main() -> None:
    old, new = compute()
    if "--check" in sys.argv:
        print("SYNCED" if old == new else "OUTDATED")
        raise SystemExit(0 if old == new else 1)
    if old == new:
        print("README 摘要已是最新（%d 条），无需改动" % N)
    else:
        with open(README, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        print("README 摘要已同步到最新 %d 条：" % N)
        for line in render().splitlines():
            print("  " + line)


if __name__ == "__main__":
    main()
