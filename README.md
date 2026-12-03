# Index Valuation Daily — A股宽基指数估值与多维跟踪

一个**每个交易日早上自动更新的 A 股宽基指数估值日报**。它不是行情播报，而是回答四个固定问题：
现在贵不贵（估值）、钱在往哪走（资金）、情绪走到哪一步（期权 PCR 与期货基差）、技术位置如何。
服务于长期配置与定投的日常参考——不求消息面时效，只求口径统一、来源可复核。

覆盖五只宽基：**上证50 / 沪深300 / 中证500 / 创业板指 / 科创50**（股指期货另含中证1000）。
产出是一份自包含的 HTML 单文件，可存档、可转发、可离线打开。

**在线查看**

| 用途 | 地址与说明 |
|---|---|
| **正式日报（GitHub 云端权威线）** | <https://zetaursae.github.io/cn-index-valuation/> —— v2.12.0 起云端 workflow 是 main 唯一写入者，Pages 由 Actions 直接部署；历史各期可选（12-01 起），日期下拉按月分组 |
| WorkBuddy 应用（逐步停用） | <https://index-valuation-daily-10055.app.workbuddy.host/?sharecode=WSS7KSLIGL> —— 旧发布通道，本地 `site/` 生成；切换期保留，之后停掉 |

产出：`reports/YYYY-MM/index_val_report_<日期>.html`（生成即归档）；本地全部报告用
`python tools/build_local_browser.py` 生成 `reports/local_browser.html` 浏览（按月分组、双击可用）

> **免责声明**：本项目为个人研究工具。数据全部来自公开接口（新浪财经、东方财富、
> 沪深交易所、中证指数公司），口径与来源在 [docs/DATA.md](docs/DATA.md) 逐项说明；
> 内容不构成投资建议，引用前请自行核对。

---

## 报告内容

单页长报告，自上而下固定顺序（不随数据变化），依次覆盖估值、股债性价比、资金、情绪、技术五个维度：

- **核心指标速览** —— 五指数点位、PE 分位与点位分位（顶部卡片取近 5 年、表内取近 10 年，刻意对照）；
- **一、基本面（估值）** —— 估值总表：PE(TTM)、PB 及**近 10 年分位**、点位分位、隐含 ROE（≈PB/PE），
  "估值状态"按 PE(TTM) 近 10 年分位判定；PE/PB Band（3 / 5 / 10 年窗口）；沪深300 ERP（＝1/PE − 10 年期国债收益率）2015 年以来走势，
  含均值、±1σ、历史分位与关键极值标注；
- **二、资金面** —— 对应宽基 ETF 的份额及 5 / 20 / 60 日变化与走势（全部 / 近三年 / 近一年可切）；
- **三、情绪面** —— 期权持仓 PCR（认沽/认购）走势与历史分位；其后是 IH / IF / IC / IM
  四大股指期货的期限结构与当月基差年化升贴水；
- **四、技术面** —— 各指数日 K 线与均线位置；
- **五、四维信号矩阵与机构展望** —— 逐指数逐维度打标汇总，以及近期外资投行公开观点；
- **总结** —— 各指数处于什么位置、哪边更值得关注。

版式与口径约定（章节顺序、红涨绿跌、日期标注规则）见 [docs/DATA.md](docs/DATA.md) 第二部分末尾；
改版式请改 `scripts/template2.html`，不要手改报告。

---

## 快速开始

```bash
# 依赖：Python 3.13 + requests / pandas / numpy
pip install -r requirements.txt

# PY 换成你本机的 Python 解释器路径；在项目根目录（本仓库克隆处）执行
PY=python

$PY run_daily.py                        # 日常跑一次（约 10~30 秒，21 发 HTTP）
$PY run_daily.py --check                # 只判重：RUN / SKIP
$PY run_daily.py --tag test             # 试运行：产物带 _test 后缀，不参与判重
```

正式报告直接生成到 `reports/YYYY-MM/`、试运行进 `reports/misc/`（v2.11.7 起生成即归档，
不再有根目录副本或归档搬运）。本地看全部历史：`python tools/build_local_browser.py`
生成 `reports/local_browser.html`（gitignore，双击打开，默认最新一期 + 按月分组下拉）。

**日常运行由 GitHub Actions 云端权威线负责**（UTC 16:16 / 北京次日 00:16，实际常延迟 4~8h）；
本地定时任务转为 backup / 并行观察，不再推送 main。完整命令、环境变量、故障排查见
[docs/RUNBOOK.md](docs/RUNBOOK.md)；本地日常清单见 [docs/DAILY.md](docs/DAILY.md)。

### 测试与检查

```bash
pip install -r requirements-dev.txt     # pytest / ruff，仅开发用
python -m ruff check .                  # 静态检查（语法 + 未定义名/未用变量）
python -m pytest -q                     # 单元测试，约 1 秒
```

`tests/` 覆盖多类"静默失效"：配置契约（DOMAINS 里的每个源都注册过）、归一化单位换算（股/手、元/万元）、
日期工具（月末夹取、闰年跨年）、报告保留与判重、路径唯一性、动态总结文案与站点构建护栏
（新移动端 CSS 不得污染 PC），现 47 例、零联网零数据依赖。
`.github/workflows/ci.yml` 在每次 push 和 PR 上跑这两步，约 20 秒。

---

## 数据与可靠性

- **只用公开接口**：新浪财经、东方财富、沪深交易所、中证指数公司——无 token、无付费账号，任何人可复现。
- **多源降级**：每个数据域配一条优先级链，主源失败自动切备源，单点故障不会让当天报告开天窗。
- **历史只增不改**：已入库的历史永不重拉重算（2015–2017 段建库时写定后冻结），每日运行只追加增量。
- **留痕可复核**：每次运行记录各数据域的实际来源与耗时（`work/provenance.json`），报告页脚标注数据日期。
- **历史报告只读不改**：已产出的报告是快照，口径、文案、脚注的调整只作用于当期及以后；
  生成即归档——正式报告直接落 `reports/YYYY-MM/`、试运行进 `reports/misc/`，无搬运步骤；
  `build_site.py` 递归收集全部历史并挑最近 10 期做应用。

实现细节（分层、契约、调度语义）见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

---

## 文档地图

主文档 5 份 + 变更记录，**每个主题只在一处详述**：

| 想做什么 | 看哪份 |
|----------|--------|
| 了解项目、跑起来 | 本文件 |
| **本地 backup 定时任务**（判重 → 出报告 → 写观点 → 自检；**不推送 GitHub**） | [docs/DAILY.md](docs/DAILY.md)（WorkBuddy 定时任务 `Index Valuation Daily`，id `f3a34004-…`，周二至六 06:00） |
| 手工运行、环境变量、数据文件清单、排障、改动后验收 | [docs/RUNBOOK.md](docs/RUNBOOK.md) |
| 查某个数字从哪来：数据源接口/单位/口径 + 报告章节映射 | [docs/DATA.md](docs/DATA.md) |
| 改取数层代码、加数据源、理解调度语义 | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| 查"什么时候为什么改了" | [docs/CHANGELOG.md](docs/CHANGELOG.md) |

写文档的约定：同一内容不要在两份文档里各写一遍（第二处写指针）；主文档只写当前状态，
历史演进进 CHANGELOG；每个"坑"写清**现象 → 原因 → 处理**。

---

## 目录结构

```
index_valuation/
├── run_daily.py            ✅ 日常入口（v2）
├── docs/                   架构 / 数据源 / 数据地图 / 执行手册 / 变更记录
├── ivdata/                 ✅ 取数框架
│   ├── config.py           路径、设置、标的表、域优先级链
│   ├── contracts.py        Provider 基类与数据结构
│   ├── http.py             会话/限流/重试/容错解析
│   ├── registry.py         优先级链调度 + 质量门
│   ├── pipeline.py         业务编排 + 归一化 + 合并 + 原子写
│   ├── provenance.py       溯源
│   ├── store.py            JSON / CSV 读写
│   └── providers/          sina / em / exchange / csi / local
├── scripts/                加工与排版（v1 原样复用）
├── tests/                  单元测试（pytest，47 例，零联网、零数据依赖）
├── tools/                  辅助工具（站点构建等）
├── data/                   历史库（增量缓存）⚠ 禁删，详见 RUNBOOK 第四节
├── work/                   中间产物（可整体清空）
├── site/                   发布站构建产物（build_site.py 生成，不手改）
├── assets/                 echarts.min.js（图表库本地副本）+ favicon.svg
├── .github/workflows/      Actions 并行观察线（daily.yml）与 CI（ci.yml）
└── reports/                YYYY-MM/＝正式报告；misc/＝试运行/非标准；local_browser.html＝本地浏览页
```

一次性修正工具 `recompute_sharpe.py`、`reorder.py` 为非管线脚本，平时不用。

---

## 分支说明（v2.12.0 起：单一 main）

**只剩 `main` 一个分支**——GitHub Actions 是唯一权威写入者，Pages 用 Actions 模式直接部署
（不依赖任何分支）。`actions` 分支已删除。

云端流程：`checkout main` → `run_daily.py`（正式报告）→ commit + push main →
`build_pages_portal.py` 生成 `pages_build/`（12-01 起的报告）→ `upload-pages-artifact` →
`deploy-pages`。定义见 [.github/workflows/daily.yml](.github/workflows/daily.yml)。

本地定时任务（周二至六 06:00）只做 backup / 并行观察，**不再推送 main**；
本地 `data/` 仍独立生长，用于交叉校验。云端报告保留 12-01 起，10/11 月报告只在本地 backup。

云端定时为 UTC 周一至周五 16:16（＝北京周二至周六 00:16），工作日集合与本地一致；
但免费公共仓库的调度常延迟 4~8 小时，实际触发多在上午至下午，故这条线只作观察、不作准点交付。

---

## 变更记录摘要

<!-- CHANGELOG_DIGEST_BEGIN -->
- **2026-12-03 v2.12.0**：GitHub 云端转权威 + Pages Actions 模式 + 单一 main 分支
- **2026-12-02 v2.11.10**：云端后缀 `_gh` → `_cloud` + 修目录破坏 + Pages 日期完整
- **2026-12-02 v2.11.9**：favicon 底色对齐报告 + 修复 CI
<!-- CHANGELOG_DIGEST_END -->

完整记录见 [docs/CHANGELOG.md](docs/CHANGELOG.md)（v2.3.2 及更早压缩为归档摘要表，原文在 git 历史）。本节由 `tools/sync_readme.py` 从 CHANGELOG 自动同步，无需手改。
