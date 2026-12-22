#!/usr/bin/env python3
"""IndexNow 推送：读取 sitemap（含 /en 子站），批量提交 Bing / Yandex / Seznam / Naver。
用法：python3 scripts/indexnow.py [--dry] [--only-new]
"""
import os, re, sys, json, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "yuangong.nhpwr.com"
KEY = "58e54f582f3abf69e0bc26bbd1faafde"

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
        print("\n".join(urls[:5])); return
    for i in range(0, len(urls), 5000):
        batch = urls[i:i + 5000]
        body = json.dumps({"host": HOST, "key": KEY,
                           "keyLocation": f"https://{HOST}/{KEY}.txt",
                           "urlList": batch}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                     headers={"Content-Type": "application/json; charset=utf-8",
                                              "User-Agent": "nhpwr-indexnow/1.0 (+https://yuangong.nhpwr.com)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print("batch", i // 5000 + 1, r.status, len(batch))
        except Exception as e:
            print("batch", i // 5000 + 1, "FAILED", e)

if __name__ == "__main__":
    main()
