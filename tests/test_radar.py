import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import radar

CFG = {"boost_keywords": ["agent"], "penalty_keywords": ["hiring"], "title_sim_threshold": 0.75}
ITEMS = json.loads((Path(__file__).parent.parent / "sample_items.json").read_text(encoding="utf-8"))

def test_url_norm_strips_tracking():
    assert radar.norm_url("https://www.example.com/a/?utm_source=x&ref=y") == "example.com/a"

def test_title_sim():
    assert radar.title_sim("Open-source agent framework hits 10k stars",
                           "Open-source agent framework hits 10k stars!") > 0.9
    assert radar.title_sim("本地大模型推理成本", "New AI coding assistant") < 0.3

def test_dedup_merges_sources():
    ranked = radar.dedup(ITEMS, CFG)
    assert len(ranked) == 5, ranked  # 6 条中 HN 与 RSS 同文合并
    merged = [r for r in ranked if len(r["sources"]) > 1]
    assert merged and "中文科技RSS" in merged[0]["sources"]

def test_penalty_keyword_ranks_last():
    ranked = radar.dedup(ITEMS, CFG)
    assert "hiring" in ranked[-1]["title"].lower()

def test_history_cross_day():
    with tempfile.TemporaryDirectory() as d:
        db = str(Path(d) / "h.db")
        fresh, skipped = radar.filter_seen(radar.dedup(ITEMS, CFG), db)
        assert skipped == 0 and len(fresh) == 5
        fresh2, skipped2 = radar.filter_seen(radar.dedup(ITEMS, CFG), db)
        assert skipped2 == 5 and fresh2 == []

def test_render():
    ranked = radar.dedup(ITEMS, CFG)
    md = radar.render_md(ranked, len(ITEMS), ["rss: boom"], CFG)
    assert "数据源本次失败" in md and "跨平台内容雷达日报" in md
    html = radar.render_html(ranked, len(ITEMS), [], CFG)
    assert "<ol>" in html and "example.com" in html

if __name__ == "__main__":
    for name, fn in sorted({k: v for k, v in globals().items() if k.startswith("test_")}.items()):
        fn(); print(f"PASS {name}")
    print("ALL PASS")
