#!/usr/bin/env python3
"""跨平台内容雷达日报 — 只读聚合 / 去重 / 打分 / 出报（纯标准库，免 Key）。

两种模式：
  离线（默认可测）：python3 radar.py --items sample_items.json --out-dir sample_output
  在线采集：        python3 radar.py --config config.example.json --fetch --out-dir out
    数据源（均为公开只读接口，无需注册 Key）：
      - Hacker News: Algolia 公开搜索 API
      - GitHub: Search REST API（未认证额度较低，失败自动降级跳过）
      - RSS/Atom: 配置里任意公开 feed（中文媒体、Product Hunt RSS 等）
    单源失败只跳过该源并在报告中标注，绝不整报崩溃。

去重三级：①URL 规范化（剥追踪参数）②标题 trigram Jaccard 相似度
          ③SQLite 历史指纹（跨日防旧闻重复，--history radar.db）
打分：来源权重 + log 热度 + 评论 - 时龄衰减 + 关注词加成 - 降权词惩罚
      + 跨源共振加成（同一故事多源出现时合并来源标签并加分）
输出：daily.md + daily.html（自包含，无外部资源）
"""
import argparse, html, json, math, re, sqlite3, sys, time
import urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

SOURCE_WEIGHT = {"Hacker News": 3, "GitHub": 3, "arXiv": 3, "Product Hunt": 2,
                 "Reddit": 2, "中文科技RSS": 2, "RSS": 2, "其他": 1}
TRACKING = ("utm_", "ref", "fbclid", "gclid", "spm", "from")

def norm_url(u):
    p = urllib.parse.urlparse(u or "")
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
         if not any(k.startswith(t) for t in TRACKING)]
    host = p.netloc.lower().removeprefix("www.")
    return host + p.path.rstrip("/") + ("?" + urllib.parse.urlencode(q) if q else "")

def norm_title(t):
    return re.sub(r"[\s\W_]+", "", (t or "").lower(), flags=re.UNICODE)

def trigrams(s):
    s = norm_title(s)
    return {s[i:i+3] for i in range(len(s) - 2)} or ({s} if s else set())

def title_sim(a, b):
    A, B = trigrams(a), trigrams(b)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)

def score(it, cfg):
    w = SOURCE_WEIGHT.get(it.get("source", "其他"), 1)
    s = (w * 10 + math.log1p(it.get("points", 0)) * 2
         + math.log1p(it.get("comments", 0))
         - it.get("age_hours", 0) * 0.3)
    title = (it.get("title") or "").lower()
    if any(k.lower() in title for k in cfg.get("boost_keywords", [])):
        s *= 1.15
    if any(k.lower() in title for k in cfg.get("penalty_keywords", [])):
        s *= 0.4
    sources = it.get("sources") or [it.get("source")]
    s *= 1 + 0.25 * (len(set(sources)) - 1)
    return round(s, 2)

def dedup(items, cfg):
    kept = []
    for it in sorted(items, key=lambda x: score(x, cfg), reverse=True):
        it = dict(it); it.setdefault("sources", [it.get("source", "其他")])
        dup_of = None
        for k in kept:
            if norm_url(it["url"]) == norm_url(k["url"]) or \
               title_sim(it["title"], k["title"]) >= cfg.get("title_sim_threshold", 0.75):
                dup_of = k; break
        if dup_of is None:
            kept.append(it)
        else:
            for s in it["sources"]:
                if s not in dup_of["sources"]:
                    dup_of["sources"].append(s)
    return sorted(kept, key=lambda x: score(x, cfg), reverse=True)

def filter_seen(items, db_path, keep_days=7):
    con = sqlite3.connect(db_path)
    con.execute("CREATE TABLE IF NOT EXISTS seen (fp TEXT PRIMARY KEY, ts REAL)")
    cutoff = time.time() - keep_days * 86400
    con.execute("DELETE FROM seen WHERE ts < ?", (cutoff,))
    fresh, skipped = [], 0
    for it in items:
        fp = norm_url(it["url"])
        if con.execute("SELECT 1 FROM seen WHERE fp=?", (fp,)).fetchone():
            skipped += 1
        else:
            fresh.append(it)
            con.execute("INSERT OR IGNORE INTO seen VALUES (?,?)", (fp, time.time()))
    con.commit(); con.close()
    return fresh, skipped

def _get_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "content-radar/1.0 (read-only)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

def fetch_hn(cfg):
    q = urllib.parse.quote(cfg.get("hn_query", "AI"))
    data = _get_json(f"https://hn.algolia.com/api/v1/search_by_date?query={q}&tags=story&hitsPerPage=30")
    now = time.time(); out = []
    for h in data.get("hits", []):
        if not h.get("title"):
            continue
        out.append({"title": h["title"],
                    "url": h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}",
                    "source": "Hacker News", "points": h.get("points") or 0,
                    "comments": h.get("num_comments") or 0,
                    "age_hours": round((now - h.get("created_at_i", now)) / 3600, 1)})
    return out

def fetch_github(cfg):
    q = urllib.parse.quote(cfg.get("github_query", "AI agent stars:>100"))
    data = _get_json(f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=20")
    out = []
    for r in data.get("items", []):
        out.append({"title": f"{r['full_name']} — {r.get('description') or ''}".strip(" —"),
                    "url": r["html_url"], "source": "GitHub",
                    "points": r.get("stargazers_count", 0),
                    "comments": r.get("open_issues_count", 0), "age_hours": 24})
    return out

def fetch_rss(cfg):
    out = []
    for feed in cfg.get("rss_feeds", []):
        req = urllib.request.Request(feed["url"], headers={"User-Agent": "content-radar/1.0 (read-only)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            root = ET.fromstring(r.read())
        for item in root.iter("item"):
            t, link = item.findtext("title"), item.findtext("link")
            if t and link:
                out.append({"title": t.strip(), "url": link.strip(),
                            "source": feed.get("name", "RSS"),
                            "points": 0, "comments": 0, "age_hours": 12})
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("a:entry", ns):
            t = entry.findtext("a:title", namespaces=ns)
            link_el = entry.find("a:link", ns)
            link = link_el.get("href") if link_el is not None else None
            if t and link:
                out.append({"title": t.strip(), "url": link,
                            "source": feed.get("name", "RSS"),
                            "points": 0, "comments": 0, "age_hours": 12})
    return out

def fetch_arxiv(cfg):
    q = urllib.parse.quote(cfg.get("arxiv_query", "cat:cs.AI"))
    url = f"https://export.arxiv.org/api/query?search_query={q}&sortBy=submittedDate&sortOrder=descending&max_results=20"
    req = urllib.request.Request(url, headers={"User-Agent": "content-radar/1.0 (read-only)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        root = ET.fromstring(r.read())
    ns = {"a": "http://www.w3.org/2005/Atom"}; out = []
    for e in root.findall("a:entry", ns):
        t = (e.findtext("a:title", namespaces=ns) or "").strip()
        link = e.findtext("a:id", namespaces=ns) or ""
        if t and link:
            out.append({"title": " ".join(t.split()), "url": link.strip(),
                        "source": "arXiv", "points": 0, "comments": 0, "age_hours": 24})
    return out

FETCHERS = {"hn": fetch_hn, "github": fetch_github, "rss": fetch_rss, "arxiv": fetch_arxiv}

def fetch_all(cfg):
    items, errors = [], []
    for name in cfg.get("sources", ["hn", "github", "rss"]):
        try:
            got = FETCHERS[name](cfg)
            items += got
            print(f"[{name}] 采集 {len(got)} 条")
        except Exception as e:
            errors.append(f"{name}: {e}")
            print(f"[{name}] 失败已跳过: {e}", file=sys.stderr)
    return items, errors

def score_reasons(it, cfg):
    r = [f"来源权重{SOURCE_WEIGHT.get(it.get('source','其他'),1)}",
         f"热度{it.get('points',0)}", f"时龄{it.get('age_hours',0)}h"]
    srcs = it.get("sources") or [it.get("source")]
    if len(set(srcs)) > 1: r.append(f"跨源共振×{len(set(srcs))}")
    t = (it.get("title") or "").lower()
    if any(k.lower() in t for k in cfg.get("boost_keywords", [])): r.append("关注词加成")
    if any(k.lower() in t for k in cfg.get("penalty_keywords", [])): r.append("降权词惩罚")
    return "·".join(r)

def apply_source_cap(ranked, cfg):
    cap = cfg.get("per_source_cap")
    if not cap: return ranked
    seen, out = {}, []
    for it in ranked:
        src = it.get("source", "其他")
        if seen.get(src, 0) >= cap: continue
        seen[src] = seen.get(src, 0) + 1; out.append(it)
    return out

def render_md(ranked, total, errors, cfg):
    lines = ["# 跨平台内容雷达日报", "",
             f"原始 {total} 条，去重排序后 Top {len(ranked)}。", ""]
    if errors:
        lines += ["> ⚠️ 以下数据源本次失败已跳过：" + "；".join(errors), ""]
    for i, it in enumerate(ranked, 1):
        src = " + ".join(it.get("sources", [it.get("source", "")]))
        lines.append(f"{i}. **[{it['title']}]({it['url']})** — {src} · "
                     f"热度 {it.get('points',0)} · 评论 {it.get('comments',0)} · "
                     f"{it.get('age_hours',0)}h 前 · 分 {score(it, cfg)} · {score_reasons(it, cfg)}")
    lines += ["", "---", "只读聚合公开标题与链接，版权归原作者，点击原文阅读。"]
    return "\n".join(lines) + "\n"

def render_html(ranked, total, errors, cfg):
    rows = "\n".join(
        f'<li><a href="{html.escape(it["url"])}">{html.escape(it["title"])}</a>'
        f'<span class="meta">{" + ".join(it.get("sources",[it.get("source","")]))} · '
        f'热度 {it.get("points",0)} · 评论 {it.get("comments",0)} · '
        f'{it.get("age_hours",0)}h 前 · 分 {score(it, cfg)}</span></li>'
        for it in ranked)
    warn = f'<p class="warn">⚠️ 数据源失败已跳过：{html.escape("；".join(errors))}</p>' if errors else ""
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>跨平台内容雷达日报</title><style>
body{{font-family:system-ui,sans-serif;max-width:820px;margin:2rem auto;padding:0 1rem;line-height:1.7}}
.meta{{display:block;color:#666;font-size:.85em}} .warn{{color:#b45309}}
li{{margin:.6rem 0}} a{{color:#1d4ed8;text-decoration:none}} a:hover{{text-decoration:underline}}
</style></head><body><h1>跨平台内容雷达日报</h1>
<p>原始 {total} 条，去重排序后 Top {len(ranked)}。</p>{warn}<ol>{rows}</ol>
<hr><p>只读聚合公开标题与链接，版权归原作者，点击原文阅读。</p></body></html>"""

def main():
    ap = argparse.ArgumentParser(description="跨平台内容雷达日报")
    ap.add_argument("--items", help="离线 items.json")
    ap.add_argument("--config", help="config.json（在线采集与打分参数）")
    ap.add_argument("--fetch", action="store_true", help="在线采集免 Key 数据源")
    ap.add_argument("--history", help="SQLite 历史库路径（跨日去重）")
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--top", type=int, default=12)
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8")) if a.config else {}
    errors = []
    if a.fetch:
        items, errors = fetch_all(cfg)
    elif a.items:
        items = json.loads(Path(a.items).read_text(encoding="utf-8"))
    else:
        ap.error("需要 --items（离线）或 --fetch（在线）")
    total = len(items)
    ranked = dedup(items, cfg)
    if a.history:
        ranked, skipped = filter_seen(ranked, a.history)
        print(f"跨日去重跳过旧闻 {skipped} 条")
    ranked = apply_source_cap(ranked, cfg)[:a.top]
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "daily.md").write_text(render_md(ranked, total, errors, cfg), encoding="utf-8")
    (out / "daily.html").write_text(render_html(ranked, total, errors, cfg), encoding="utf-8")
    print(f"{total} 条 -> 日报 {len(ranked)} 条 -> {out}/daily.md + daily.html")

if __name__ == "__main__":
    main()
