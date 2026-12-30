# content-radar · Cross-Platform Content Radar Daily

English | [简体中文](README.zh-CN.md)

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
