# 远距离供电系统 · yuangong.nhpwr.com

局端升压、电缆传输、远端降压的直流远供系统：280–800 V 链路、0.3–30 kW 容量，覆盖公路与铁路隧道、5G 基站拉远、高速监控、综合管廊、矿山与海岛站点。

本仓库是 `yuangong.nhpwr.com` 的纯静态站点源码（生成产物直接提交，无构建步骤），部署在 GitHub Pages。

## 结构

```
index.html                 首页
products/                  产品中心（6 条产品线，1000 个型号详情页）
solutions/                 应用方案（6 个行业）
news/                      资讯中心（500 篇，6 个栏目）
about/ contact/ faq/       公司页
en/                        英文站（如已生成）
sitemap.xml                sitemap 索引 → sitemap-pages/products/news.xml
robots.txt · llms.txt · rss.xml · 58e54f582f3abf69e0bc26bbd1faafde.txt
.github/workflows/deploy.yml   GitHub Pages 自动发布
scripts/indexnow.py        IndexNow 推送
scripts/baidu_push.py      百度主动推送
```

## 发布步骤

1. 新建仓库（Public），把本目录内容推到 `main` 分支：
   ```bash
   git init && git add -A && git commit -m "init yuangong.nhpwr.com"
   git branch -M main
   git remote add origin git@github.com:<你的账号>/nhpwr-yuangong.git
   git push -u origin main
   ```
2. 仓库 Settings → Pages → Build and deployment → Source 选 **GitHub Actions**。
3. 仓库 Settings → Pages → Custom domain 填 `yuangong.nhpwr.com`，勾选 Enforce HTTPS。
4. 在西部数码 DNS 添加记录：
   - 类型 `CNAME`，主机名 `yuangong`，记录值 `<你的账号>.github.io.`
   - 若使用 apex 域或需要 CDN，可改为 Cloudflare 接管 DNS（保持 CNAME 不变）。
5. 等待证书签发（通常 10–30 分钟），访问 `https://yuangong.nhpwr.com/` 验证。

## 索引推送

```bash
python3 scripts/indexnow.py           # Bing / Yandex / Seznam / Naver 即时推送
BAIDU_TOKEN=xxxx python3 scripts/baidu_push.py   # 百度主动推送（每日配额）
```

搜索引擎侧需手动提交 sitemap（每站一次）：
- Google Search Console：`https://yuangong.nhpwr.com/sitemap.xml`
- Bing Webmaster：同上（IndexNow 已覆盖）
- 百度搜索资源平台 / 头条搜索站长平台 / 360 / 神马：提交 sitemap 与主动推送 token

## 维护

- 内容更新：重新生成后 `git add -A && git commit -m "update" && git push`，Actions 自动发布。
- 站点数据索引（页脚 AI/GEO 区块）随生成自动更新，无需手改。

## 每日定时发布

`.github/workflows/daily-publish.yml` 每天 UTC 01:10 重建站点，中英各新增 12 篇（可在手动触发时把 `count` 改成 10–20），
并自动重写 sitemap / rss.xml / llms.txt，最后把当天新增 URL 提交 IndexNow。

```bash
# 本地模拟某一天
NH_TODAY=2026-12-23 NH_DAILY=1 NH_OUT=/tmp/try   NH_TPL=./_build/templates NH_ASSETS=./assets python3 _build/build.py --lang zh
```
