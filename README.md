# 跨平台内容雷达日报 · v1.0（2026-12-28 完整项目）

晨报第 2 题。Gemini 4 轮多轮推进（Deep Research 启动失败后转对话，见 GEMINI_LOG.md），
Muse 加工成可运行项目并实测。定位：每天 3 分钟看完跨平台真正重要的更新——
跨源去重、共振排序、每条给出入选理由、数据源健康透明。

## 怎么跑（纯 Python 标准库，免 Key）
```bash
python3 radar.py --items sample_items.json --config config.example.json --out-dir sample_output  # 离线样例
python3 radar.py --config config.example.json --fetch --history radar.db --out-dir out          # 在线采集+跨日去重
python3 tests/test_radar.py                                                                     # 自测
```
数据源（公开只读、免注册）：Hacker News Algolia、arXiv API、RSS/Atom、GitHub Search
（未认证额度低，失败自动降级并在报告标注）。不抓登录墙/反爬/付费源；
Product Hunt 无官方 token 不抓（Gemini 审查结论）。只存标题+链接+元数据，版权归原作者。

## 文件
radar.py（采集/去重/打分/出报）· config.example.json · sample_items.json ·
sample_output/daily.md+html（实测产出）· tests/（6 测试）· landing.html · 定价与获客.md

## 实测结果（2026-12-28 本地真跑）
6 测试全 PASS；样例 6 条 → 跨源同文合并（HN+中文RSS 共振）→ 日报 5 条，
招聘帖降权垫底，每条带打分理由。在线采集未在本机实测（避免无谓外网请求），
接口均为公开免 Key，首次运行请核对各源条款与额度。

## 怎么卖
免费版引流 → Pro ¥29/月（全源+自定义）→ Team ¥99/月。详见 定价与获客.md。
下一步（待用户点头）：发布样例日报、开公开仓库——本轮未对外发布。
