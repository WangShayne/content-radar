# content-radar · 跨平台内容雷达日报

**信息源太多、同一条新闻在每个平台重复出现？content-radar 把 Hacker News、arXiv、RSS、GitHub 的公开更新采到一起，跨源去重、按「共振」排序，每天生成一份 3 分钟能看完的 Top N 日报——每条都写明为什么入选。给想跟踪 AI/科技动态、又不想刷四个信息流的人。**

![Python 3](https://img.shields.io/badge/Python-3-blue)
![零依赖](https://img.shields.io/badge/dependencies-none%20(stdlib%20only)-brightgreen)
![测试](https://img.shields.io/badge/tests-6%20passing-brightgreen)
![免 API Key](https://img.shields.io/badge/API%20key-not%20required-orange)

![content-radar 流程总览：多源采集 → 跨源去重 → 共振打分 → 日报输出](docs/overview.png)

## 它干什么

- **多源采集，免注册免 Key**：Hacker News（Algolia）、arXiv API、RSS/Atom、GitHub Search，全部是公开只读接口。
- **跨源去重**：URL 归一（去掉 `utm_source` 等跟踪参数）+ 标题相似度合并——同一件事在 HN 和中文 RSS 都出现，只保留一条，并标注全部来源。
- **共振排序**：来源权重 × 热度 × 时龄衰减打分；多源同时报道（共振）加成，你的关注词加成，招聘/软文等降权词惩罚。
- **每条带入选理由**：分数后面直接写清「来源权重3·热度420·时龄5h·跨源共振×2·关注词加成」，排序不黑箱。
- **跨日去重 + 源健康透明**：SQLite 历史库记住看过的条目，昨天上过榜的今天不再重复；某个源采集失败会在报告里明说，不假装没事。

> **场景**：你每天早上想知道 AI 圈发生了什么，又不想在 HN、GitHub、arXiv 和几个 RSS 之间来回刷。跑一条命令，打开 `out/daily.md`：5 分钟内看完 Top 10，每条点开就是原文；同一条新闻不会在四个平台各看一遍，招聘帖自动沉底。

## 工作流程

```mermaid
flowchart LR
    A["多源采集<br/>HN · arXiv · RSS · GitHub"] --> B["跨源去重<br/>URL 归一 + 标题相似度"]
    B --> C["共振打分<br/>热度 · 时龄 · 共振 · 关注/降权词"]
    C --> D["日报输出<br/>Top N · Markdown + HTML · 带理由"]
    D -.-> E[("SQLite 历史库<br/>跨日去重")]
    E -.-> B
```

## 真实样例输出

以下摘自仓库内实测产出 [`sample_output/daily.md`](sample_output/daily.md)（离线样例 6 条 → 去重后 Top 5）：

```markdown
# 跨平台内容雷达日报

原始 6 条，去重排序后 Top 5。

1. **[Show HN: Open-source agent framework hits 10k stars](https://example.com/agent-framework?utm_source=hn)** — Hacker News + 中文科技RSS · 热度 420 · 评论 180 · 5h 前 · 分 65.81 · 来源权重3·热度420·时龄5h·跨源共振×2·关注词加成
2. **[acme/agent-framework — Build reliable AI agents](https://github.com/acme/agent-framework)** — GitHub · 热度 10200 · 评论 95 · 24h 前 · 分 52.7 · 来源权重3·热度10200·时龄24h·关注词加成
…
5. **[We are hiring: growth marketer (remote)](https://example.com/jobs/growth)** — 其他 · 热度 5 · 评论 0 · 2h 前 · 分 5.19 · 来源权重1·热度5·时龄2h·降权词惩罚
```

看点：同一条新闻被 HN 和中文 RSS 同时报道，合并后靠「跨源共振×2」冲到第一（65.81 分）；招聘帖命中降权词，垫底（5.19 分）。

## 快速开始

纯 Python 标准库，无需安装任何依赖：

```bash
# 1) 离线样例：不联网，用仓库自带数据立刻看到日报长什么样
python3 radar.py --items sample_items.json --config config.example.json --out-dir sample_output

# 2) 在线采集：拉取四个公开源，带跨日去重历史库
python3 radar.py --config config.example.json --fetch --history radar.db --out-dir out

# 3) 自测
python3 tests/test_radar.py
```

把 `config.example.json` 复制一份改成你的：`hn_query` / `github_query` / `arxiv_query` 决定搜什么，`rss_feeds` 加你自己的订阅源，`boost_keywords` / `penalty_keywords` 决定什么加分、什么沉底，`per_source_cap` 限制单个源最多占几条。

## 参数与输出

| 参数 | 作用 |
|---|---|
| `--items FILE` | 离线模式：读本地 items.json，不联网 |
| `--config FILE` | 配置：数据源、查询词、RSS 列表、关注/降权词、去重阈值 |
| `--fetch` | 在线采集公开免 Key 数据源 |
| `--history FILE` | SQLite 历史库路径，启用跨日去重 |
| `--out-dir DIR` | 输出目录 |
| `--top N` | 日报保留条数 |

输出：`daily.md`（Markdown 日报）+ `daily.html`（同内容网页版），含数据源失败提示（如有）。

## 文件结构

```
radar.py               采集 / 去重 / 打分 / 出报（单文件，标准库）
config.example.json    示例配置：四源 + 查询词 + 关注/降权词
sample_items.json      离线样例数据（6 条）
sample_output/         实测产出 daily.md + daily.html
tests/test_radar.py    6 个测试
docs/overview.png      本页流程图
landing.html           项目介绍页
```

## 测试

```bash
python3 tests/test_radar.py
# PASS × 6 → ALL PASS
```

覆盖：URL 归一去跟踪参数、标题相似度、跨源合并去重、降权词垫底、跨日历史去重、Markdown/HTML 渲染（含源失败提示）。

## 诚实边界

- 只用公开只读、免注册接口；不抓登录墙、反爬或付费源。Product Hunt 无官方 token，不抓。
- GitHub Search 未认证额度低，失败时自动降级并在报告中标注，不会静默缺源。
- 只存标题 + 链接 + 元数据，版权归原作者，点击原文阅读。
- 在线采集首次运行前，请核对各数据源的条款与额度；排序权重是启发式，不代表重要性真理——理由都写在每条后面，不同意可以改配置。

---

# content-radar · Cross-Platform Content Radar Daily

**Too many feeds, and the same story showing up on every platform? content-radar pulls public updates from Hacker News, arXiv, RSS, and GitHub into one place, deduplicates across sources, ranks by "resonance," and produces a Top-N daily digest you can finish in 3 minutes — with the reason for every pick spelled out. For anyone tracking AI/tech news who doesn't want to scroll four feeds.**

![Python 3](https://img.shields.io/badge/Python-3-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-none%20(stdlib%20only)-brightgreen)
![Tests](https://img.shields.io/badge/tests-6%20passing-brightgreen)
![No API key](https://img.shields.io/badge/API%20key-not%20required-orange)

![content-radar overview: fetch → dedupe → rank → daily digest](docs/overview.png)

## What it does

- **Multi-source fetch, no signup, no key**: Hacker News (Algolia), arXiv API, RSS/Atom, GitHub Search — all public, read-only endpoints.
- **Cross-source deduplication**: URL normalization (strips `utm_source` and other tracking params) plus title-similarity merging — the same story on HN and a Chinese RSS feed becomes one entry listing both sources.
- **Resonance ranking**: source weight × popularity × age decay; stories covered by multiple sources get a resonance boost, your boost keywords add points, and job-post/advertorial keywords are penalized.
- **A reason for every item**: each score is followed by its rationale (e.g. "source weight 3 · heat 420 · age 5h · cross-source resonance ×2 · keyword boost"). No black box.
- **Cross-day dedupe + transparent source health**: a SQLite history remembers what you've seen so yesterday's items don't repeat; if a source fails, the report says so instead of pretending everything is fine.

> **Scenario**: every morning you want to know what happened in AI without bouncing between HN, GitHub, arXiv, and a few RSS feeds. Run one command, open `out/daily.md`, and finish the Top 10 in minutes — each item links to the original, no story appears four times, and job posts sink to the bottom on their own.

## How it works

```mermaid
flowchart LR
    A["Fetch<br/>HN · arXiv · RSS · GitHub"] --> B["Dedupe<br/>URL normalization + title similarity"]
    B --> C["Rank<br/>heat · age · resonance · keywords"]
    C --> D["Daily digest<br/>Top N · Markdown + HTML · with reasons"]
    D -.-> E[("SQLite history<br/>cross-day dedupe")]
    E -.-> B
```

## Sample output

From the tested output in [`sample_output/daily.md`](sample_output/daily.md) (offline sample: 6 items → deduplicated Top 5; full excerpt in the Chinese section above):

- #1, 65.81 pts — the same story reported by both Hacker News and a Chinese tech RSS feed, merged and boosted by "cross-source resonance ×2".
- #5, 5.19 pts — a hiring post, pushed to the bottom by the penalty keyword.

## Quick start

Pure Python standard library — nothing to install:

```bash
# 1) Offline sample: no network, see the digest immediately
python3 radar.py --items sample_items.json --config config.example.json --out-dir sample_output

# 2) Live fetch: four public sources + cross-day dedupe history
python3 radar.py --config config.example.json --fetch --history radar.db --out-dir out

# 3) Self-test
python3 tests/test_radar.py
```

Copy `config.example.json` and make it yours: `hn_query` / `github_query` / `arxiv_query` control what gets searched, `rss_feeds` adds your own feeds, `boost_keywords` / `penalty_keywords` control what rises and what sinks, `per_source_cap` caps how many slots one source can take.

## Options and output

| Option | Purpose |
|---|---|
| `--items FILE` | Offline mode: read a local items.json, no network |
| `--config FILE` | Config: sources, queries, RSS list, boost/penalty keywords, dedupe threshold |
| `--fetch` | Fetch live from public key-free sources |
| `--history FILE` | SQLite history path; enables cross-day dedupe |
| `--out-dir DIR` | Output directory |
| `--top N` | How many items the digest keeps |

Output: `daily.md` (Markdown digest) + `daily.html` (same content as a web page), including source-failure notices when any source fails.

## Files

```
radar.py               fetch / dedupe / score / report (single file, stdlib only)
config.example.json    example config: four sources + queries + keywords
sample_items.json      offline sample data (6 items)
sample_output/         tested output: daily.md + daily.html
tests/test_radar.py    6 tests
docs/overview.png      the flow diagram on this page
landing.html           project landing page
```

## Tests

```bash
python3 tests/test_radar.py
# PASS × 6 → ALL PASS
```

Covers URL normalization, title similarity, cross-source merge, penalty-keyword ranking, cross-day history dedupe, and Markdown/HTML rendering (including source-failure notices).

## Honest limits

- Public, read-only, no-signup endpoints only; no login-walled, anti-scraping, or paywalled sources. Product Hunt is skipped without an official token.
- GitHub Search has a low unauthenticated quota; failures degrade gracefully and are flagged in the report — never silently missing.
- Only titles, links, and metadata are stored; copyright stays with the original authors.
- Check each source's terms and quotas before first live use. Ranking weights are heuristics, not ground truth — the rationale is printed next to every item, and the config is yours to tune.
