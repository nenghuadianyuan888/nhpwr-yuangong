# -*- coding: utf-8 -*-
"""部署与推送脚手架：写入 GitHub Pages 工作流、IndexNow 脚本、站点 README。"""
import os, hashlib

WORKFLOW = """name: Deploy static site to Pages
on:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
concurrency:
  group: pages
  cancel-in-progress: false
jobs:
  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Stage site files
        run: |
          mkdir -p _site
          rsync -a --exclude='.git' --exclude='_site' --exclude='_build' ./ _site/
      - uses: actions/configure-pages@v5
        with:
          enablement: true
          cname: __HOST__
      - uses: actions/upload-pages-artifact@v3
        with:
          path: _site
      - id: deployment
        uses: actions/deploy-pages@v4
"""

INDEXNOW = '''#!/usr/bin/env python3
"""IndexNow 推送：读取 sitemap（含 /en 子站），批量提交 Bing / Yandex / Seznam / Naver。
用法：python3 scripts/indexnow.py [--dry] [--only-new]
"""
import os, re, sys, json, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "__HOST__"
KEY = "__KEY__"

def sitemap_urls():
    urls = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "_build", ".github", "_site")]
        for fn in filenames:
            if fn.startswith("sitemap") and fn.endswith(".xml"):
                txt = open(os.path.join(dirpath, fn), encoding="utf-8").read()
                urls += re.findall(r"<loc>(.*?)</loc>", txt)
    # 只保留页面 URL，排除 sitemap 自身
    return [u for u in dict.fromkeys(urls) if not u.endswith(".xml")]

def new_urls():
    out = []
    for fn in ("new-urls-en.txt", "en/new-urls-en.txt", "new-urls-zh.txt"):
        fp = os.path.join(ROOT, fn)
        if os.path.isfile(fp):
            out += [u.strip() for u in open(fp, encoding="utf-8") if u.strip()]
    return [u for u in dict.fromkeys(out) if not u.endswith(".xml")]

def main():
    urls = new_urls() if "--only-new" in sys.argv else sitemap_urls()
    print(f"{HOST}: {len(urls)} URLs")
    if "--dry" in sys.argv:
        print("\\n".join(urls[:5])); return
    for i in range(0, len(urls), 5000):
        batch = urls[i:i + 5000]
        body = json.dumps({"host": HOST, "key": KEY,
                           "keyLocation": f"https://{HOST}/{KEY}.txt",
                           "urlList": batch}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                     headers={"Content-Type": "application/json; charset=utf-8",
                                              "User-Agent": "nhpwr-indexnow/1.0 (+https://__HOST__)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print("batch", i // 5000 + 1, r.status, len(batch))
        except Exception as e:
            print("batch", i // 5000 + 1, "FAILED", e)

if __name__ == "__main__":
    main()
'''

BAIDU = '''#!/usr/bin/env python3
"""百度搜索资源平台主动推送（需 Baidu 站长账号 + token）。
export BAIDU_TOKEN=xxxx ; python3 scripts/baidu_push.py
"""
import os, re, sys, json, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ.get("BAIDU_TOKEN", "")
HOST = "__HOST__"

def urls():
    out = []
    for fn in os.listdir(ROOT):
        if fn.startswith("sitemap") and fn.endswith(".xml"):
            out += re.findall(r"<loc>(.*?)</loc>", open(os.path.join(ROOT, fn), encoding="utf-8").read())
    return [u for u in dict.fromkeys(out) if not u.endswith(".xml")]

def main():
    if not TOKEN:
        print("缺少 BAIDU_TOKEN 环境变量"); return
    sites = [u for u in urls() if u.startswith(f"https://{HOST}/")][:10000]
    body = "\\n".join(sites).encode()
    req = urllib.request.Request(
        f"http://data.zz.baidu.com/urls?site=https://{HOST}&token={TOKEN}",
        data=body, headers={"Content-Type": "text/plain"})
    with urllib.request.urlopen(req, timeout=60) as r:
        print(r.read().decode())

if __name__ == "__main__":
    main()
'''

README = """# {cn_name} · {host}

{intro}

本仓库是 `{host}` 的纯静态站点源码（生成产物直接提交，无构建步骤），部署在 GitHub Pages。

## 结构

```
index.html                 首页
products/                  产品中心（6 条产品线，{n_products} 个型号详情页）
solutions/                 应用方案（6 个行业）
news/                      资讯中心（500 篇，6 个栏目）
about/ contact/ faq/       公司页
en/                        英文站（如已生成）
sitemap.xml                sitemap 索引 → sitemap-pages/products/news.xml
robots.txt · llms.txt · rss.xml · {key}.txt
.github/workflows/deploy.yml   GitHub Pages 自动发布
scripts/indexnow.py        IndexNow 推送
scripts/baidu_push.py      百度主动推送
```

## 发布步骤

1. 新建仓库（Public），把本目录内容推到 `main` 分支：
   ```bash
   git init && git add -A && git commit -m "init {host}"
   git branch -M main
   git remote add origin git@github.com:<你的账号>/{repo}.git
   git push -u origin main
   ```
2. 仓库 Settings → Pages → Build and deployment → Source 选 **GitHub Actions**。
3. 仓库 Settings → Pages → Custom domain 填 `{host}`，勾选 Enforce HTTPS。
4. 在西部数码 DNS 添加记录：
   - 类型 `CNAME`，主机名 `{sub}`，记录值 `<你的账号>.github.io.`
   - 若使用 apex 域或需要 CDN，可改为 Cloudflare 接管 DNS（保持 CNAME 不变）。
5. 等待证书签发（通常 10–30 分钟），访问 `https://{host}/` 验证。

## 索引推送

```bash
python3 scripts/indexnow.py           # Bing / Yandex / Seznam / Naver 即时推送
BAIDU_TOKEN=xxxx python3 scripts/baidu_push.py   # 百度主动推送（每日配额）
```

搜索引擎侧需手动提交 sitemap（每站一次）：
- Google Search Console：`https://{host}/sitemap.xml`
- Bing Webmaster：同上（IndexNow 已覆盖）
- 百度搜索资源平台 / 头条搜索站长平台 / 360 / 神马：提交 sitemap 与主动推送 token

## 维护

- 内容更新：重新生成后 `git add -A && git commit -m "update" && git push`，Actions 自动发布。
- 站点数据索引（页脚 AI/GEO 区块）随生成自动更新，无需手改。
"""

def write_scaffold(out, site, n_products):
    host = f"{site['sub']}.nhpwr.com"
    key = hashlib.md5(host.encode()).hexdigest()
    with open(os.path.join(out, f"{key}.txt"), "w", encoding="utf-8") as f:
        f.write(key)
    os.makedirs(os.path.join(out, ".github", "workflows"), exist_ok=True)
    with open(os.path.join(out, ".github", "workflows", "deploy.yml"), "w", encoding="utf-8") as f:
        f.write(WORKFLOW.replace("__HOST__", host))
    os.makedirs(os.path.join(out, "scripts"), exist_ok=True)
    with open(os.path.join(out, "scripts", "indexnow.py"), "w", encoding="utf-8") as f:
        f.write(INDEXNOW.replace("__HOST__", host).replace("__KEY__", key))
    with open(os.path.join(out, "scripts", "baidu_push.py"), "w", encoding="utf-8") as f:
        f.write(BAIDU.replace("__HOST__", host))
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as f:
        f.write(README.format(cn_name=site["cn_name"], host=host, sub=site["sub"],
                              intro=site["intro"], n_products=n_products, key=key,
                              repo=f"nhpwr-{site['sub']}"))
    return key
