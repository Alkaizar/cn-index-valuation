# Index Valuation Daily — A股宽基指数估值与多维跟踪

一个**每交易日自动更新的 A 股宽基指数估值日报**。它不播报行情，而是回答四个固定问题：
现在贵不贵（估值）、钱往哪走（资金）、情绪到哪一步（期权 PCR 与期货基差）、技术位置如何。
服务于长期配置与定投的日常参考——不求消息面时效，只求口径统一、来源可复核。

覆盖五只宽基：**上证50 / 沪深300 / 中证500 / 创业板指 / 科创50**（股指期货另含中证1000）。
产出是自包含的 HTML 单文件，可存档、可转发、可离线打开。

## 在线看报告

**<https://zetaursae.github.io/cn-index-valuation/>**

首页是日期下拉（按月分组）+ iframe，可选看任意一期；所有数据来自公开接口，无 token、无付费账号。

> **免责声明**：本项目为个人研究工具。数据全部来自公开接口（新浪财经、东方财富、沪深交易所、
> 中证指数公司），口径与来源在 [docs/DATA.md](docs/DATA.md) 逐项说明；内容不构成投资建议，
> 引用前请自行核对。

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

## 自己跑

```bash
# 依赖：Python 3.13 + requests / pandas / numpy
pip install -r requirements.txt

# PY 换成你本机的 Python 解释器路径；在项目根目录（本仓库克隆处）执行
PY=python

$PY run_daily.py                        # 跑一次（约 10~30 秒，21 发 HTTP）
$PY run_daily.py --check                # 只判断是否需要跑：RUN / SKIP
$PY run_daily.py --tag test             # 试运行：产物带 _test 后缀，不参与判重
```

产物：`reports/YYYY-MM/index_val_report_<日期>.html`（生成即归档）；试运行进 `reports/misc/`。
本地看全部历史：`python tools/build_local_browser.py` 生成 `reports/local_browser.html`，双击打开即可。

### 测试

```bash
pip install -r requirements-dev.txt     # pytest / ruff，仅开发用
python -m ruff check .
python -m pytest -q                     # 47 例，零联网零数据依赖，约 1 秒
```

`tests/` 覆盖"静默失效"类问题：配置契约、归一化单位换算、日期工具、路径与判重、报告文案护栏。
`.github/workflows/ci.yml` 在每次 push 和 PR 上跑这两步。

---

## 数据可靠性

- **只用公开接口**：新浪财经、东方财富、沪深交易所、中证指数公司——任何人可复现。
- **多源降级**：每个数据域配一条优先级链，主源失败自动切备源，单点故障不会开天窗。
- **历史只增不改**：已入库的历史永不重拉重算（2015–2017 段建库时写定后冻结），每日只追加增量。
- **留痕可复核**：每次运行记录各数据域的实际来源与耗时（`work/provenance.json`），报告页脚标注数据日期。
- **报告是快照**：已产出的报告只读不改，口径与文案的调整只作用于当期及以后。

实现细节见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

---

## 文档地图

每个主题只在一处详述，其余写指针：

| 想做什么 | 看哪份 |
|----------|--------|
| 手工运行、环境变量、数据文件清单、排障、改动后验收 | [docs/RUNBOOK.md](docs/RUNBOOK.md) |
| 本地定时任务执行清单 | [docs/DAILY.md](docs/DAILY.md) |
| 查某个数字从哪来：数据源接口 / 单位 / 口径 + 报告章节映射 | [docs/DATA.md](docs/DATA.md) |
| 改取数层代码、加数据源、理解调度语义 | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| 查"什么时候为什么改了" | [docs/CHANGELOG.md](docs/CHANGELOG.md) |

约定：主文档只写当前状态，历史演进进 CHANGELOG；每个"坑"写清现象 → 原因 → 处理。

## 目录结构

```
index_valuation/
├── run_daily.py           日常入口
├── ivdata/                取数框架（config / contracts / http / registry / pipeline / providers）
├── scripts/               加工与排版（模板 template2.html 在此）
├── tools/                 辅助工具（Pages 构建、本地浏览页生成等）
├── tests/                 单元测试
├── data/                  历史库（增量缓存）⚠ 禁删，详见 RUNBOOK
├── work/                  中间产物（可整体清空）
├── pages_build/           Pages 产物（workflow 生成，不入库）
├── assets/                echarts.min.js + favicon.svg
├── docs/                  架构 / 数据源 / 执行手册 / 变更记录
└── reports/               YYYY-MM/＝正式报告；misc/＝试运行；local_browser.html＝本地浏览页
```

## 自动化

GitHub Actions 每工作日自动跑一遍 `run_daily.py`，把报告与数据增量提交到 main，
再由 Pages 直接构建部署（历史各期从 12-01 起）。配置见 [.github/workflows/daily.yml](.github/workflows/daily.yml)。

免费公共仓库的定时任务常延迟数小时，实际触发多在上午至下午——这是调度特性，不影响数据口径。

---

## 变更记录摘要

<!-- CHANGELOG_DIGEST_BEGIN -->
- **2026-12-03 v2.12.1**：清理云端转权威后遗留的应用死代码
- **2026-12-03 v2.12.0**：GitHub 云端转权威 + Pages Actions 模式 + 单一 main 分支
- **2026-12-02 v2.11.10**：云端后缀 `_gh` → `_cloud` + 修目录破坏 + Pages 日期完整
<!-- CHANGELOG_DIGEST_END -->

完整记录见 [docs/CHANGELOG.md](docs/CHANGELOG.md)（v2.3.2 及更早压缩为归档摘要表）。
本节由 `tools/sync_readme.py` 从 CHANGELOG 自动同步，无需手改。
