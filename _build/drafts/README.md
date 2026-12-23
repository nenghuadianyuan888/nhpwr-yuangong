# 产品文章草稿箱

- 队列：queue-zh.jsonl / queue-en.jsonl，各 3000 条（1000 型号 × 3 种体裁）
- 体裁：select 选型指南 / calc 压降核算 / fault 现场故障排查
- 状态：state.json 记录各语言“已发布条数”，构建时只渲染该条数之前的条目
- 发布：GitHub Actions 每日 UTC 01:10（北京 09:10）先执行 scripts/publish_drafts.py --count 10，再整站重建
- 纪律：未发布条目不会出现在页面、sitemap、IndexNow 与百度推送中；草稿目录随 _build 一起不参与 Pages 发布
