# content-radar · 跨平台内容雷达日报

每天 3 分钟看完跨平台真正重要的更新：跨源去重、共振排序、每条给出入选理由、数据源健康透明。纯 Python 标准库，免 API Key。

## 怎么跑

```bash
python3 radar.py --items sample_items.json --config config.example.json --out-dir sample_output  # 离线样例
python3 radar.py --config config.example.json --fetch --history radar.db --out-dir out          # 在线采集+跨日去重
python3 tests/test_radar.py                                                                     # 自测
```

数据源（公开只读、免注册）：Hacker News Algolia、arXiv API、RSS/Atom、GitHub Search（未认证额度低，失败自动降级并在报告标注）。不抓登录墙/反爬/付费源；Product Hunt 无官方 token 不抓。只存标题+链接+元数据，版权归原作者。

## 文件

`radar.py`（采集/去重/打分/出报）· `config.example.json` · `sample_items.json` · `sample_output/daily.md` + `daily.html`（实测产出）· `tests/`（6 测试）· `landing.html`

## 实测结果

6 测试全 PASS；样例 6 条 → 跨源同文合并（HN+中文 RSS 共振）→ 日报 5 条，招聘帖降权垫底，每条带打分理由。在线采集接口均为公开免 Key，首次运行请核对各源条款与额度。

---

# content-radar · Cross-Platform Content Radar Daily

See what actually matters across platforms in 3 minutes a day: cross-source deduplication, resonance ranking, a stated reason for every item picked, and transparent source health. Pure Python standard library, no API key needed.

## How to run

```bash
python3 radar.py --items sample_items.json --config config.example.json --out-dir sample_output  # offline sample
python3 radar.py --config config.example.json --fetch --history radar.db --out-dir out          # live fetch + cross-day dedupe
python3 tests/test_radar.py                                                                     # self-test
```

Sources (public, read-only, no signup): Hacker News Algolia, arXiv API, RSS/Atom, GitHub Search (low unauthenticated quota; failures degrade gracefully and are flagged in the report). No login-walled, anti-scraping, or paywalled sources; Product Hunt is skipped without an official token. Only titles, links, and metadata are stored; copyright stays with the original authors.

## Files

`radar.py` (fetch / dedupe / score / report) · `config.example.json` · `sample_items.json` · `sample_output/daily.md` + `daily.html` (tested output) · `tests/` (6 tests) · `landing.html`

## Test results

All 6 tests pass. Sample: 6 items → cross-source duplicates merged (HN + Chinese RSS resonance) → 5-item daily, job posts down-ranked to the bottom, every item with its scoring rationale. Live-fetch endpoints are all public and key-free; check each source's terms and quotas before first use.
