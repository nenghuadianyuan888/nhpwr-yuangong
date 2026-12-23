# -*- coding: utf-8 -*-
"""远距离供电（直流远供）静态站生成器：python3 build.py [--lang zh|en|both]"""
import os, sys, re, json, math, hashlib, datetime, shutil, tempfile
from jinja2 import Environment, FileSystemLoader, select_autoescape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_config import SITES, COMPANY, get_site
import content_products as CP
import content_news as CN
import content_drafts as CDF
import publish as PUB

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("NH_ROOT") or os.path.dirname(HERE)
TPL = os.environ.get("NH_TPL") or os.path.join(HERE, "templates")
ASSETS = os.environ.get("NH_ASSETS") or os.path.join(HERE, "assets")
SITE_ROOT = os.environ.get("NH_OUT")
_T = os.environ.get("NH_TODAY")
TODAY = datetime.date(*[int(x) for x in _T.split("-")]) if _T else datetime.date(2026, 12, 22)
DAILY = os.environ.get("NH_DAILY") == "1"
DAILY_N = int(os.environ.get("NH_DAILY_N", "12"))

SUB = "yuangong"

SLUG = {"JG": "local-end", "YD": "remote-end", "YS": "booster", "SD": "tunnel",
        "JZ": "base-station", "JK": "cctv", "FL": "protection"}

CATS = [
    dict(code="JG", slug="local-end", name="局端电源发生器", en="Local-End Power Generators",
         img="b/jg-mid-1",
         desc="把现场交流升压到 280–800 V 直流，1–30 kW，恒压/恒功率/限流三模式，经隔离后沿电缆送出",
         desc_en="Site AC stepped up to 280–800 V DC, 1–30 kW, CV / CP / current-limit modes, isolated output to the cable"),
    dict(code="YD", slug="remote-end", name="远端降压电源", en="Remote Step-Down Units",
         img="b/yd-mid-1",
         desc="接收 280–800 V 宽输入直流，隔离降压到 12/24/48/110/220 V，供摄像机、RRU、交换机与照明",
         desc_en="280–800 V wide input, isolated step-down to 12/24/48/110/220 V for cameras, RRUs, switches and lighting"),
    dict(code="YS", slug="booster", name="远端升压器", en="Remote Boosters",
         img="b/ys-mid-1",
         desc="用于 10 km 以上或线径不足的链路，在电缆中段再抬升一档电压，降低线路电流与压降",
         desc_en="Mid-point voltage boost for runs beyond 10 km or undersized cable, cutting line current and drop"),
    dict(code="SD", slug="tunnel", name="隧道远供成套系统", en="Tunnel Remote-Supply Systems",
         img="b/sd-mid-1",
         desc="局端柜 + 远端箱 + 电缆接头与接地组件成套交付，按隧道分区与照明/监控回路配置",
         desc_en="Local-end cabinet, remote boxes, joints and earthing kit delivered as one system, configured per tunnel zone"),
    dict(code="JZ", slug="base-station", name="基站远供系统", en="Base-Station Remote Supply",
         img="b/jz-mid-1",
         desc="利用光缆铜线或市话电缆为 5G/4G 拉远站供电，替代新报装市电，解决山区与海岛取电难题",
         desc_en="Feeds 5G/4G remote sites over copper pairs in existing cable, replacing a new utility connection"),
    dict(code="JK", slug="cctv", name="监控远供系统", en="CCTV Remote Supply",
         img="b/jk-mid-1",
         desc="一台局端带多路远端，沿监控杆串联供电，省去每根立杆单独报装电表",
         desc_en="One local end feeding many remote units along the pole line, avoiding a meter at every pole"),
    dict(code="FL", slug="protection", name="远供防雷与监测单元", en="Surge & Monitoring Units",
         img="b/fl-mid-1",
         desc="三级 SPD + 电压/电流/绝缘采样，串联在远供回路中，支持故障区段定位与远程告警",
         desc_en="Three-stage SPD with voltage, current and insulation sampling, for fault-section location and remote alarms"),
]
CAT_BY_CODE = {c["code"]: c for c in CATS}

NEWSCATS = [
    dict(slug="case", name="应用案例", en="Case Studies"),
    dict(slug="guide", name="选型指南", en="Selection Guides"),
    dict(slug="qa", name="技术问答", en="Technical Q&amp;A"),
    dict(slug="maint", name="故障与维护", en="Fault &amp; Maintenance"),
    dict(slug="process", name="工程与验收", en="Engineering &amp; Acceptance"),
    dict(slug="buying", name="采购参考", en="Buying Guides"),
]
NCAT_BY = {c["slug"]: c for c in NEWSCATS}

IMG_N = 3


def tier_of(p_kw):
    if p_kw <= 1:
        return "small"
    if p_kw <= 5:
        return "mid"
    if p_kw <= 15:
        return "high"
    return "max"


def pimg(p):
    code = p["series"]["code"].lower()
    tier = tier_of(p["p"])
    s = CP.SERIES
    ser = next(x for x in s if x["code"] == p["series"]["code"])
    vi = ser["volt"].index(p["v"]) if p["v"] in ser["volt"] else 0
    pi = ser["pow"].index(p["p"]) if p["p"] in ser["pow"] else 0
    k = (vi + pi) % IMG_N + 1
    return f"{code}-{tier}-{k}"


def vclass_groups(code):
    """三级分类（按电压等级）：返回 [(slug, name, name_en, lo, hi)]"""
    ser = next(x for x in CP.SERIES if x["code"] == code)
    volts = sorted(ser["volt"])
    if code == "YD":
        groups = [("v12-48", "末端 12–48 V", "12–48 V end DC", 12, 48),
                  ("v110-220", "末端 110–220 V", "110–220 V end DC", 110, 220)]
        return groups
    low = [v for v in volts if v <= 400]
    mid = [v for v in volts if 400 < v <= 600]
    high = [v for v in volts if v > 600]
    out = []
    if low:
        out.append((f"v{min(low)}-{max(low)}", f"低压远供（{min(low)}–{max(low)} V）",
                    f"Low-voltage link ({min(low)}–{max(low)} V)", min(low), max(low)))
    if mid:
        out.append((f"v{min(mid)}-{max(mid)}", f"中压远供（{min(mid)}–{max(mid)} V）",
                    f"Medium-voltage link ({min(mid)}–{max(mid)} V)", min(mid), max(mid)))
    if high:
        out.append((f"v{min(high)}-{max(high)}", f"高压远供（{min(high)}–{max(high)} V）",
                    f"High-voltage link ({min(high)}–{max(high)} V)", min(high), max(high)))
    return out


def site_url(site, lang="zh"):
    if lang == "en":
        return f"https://{site['sub']}.nhpwr.com/en"
    return f"https://{site['sub']}.nhpwr.com"


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _draft_date(idx, published):
    """按每天 10 篇的节奏回推发布日期，让已发布草稿形成时间序列。"""
    back = max(0, (published - 1 - idx) // 10)
    return (TODAY - datetime.timedelta(days=back)).strftime("%Y-%m-%d")


def news_date(i):
    return TODAY - datetime.timedelta(days=int(i * 0.42))


class Builder:
    def __init__(self, sub, lang="zh"):
        self.site = get_site(sub)
        self.sub = sub
        self.lang = lang
        self.zh = lang == "zh"
        self.base = "" if self.zh else "/en"
        _base = SITE_ROOT or os.path.join(ROOT, "sites", sub)
        self.out = _base if self.zh else os.path.join(_base, "en")
        self.root_out = _base
        self.env = Environment(loader=FileSystemLoader(TPL), autoescape=select_autoescape(["html"]),
                               trim_blocks=True, lstrip_blocks=True)
        self.css = open(os.path.join(ASSETS, "style.css")).read()
        CN.set_lang(lang)
        self.products = CP.build_products(self.site)
        self.plan = CN.build_news_plan()
        if DAILY:
            self.plan = self.plan + self.daily_items()
        self.draft_items = self.load_drafts()
        if self.draft_items:
            self.plan = self.plan + self.draft_items
        if not self.zh:
            for it in self.plan:
                it["focus"] = CN.SUBS_EN.get(it["focus"]) or CN.TOPICS_EN.get(it["focus"], it["focus"])
                it["view"] = CN.SCALES_EN_MAP.get(it.get("view", ""), it.get("view", ""))
        self.urls = []
        self.new_urls = []
        self.pages = 0
        self.bytes = 0
        self.cards = None

    # ---------------- drafts ----------------
    def load_drafts(self):
        """按 _build/drafts/state.json 的已发布条数，把草稿队列前 N 条转成正式页。"""
        try:
            n = CDF.read_state(ROOT).get(self.lang, 0)
        except Exception:
            n = 0
        if not n:
            return []
        q = CDF.read_queue(ROOT, self.lang)
        if not q:
            return []
        pmap = {p["model"]: p for p in self.products}
        out = []
        cap = min(n, len(q))
        for e in q[:cap]:
            p = pmap.get(e["m"])
            if not p:
                continue
            r = CDF.render(e, p, self.lang)
            r["date"] = _draft_date(e["i"], cap)
            out.append(dict(cat="guide", ind=CN.SCEN[0], focus=r["title"], var="", view="",
                            mult=1.0, sub_i=0, draft=True, rec=r))
        return out

    # ---------------- helpers ----------------
    def daily_items(self):
        out = []
        cats = ["guide", "qa", "maint", "process", "buying"]
        for k in range(DAILY_N):
            sc = CN.SCEN[k % len(CN.SCEN)]
            cat = cats[k % len(cats)]
            pool = CN.TOPICS.get(cat) or ["链路压降核算"]
            focus = pool[(TODAY.timetuple().tm_yday + k) % len(pool)]
            out.append(dict(cat=cat, ind=sc, focus=focus, var=f"（{TODAY.isoformat()} 更新）",
                            var_i=90 + k, view="当日更新", mult=1.0, sub_i=k % 5, daily=True))
        return out

    def _prefix_links(self, html):
        def rep(m):
            q, path = m.group(1), m.group(2)
            if path.startswith(("/en", "//")):
                return m.group(0)
            return "=" + q + "/en" + path
        return re.sub(r'=(["\'])(/[^"\']*)', rep, html)

    def stat(self):
        return dict(
            updated=TODAY.strftime("%Y-%m-%d"), pages="@@PAGES@@", sitemap_files=3,
            sitemap_date=TODAY.strftime("%Y-%m-%d"), schema_types=7,
            indexnow=TODAY.strftime("%Y-%m-%d %H:%M"),
            llms="已发布" if self.zh else "published",
            content_date=TODAY.strftime("%Y-%m-%d"),
            products=f"{len(self.products):,}", news=f"{len(self.plan):,}",
            rss=("已启用" if self.zh else "enabled"),
        )

    def cat_count(self, c):
        return sum(1 for p in self.products if p["series"]["code"] == c["code"])

    def nav_cats(self):
        return [dict(slug=c["slug"], name=c["name"] if self.zh else c["en"]) for c in CATS]

    def cats_ctx(self):
        return [dict(slug=c["slug"], name=c["name"] if self.zh else c["en"],
                     desc=c["desc"] if self.zh else c["desc_en"], img=c["img"],
                     count=self.cat_count(c)) for c in CATS]

    def render(self, tpl, path, **ctx):
        base_ctx = dict(
            site=self.site, co=COMPANY, base=self.base, site_url=site_url(self.site, self.lang),
            lang=self.lang, css=self.css, nav_cats=self.nav_cats(), cats=self.cats_ctx(),
            news_cats=[dict(slug=c["slug"], name=c["name"] if self.zh else c["en"],
                            count=len(self.by_cat.get(c["slug"], []))) for c in NEWSCATS],
            year=TODAY.year, stat=self.stat(), keywords="",
            cur_path=("/" + path.lstrip("/")).replace("index.html", ""),
        )
        base_ctx.update(ctx)
        rel = "/" + path.lstrip("/")
        if rel.endswith("index.html"):
            rel = rel[: -len("index.html")]
        if rel.startswith("/en/"):
            rel = rel[3:]
        if not base_ctx.get("alt_zh"):
            base_ctx["alt_zh"] = site_url(self.site, "zh") + rel
        if not base_ctx.get("alt_en"):
            base_ctx["alt_en"] = site_url(self.site, "en") + rel
        html = self.env.get_template(tpl).render(**base_ctx)
        if not self.zh:
            html = self._prefix_links(html)
        html = self._minify(html)
        full = os.path.join(self.out, path.lstrip("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(html)
        self.pages += 1
        self.bytes += len(html.encode())
        return html

    @staticmethod
    def _minify(html):
        html = re.sub(r"<!--(?!\[if).*?-->", "", html, flags=re.S)
        html = re.sub(r"\n[ \t]+", "\n", html)
        html = re.sub(r"\n{2,}", "\n", html)
        return re.sub(r">\n<", "><", html)

    def add_url(self, loc, lastmod=None, pri=0.6, changefreq="weekly"):
        self.urls.append((loc, lastmod or TODAY.strftime("%Y-%m-%d"), pri, changefreq))

    def render_raw(self, rel, html):
        path = os.path.join(self.out, rel.lstrip("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        self.pages += 1
        self.bytes += len(html.encode())

    # ---------------- cards ----------------
    def product_card(self, p):
        c = CAT_BY_CODE[p["series"]["code"]]
        sid = pimg(p)
        return dict(model=p["model"], url=f"/products/{c['slug']}/{self.pslug(p)}/", img=f"p/{sid}",
                    img_ban=f"b/{sid}", series_name=(c["name"] if self.zh else c["en"]),
                    title_short=(f"{p['p']}kW/{p['v']}V {c['name']}" if self.zh
                                 else f"{p['p']} kW / {p['v']} V {c['en']}"),
                    p=p["p"], v=p["v"], i=p["i"],
                    cooling=(p["cooling"] if self.zh else CP.cooling_en(p["cooling"])))

    @staticmethod
    def pslug(p):
        return p["slug"].replace(".html", "").replace(".", "-")

    def news_card(self, it, i):
        if it.get("draft"):
            r = it["rec"]
            return dict(title=r["title"], url=f"/news/guide/{r['slug']}/",
                        cat_name=("技术文章" if self.zh else "Technical"),
                        cat_slug="guide", date=r["date"], excerpt=r["excerpt"],
                        read=max(4, len(r["excerpt"]) // 70))
        exc = CN.excerpt_of(it["ind"], it, i)
        title = CN.make_title(it, i)
        d = news_date(i)
        if it.get("daily"):
            d = TODAY
        cat = NCAT_BY[it["cat"]]
        slug = CN.slugify(it, i).replace(".html", "")
        if it.get("daily"):
            slug = f"{it['cat']}-daily-{TODAY.isoformat()}-{i - (len(self.plan) - DAILY_N)}"
        return dict(title=title, url=f"/news/{it['cat']}/{slug}/",
                    cat_name=(cat["name"] if self.zh else cat["en"]), cat_slug=it["cat"],
                    date=d.strftime("%Y-%m-%d"), excerpt=exc,
                    read=max(4, len(exc) // 70))

    def _index_plan(self):
        if self.cards:
            return
        self.by_cat, self.by_ind, self.by_ind_cat = {}, {}, {}
        self.cards = []
        # 先补算数据，保证标题里的距离/容量存在
        for it in self.plan:
            if not it.get("draft"):
                CN.excerpt_of(it["ind"], it, len(self.cards))
        for i, it in enumerate(self.plan):
            card = self.news_card(it, i)
            self.cards.append(card)
            self.by_cat.setdefault(it["cat"], []).append(i)
            self.by_ind.setdefault(it["ind"]["key"], []).append(i)
            self.by_ind_cat.setdefault((it["ind"]["key"], it["cat"]), []).append(i)

    # ---------------- build ----------------
    def build(self):
        # 若 ASSETS 位于输出目录内部（CI 里 NH_OUT=仓库根、NH_ASSETS=仓库根/assets），
        # 清空输出目录会连资源一起删掉，先把资源快照到临时目录再复制。
        _assets = ASSETS
        _snap = None
        try:
            if os.path.abspath(_assets).startswith(os.path.abspath(self.out) + os.sep):
                _snap = tempfile.mkdtemp(prefix="nh_assets_")
                shutil.copytree(_assets, os.path.join(_snap, "assets"),
                                ignore=shutil.ignore_patterns("cut", "*.jpg"))
                _assets = os.path.join(_snap, "assets")
        except Exception as e:
            print("assets snapshot failed:", e)
        if not self.zh:
            if os.path.exists(self.out):
                shutil.rmtree(self.out)
            os.makedirs(self.out)
            shutil.copytree(_assets, os.path.join(self.out, "assets"),
                            ignore=shutil.ignore_patterns("cut", "*.jpg"))
            return self._build_all()
        keepmap = {}
        for name in (".git", "en", "_build", ".github", "scripts"):
            src = os.path.join(self.out, name)
            if os.path.isdir(src):
                dst = self.out.rstrip("/") + f".save_{name.strip('.') or 'git'}"
                if os.path.exists(dst):
                    shutil.rmtree(dst)
                shutil.move(src, dst)
                keepmap[name] = dst
        if os.path.exists(self.out):
            shutil.rmtree(self.out)
        os.makedirs(self.out)
        for name, dst in keepmap.items():
            shutil.move(dst, os.path.join(self.out, name))
        shutil.copytree(_assets, os.path.join(self.out, "assets"),
                        ignore=shutil.ignore_patterns("cut", "*.jpg"))
        if _snap:
            shutil.rmtree(_snap, ignore_errors=True)
        return self._build_all()

    def _build_all(self):
        self._index_plan()
        self.build_home()
        self.build_product_lists()
        self.build_products()
        self.build_news()
        self.build_cases()
        self.build_static()
        self.build_seo()
        token = b"@@PAGES@@"
        val = f"{self.pages:,}".encode()
        for root, _, files in os.walk(self.out):
            for fn in files:
                if fn.endswith(".html"):
                    fp = os.path.join(root, fn)
                    data = open(fp, "rb").read()
                    if token in data:
                        open(fp, "wb").write(data.replace(token, val))
        return dict(pages=self.pages, bytes=self.bytes, urls=len(self.urls),
                    products=len(self.products), news=len(self.plan))

    def build_home(self):
        kw = self.site["title_kw"]
        title = ("_".join(kw[:3]) + " - " + COMPANY["name"]) if self.zh else \
            f"{self.site['en_head']} Manufacturer - {COMPANY['en']}"
        seen, featured = set(), []
        for p in self.products:
            key = (p["series"]["code"], tier_of(p["p"]))
            if key in seen:
                continue
            seen.add(key)
            featured.append(self.product_card(p))
            if len(featured) >= 8:
                break
        latest = [self.cards[i] for i in range(6)]
        ld = [self.ld_org(), self.ld_website()]
        apps = [dict(slug=s["key"], name=(s["name"] if self.zh else s["en"]),
                     short=(s["pains"][0] if self.zh else "Link design, cable sizing and surge protection"),
                     cd=f"{s['dist'][0]}–{s['dist'][1]} km") for s in CN.SCEN]
        self.render("home.html", "index.html",
                    title=title,
                    desc=(self.site["intro"] if self.zh else self.site["intro_en"])[:158],
                    canonical=site_url(self.site, self.lang) + "/",
                    alt_zh=site_url(self.site, "zh") + "/", alt_en="",
                    og_type="website", og_image="/assets/img/hero-hall.webp", jsonld=ld, nav_on="home",
                    hero_h1=(f"{self.site['head']}，<em>按链路核算压力降再定容量</em>" if self.zh else
                             f"{self.site['en_head']} sized by <em>line drop, not by guesswork</em>"),
                    hero_sub=((f"{self.site['intro']} 提供 {len(self.products)} 个预配置型号，"
                               "0.3–30 kW、280–800 V，逐台标注效率、防护与通信参数。") if self.zh else
                              f"{self.site['intro_en']} {len(self.products)} pre-configured models, 0.3–30 kW, 280–800 V."),
                    featured=featured, latest_news=latest, apps=apps)
        self.add_url("/", pri=1.0)

    # ---------------- product lists ----------------
    def render_list_products(self, basepath, outpath, items, banner_title, banner_sub, crumb,
                             total, intro_text, cat=None):
        per = 48
        pages = max(1, math.ceil(len(items) / per))
        for pg in range(1, pages + 1):
            chunk = items[(pg - 1) * per: pg * per]
            pager = self.pager(basepath, pg, pages)
            path = outpath if pg == 1 else outpath.replace("index.html", f"page-{pg}.html")
            can = site_url(self.site, self.lang) + (basepath if pg == 1 else f"{basepath}page-{pg}.html")
            ld = [self.ld_breadcrumb(crumb, basepath)]
            if pg == 1:
                ld.append(self.ld_collection(banner_title, basepath, chunk))
            self.render("list_products.html", path,
                        title=((f"{banner_title} - 第{pg}页 - {COMPANY['name']}" if pg > 1
                                else f"{banner_title} - {COMPANY['name']}") if self.zh
                               else (f"{banner_title} - page {pg} - {COMPANY['en']}" if pg > 1
                                     else f"{banner_title} - {COMPANY['en']}")),
                        desc=(banner_sub + (f" 共 {total} 个型号。" if self.zh else f" {total} models."))[:158],
                        canonical=can, alt_zh=site_url(self.site, "zh") + basepath, alt_en="",
                        jsonld=ld, nav_on="products", items=chunk,
                        pager=pager if pages > 1 else None, banner_title=banner_title,
                        h1=(banner_title if pg == 1 else
                            (f"{banner_title}（第 {pg} 页）" if self.zh else f"{banner_title} — page {pg}")),
                        banner_sub=banner_sub, crumb=crumb, total=total, intro_text=intro_text,
                        cat=cat, hot_news=[self.cards[i] for i in range(min(5, len(self.cards)))])
            if pg > 1:
                self.add_url(f"{basepath}page-{pg}.html", pri=0.4)

    def pager(self, basepath, cur, pages):
        def u(n):
            return basepath if n == 1 else f"{basepath}page-{n}.html"
        rng = list(range(max(1, cur - 2), min(pages, cur + 2) + 1))
        return dict(prev=(u(cur - 1) if cur > 1 else None), next=(u(cur + 1) if cur < pages else None),
                    pages=[dict(n=n, url=u(n), cur=(n == cur)) for n in rng])

    def build_product_lists(self):
        allitems = [self.product_card(p) for p in self.products]
        self.render_list_products(
            "/products/", "products/index.html", allitems,
            banner_title=("产品中心：直流远供全系列" if self.zh else "DC remote-supply product range"),
            banner_sub=((f"{len(self.products)} 个预配置型号，按产品线与电压等级排列，点击查看每台参数。") if self.zh
                        else f"{len(self.products)} pre-configured models by product line and voltage class."),
            crumb=[dict(name=("产品中心" if self.zh else "Products"), url="/products/")],
            total=len(allitems),
            intro_text=(self.site["intro"] if self.zh else self.site["intro_en"]))
        self.add_url("/products/", pri=0.9)

        for c in CATS:
            prods = [p for p in self.products if p["series"]["code"] == c["code"]]
            items = [self.product_card(p) for p in prods]
            self.render_list_products(
                f"/products/{c['slug']}/", f"products/{c['slug']}/index.html", items,
                banner_title=(f"{c['name']}（{len(items)} 个型号）" if self.zh else f"{c['en']} ({len(items)} models)"),
                banner_sub=((c["desc"] + "。按电压等级可进一步筛选。") if self.zh
                            else c["desc_en"] + ". Filter further by voltage class."),
                crumb=[dict(name=("产品中心" if self.zh else "Products"), url="/products/"),
                       dict(name=(c["name"] if self.zh else c["en"]), url=f"/products/{c['slug']}/")],
                total=len(items),
                intro_text=(c["desc"] + "。" if self.zh else c["desc_en"] + "."),
                cat=dict(slug=c["slug"], name=(c["name"] if self.zh else c["en"]),
                         en=c["en"], img=c["img"]))
            self.add_url(f"/products/{c['slug']}/", pri=0.8)

            # 三级：电压等级
            for slug, nm, nm_en, lo, hi in vclass_groups(c["code"]):
                sub = [p for p in prods if lo <= p["v"] <= hi]
                if not sub:
                    continue
                sitems = [self.product_card(p) for p in sub]
                self.render_list_products(
                    f"/products/{c['slug']}/{slug}/", f"products/{c['slug']}/{slug}/index.html", sitems,
                    banner_title=((f"{nm} · {c['name']}（{len(sitems)} 个型号）") if self.zh
                                  else f"{nm_en} · {c['en']} ({len(sitems)} models)"),
                    banner_sub=((f"{c['name']}在 {nm} 档的预配置型号，链路电流更低、可传输距离更远。") if self.zh
                                else f"Pre-configured {c['en'].lower()} in the {nm_en} class: lower link current, longer reach."),
                    crumb=[dict(name=("产品中心" if self.zh else "Products"), url="/products/"),
                           dict(name=(c["name"] if self.zh else c["en"]), url=f"/products/{c['slug']}/"),
                           dict(name=(nm if self.zh else nm_en), url=f"/products/{c['slug']}/{slug}/")],
                    total=len(sitems),
                    intro_text=((f"{nm}链路在同等功率下电流更小，压降与线损随之下降，适合长距离与细线径场景。")
                                if self.zh else
                                f"A {nm_en} link draws less current for the same power, cutting drop and loss on long or thin-cable runs."),
                    cat=dict(slug=c["slug"], name=(c["name"] if self.zh else c["en"]), en=c["en"], img=c["img"]))
                self.add_url(f"/products/{c['slug']}/{slug}/", pri=0.6)

        # 按应用分类
        apps = []
        for s in CN.SCEN:
            codes = s["series"]
            sub = [p for p in self.products if p["series"]["code"] in codes]
            items = [self.product_card(p) for p in sub]
            apps.append(dict(key=s["key"], name=(s["name"] if self.zh else s["en"]), n=len(items)))
            self.render_list_products(
                f"/products/application/{s['key']}/", f"products/application/{s['key']}/index.html", items,
                banner_title=((f"{s['name']}远供配置（{len(items)} 个型号）") if self.zh
                              else f"{s['en']} remote supply ({len(items)} models)"),
                banner_sub=((f"链路长度 {s['dist'][0]}–{s['dist'][1]} km、末端负载 {s['load'][0]}–{s['load'][1]} kW，"
                             f"链路电压 {'/'.join(str(x) for x in s['uline'])} V。" if self.zh else
                             f"Links of {s['dist'][0]}–{s['dist'][1]} km, {s['load'][0]}–{s['load'][1]} kW end load.")),
                crumb=[dict(name=("产品中心" if self.zh else "Products"), url="/products/"),
                       dict(name=("按应用分类" if self.zh else "By application"), url="/products/application/"),
                       dict(name=(s["name"] if self.zh else s["en"]), url=f"/products/application/{s['key']}/")],
                total=len(items),
                intro_text=((f"{s['name']}的典型链路长度 {s['dist'][0]}–{s['dist'][1]} km、末端负载 "
                             f"{s['load'][0]}–{s['load'][1]} kW，常用 {s['ip']} 防护、执行 {s['std']}。")
                            if self.zh else
                            f"{s['en']} links typically run {s['dist'][0]}–{s['dist'][1]} km with "
                            f"{s['load'][0]}–{s['load'][1]} kW end load."),
                cat=dict(slug="local-end", name=("局端电源发生器" if self.zh else "Local-End"),
                         en="Local-End", img="b/jg-mid-1"))
            self.add_url(f"/products/application/{s['key']}/", pri=0.6)

        # 按应用分类索引
        if self.zh:
            body = ("<h2>按应用分类</h2><p>同一条远供链路在不同场景下的差别，主要来自链路长度、末端负载分布与"
                    "环境条件。下面按场景列出对应的产品线与典型配置，可直接作为技术协议附件。</p><div class='grid-2'>"
                    + "".join(f"<a class='feat' href='/products/application/{a['key']}/'>"
                              f"<div class='n'>{a['n']} 个型号</div><h3>{a['name']}</h3>"
                              f"<p>链路与末端配置 →</p></a>" for a in apps) + "</div>")
        else:
            body = ("<h2>By application</h2><p>Link length, end-load distribution and environment decide the "
                    "configuration. The product lines below are grouped by application.</p><div class='grid-2'>"
                    + "".join(f"<a class='feat' href='/products/application/{a['key']}/'>"
                              f"<div class='n'>{a['n']} models</div><h3>{a['name']}</h3>"
                              f"<p>Link and end configuration →</p></a>" for a in apps) + "</div>")
        self.render("page.html", "products/application/index.html",
                    title=(f"按应用分类 - 远距离供电系统 - {COMPANY['name']}" if self.zh
                           else f"By application - {COMPANY['en']}"),
                    desc=(f"公路隧道、铁路隧道、地铁区间、5G 基站、高速监控、综合管廊、矿山、山区海岛、应急与光伏储能的远供配置。"
                          if self.zh else
                          "Remote supply configuration by application: tunnels, metro, 5G sites, CCTV, utility tunnels, mines, islands."),
                    canonical=site_url(self.site, self.lang) + "/products/application/",
                    alt_zh=site_url(self.site, "zh") + "/products/application/", alt_en="",
                    jsonld=[self.ld_breadcrumb([dict(name=("产品中心" if self.zh else "Products"), url="/products/"),
                                                dict(name=("按应用分类" if self.zh else "By application"),
                                                     url="/products/application/")], "/products/application/")],
                    nav_on="products",
                    banner_title=("按应用分类：把场景翻译成链路参数" if self.zh else "By application: turning a site into a link spec"),
                    banner_sub=(f"{len(apps)} 类场景，链路长度、末端负载与防护等级的对应关系。" if self.zh
                                else f"{len(apps)} application types with link length, end load and IP rating."),
                    crumb=[dict(name=("产品中心" if self.zh else "Products"), url="/products/"),
                           dict(name=("按应用分类" if self.zh else "By application"), url="/products/application/")],
                    body=body)
        self.add_url("/products/application/", pri=0.7)

    # ---------------- product detail ----------------
    def build_products(self):
        by_line = {}
        for p in self.products:
            by_line.setdefault(p["series"]["code"], []).append(p)
        cards = {k: [self.product_card(x) for x in v] for k, v in by_line.items()}
        pos = {x["model"]: i for k, v in by_line.items() for i, x in enumerate(v)}
        rel_news = [self.cards[i] for i in range(min(3, len(self.cards)))]
        design_bullets = (["局端/远端分腔布置，强弱电分槽走线", "输出铜排镀锡，接头接触电阻 ≤20 μΩ",
                           "三级 SPD 20/10/5 kA，残压 ≤1.5 kV", "电压、电流、绝缘与柜温四路采样上传"]
                          if self.zh else
                          ["Separated compartments, segregated cable routes", "Tin-plated busbar, joint ≤20 μΩ",
                           "3-stage SPD 20/10/5 kA, residual ≤1.5 kV", "Voltage, current, insulation and cabinet temperature uploaded"])
        for p in self.products:
            c = CAT_BY_CODE[p["series"]["code"]]
            cc = CP.product_content(p, self.site, COMPANY, self.lang)
            url = f"/products/{c['slug']}/{self.pslug(p)}/"
            sname = c["name"] if self.zh else c["en"]
            if self.zh:
                title = f"{p['model']} {p['p']}kW/{p['v']}V {c['name']} - 直流远供 - {COMPANY['short']}"
                desc = (f"{p['model']} {c['name']}：{p['p']} kW、{p['v']} V DC、{p['i']} A，"
                        f"{p['cooling']}，{p['cfg']['ip']}，工作温度 {p['cfg']['tmin']}～{p['cfg']['tmax']} ℃。"
                        f"附参数表、压降核算与验收指标。")
                h1 = f"{p['p']}kW/{p['v']}V {c['name']}（{p['i']}A）"
            else:
                title = f"{p['model']} {p['p']}kW/{p['v']}V {c['en']} - {COMPANY['en']}"
                desc = (f"{p['model']} {c['en']}: {p['p']} kW, {p['v']} V DC, {p['i']} A, "
                        f"{CP.cooling_en(p['cooling'])}, {p['cfg']['ip']}, {p['cfg']['tmin']} to {p['cfg']['tmax']} °C.")
                h1 = f"{p['p']} kW / {p['v']} V {c['en']} ({p['i']} A)"
            lst = cards[p["series"]["code"]]
            k0 = pos[p["model"]]
            nb = lst[k0 + 1:k0 + 10] + lst[:k0]
            ld = [self.ld_product(p, cc, url), self.ld_breadcrumb(
                [dict(name=("产品中心" if self.zh else "Products"), url="/products/"),
                 dict(name=sname, url=f"/products/{c['slug']}/"),
                 dict(name=p["model"], url=url)], url), self.ld_faq(cc["faqs"])]
            self.render("product.html", url.lstrip("/") + "index.html",
                        title=title, desc=desc, canonical=site_url(self.site, self.lang) + url,
                        alt_zh=site_url(self.site, "zh") + url, alt_en="",
                        og_type="product", og_image=f"/assets/img/b/{pimg(p)}.webp", jsonld=ld, nav_on="products",
                        p=dict(p, cat_slug=c["slug"], series_name=sname, img=f"p/{pimg(p)}",
                               cooling=(p["cooling"] if self.zh else CP.cooling_en(p["cooling"])),
                               structure=(p["structure"] if self.zh else CP.structure_en(p["structure"])),
                               img_ban=f"b/{pimg(p)}", peak=int(p["i"] * 1.2), url=url,
                               series=dict(p["series"], rise=20)),
                        h1=h1, c=cc, key_summary=cc["key_summary"],
                        design_bullets=design_bullets, related_products=nb[:3], same_series=nb[3:6],
                        related_news=rel_news)
            self.add_url(url, pri=0.7)

    # ---------------- news ----------------
    def render_news_list(self, basepath, outpath, items, banner_title, banner_sub, crumb,
                         total, layout_rows=True):
        per = 40
        pages = max(1, math.ceil(len(items) / per))
        for pg in range(1, pages + 1):
            chunk = items[(pg - 1) * per: pg * per]
            pager = self.pager(basepath, pg, pages)
            path = outpath if pg == 1 else outpath.replace("index.html", f"page-{pg}.html")
            can = site_url(self.site, self.lang) + (basepath if pg == 1 else f"{basepath}page-{pg}.html")
            self.render("list_news.html", path,
                        title=((f"{banner_title} - 第{pg}页 - {COMPANY['short']}" if pg > 1
                                else f"{banner_title} - {COMPANY['name']}") if self.zh
                               else (f"{banner_title} - page {pg} - {COMPANY['en']}" if pg > 1
                                     else f"{banner_title} - {COMPANY['en']}")),
                        desc=(banner_sub + (f" 共 {total} 篇。" if self.zh else f" {total} articles."))[:158],
                        canonical=can, alt_zh=site_url(self.site, "zh") + basepath, alt_en="",
                        jsonld=[self.ld_breadcrumb(crumb, basepath)], nav_on="news",
                        items=chunk, pager=pager if pages > 1 else None, banner_title=banner_title,
                        h1=(banner_title if pg == 1 else
                            (f"{banner_title}（第 {pg} 页）" if self.zh else f"{banner_title} — page {pg}")),
                        banner_sub=banner_sub, crumb=crumb, total=total, layout_rows=layout_rows)
            if pg > 1:
                self.add_url(f"{basepath}page-{pg}.html", pri=0.3)

    def build_news(self):
        cards = sorted(self.cards, key=lambda c: c["date"], reverse=True)
        self.render_news_list(
            "/news/", "news/index.html", cards,
            banner_title=("新闻中心：远供工程笔记与选型资料" if self.zh else "News: engineering notes and sizing data"),
            banner_sub=(f"应用案例 {len(self.by_cat.get('case', []))} 篇、技术文章 "
                        f"{len(self.plan) - len(self.by_cat.get('case', []))} 篇，按场景与栏目整理。"
                        if self.zh else
                        f"{len(self.by_cat.get('case', []))} case studies and "
                        f"{len(self.plan) - len(self.by_cat.get('case', []))} technical articles."),
            crumb=[dict(name=("新闻中心" if self.zh else "News"), url="/news/")], total=len(cards))
        self.add_url("/news/", pri=0.9)

        for c in NEWSCATS:
            idx = self.by_cat.get(c["slug"], [])
            sub = [self.cards[i] for i in idx]
            sub.sort(key=lambda x: x["date"], reverse=True)
            self.render_news_list(
                f"/news/{c['slug']}/", f"news/{c['slug']}/index.html", sub,
                banner_title=((f"{c['name']}（{len(sub)} 篇）") if self.zh else f"{c['en']} ({len(sub)})"),
                banner_sub=((f"{c['name']}：含算例、参数表与验收口径，可按场景进一步筛选。") if self.zh
                            else f"{c['en']} with worked examples, parameter tables and acceptance criteria."),
                crumb=[dict(name=("新闻中心" if self.zh else "News"), url="/news/"),
                       dict(name=(c["name"] if self.zh else c["en"]), url=f"/news/{c['slug']}/")],
                total=len(sub))
            self.add_url(f"/news/{c['slug']}/", pri=0.6)

        for i, it in enumerate(self.plan):
            if it.get("draft"):
                self.render_draft(i, it)
            else:
                self.render_article(i, it)

    def render_draft(self, i, it):
        """产品文章草稿页：正文、FAQ、相关型号均来自草稿记录。"""
        card = self.cards[i]
        r = it["rec"]
        p = next((x for x in self.products if x["model"] == r["model"]), None)
        url = card["url"]
        self.new_urls.append(url)
        related = []
        if p:
            sib = [x for x in self.products if x["series"]["code"] == p["series"]["code"]]
            sib.sort(key=lambda x: abs(x["p"] - p["p"]))
            related = [self.product_card(x) for x in sib if x["model"] != p["model"]][:4]
        same = [self.cards[j] for j in self.by_cat.get("guide", []) if j != i][:4]
        brand = self.site["head"] if self.zh else self.site["en_head"]
        title = card["title"] + " - " + brand if len(card["title"]) < 40 else card["title"]
        ld = [self.ld_article(card, it, url),
              self.ld_breadcrumb([dict(name=("新闻中心" if self.zh else "News"), url="/news/"),
                                  dict(name=card["cat_name"], url="/news/guide/"),
                                  dict(name=card["title"], url=url)], url),
              self.ld_faq(r["faqs"])]
        self.render("article.html", url.lstrip("/") + "index.html",
                    title=title, desc=card["excerpt"][:150],
                    canonical=site_url(self.site, self.lang) + url,
                    alt_zh=site_url(self.site, "zh") + url, alt_en="",
                    og_type="article", og_image="/assets/img/hall-line.webp", jsonld=ld, nav_on="news",
                    n=card, body=r["body"], faqs=r["faqs"],
                    ind_name=(p["series"]["cn"] if (p and self.zh) else (p["series"]["en"] if p else "")),
                    related_products=related, related_news=[], same_cat=same)
        self.add_url(url, lastmod=card["date"], pri=0.5)

    def render_article(self, i, it):
        card = self.cards[i]
        ind = it["ind"]
        raw = CN.article_body(it, i, self.site, {}, {})
        flat = []
        for x in raw:
            flat.extend(x if isinstance(x, (list, tuple)) else [x])
        body = "\n".join(flat)
        faqs = CN.faqs(ind, it, CN._stable(it["focus"]) % 500)
        cc = CN.calc(ind, i)
        cand = [p for p in self.products if p["series"]["code"] in ind["series"]]
        cand.sort(key=lambda p: abs(p["p"] - cc["model_kw"]))
        related = [self.product_card(p) for p in cand[:4]]
        same_ind = [self.cards[j] for j in self.by_ind_cat.get((ind["key"], it["cat"]), []) if j != i]
        other = [self.cards[j] for j in self.by_cat.get(it["cat"], []) if self.plan[j]["ind"]["key"] != ind["key"]]
        related_news = (same_ind + other)[:3]
        same = [self.cards[j] for j in self.by_cat.get(it["cat"], []) if j != i][:4]
        url = card["url"]
        if it.get("daily"):
            self.new_urls.append(url)
        brand = self.site["head"] if self.zh else self.site["en_head"]
        title = card["title"] + " - " + brand if len(card["title"]) < 40 else card["title"]
        ld = [self.ld_article(card, it, url),
              self.ld_breadcrumb([dict(name=("新闻中心" if self.zh else "News"), url="/news/"),
                                  dict(name=card["cat_name"], url=f"/news/{it['cat']}/"),
                                  dict(name=card["title"], url=url)], url),
              self.ld_faq(faqs)]
        self.render("article.html", url.lstrip("/") + "index.html",
                    title=title, desc=card["excerpt"][:150],
                    canonical=site_url(self.site, self.lang) + url,
                    alt_zh=site_url(self.site, "zh") + url, alt_en="",
                    og_type="article", og_image="/assets/img/hall-line.webp", jsonld=ld, nav_on="news",
                    n=card, body=body, faqs=faqs, ind_name=(ind["name"] if self.zh else ind["en"]),
                    related_products=related, related_news=related_news, same_cat=same)
        self.add_url(url, lastmod=card["date"], pri=0.5)

    def build_cases(self):
        case_idx = self.by_cat.get("case", [])
        cards = [self.cards[i] for i in case_idx]
        cards.sort(key=lambda c: c["date"], reverse=True)
        self.render_news_list(
            "/cases/", "cases/index.html", cards,
            banner_title=("应用案例：链路条件与配置算例" if self.zh else "Case studies: link conditions and configuration"),
            banner_sub=((f"{len(cards)} 个典型工况算例，覆盖隧道、基站、监控、管廊、矿山、海岛、应急与光伏储能。")
                        if self.zh else
                        f"{len(cards)} worked cases across tunnels, sites, CCTV, tunnels, mines and islands."),
            crumb=[dict(name=("应用案例" if self.zh else "Case Studies"), url="/cases/")], total=len(cards))
        self.add_url("/cases/", pri=0.9)

        for s in CN.SCEN:
            idx = [j for j in case_idx if self.plan[j]["ind"]["key"] == s["key"]]
            sub = [self.cards[j] for j in idx]
            sub.sort(key=lambda x: x["date"], reverse=True)
            self.render_news_list(
                f"/cases/{s['key']}/", f"cases/{s['key']}/index.html", sub,
                banner_title=((f"{s['name']}远供案例（{len(sub)} 篇）") if self.zh
                              else f"{s['en']} case studies ({len(sub)})"),
                banner_sub=((f"链路 {s['dist'][0]}–{s['dist'][1]} km、末端 {s['load'][0]}–{s['load'][1]} kW，"
                             f"执行 {s['std']}。") if self.zh else
                            f"{s['dist'][0]}–{s['dist'][1]} km links, {s['load'][0]}–{s['load'][1]} kW end load."),
                crumb=[dict(name=("应用案例" if self.zh else "Case Studies"), url="/cases/"),
                       dict(name=(s["name"] if self.zh else s["en"]), url=f"/cases/{s['key']}/")],
                total=len(sub))
            self.add_url(f"/cases/{s['key']}/", pri=0.6)

    # ---------------- static ----------------
    def build_static(self):
        co = COMPANY
        if self.zh:
            body = f"""
<h2>{co['name']}</h2>
<p>公司位于{co['addr']}，专注{self.site['cn_name']}与工业直流电源的研发、制造与系统集成。产品覆盖 0.3–30 kW、280–800 V 的局端、远端、升压与防雷监测单元，服务公路与铁路隧道、城市地铁、5G 基站拉远、高速公路监控、综合管廊、矿山、山区海岛与光伏储能配套。</p>
<p><img src="/assets/img/hall-line.webp" alt="能华机电直流远供设备产线实拍" width="1600" height="1200" style="border-radius:5px;border:1px solid #e3e9f1"></p>
<h2>我们怎么做远供</h2>
<p>远供的难点不在电源本身，而在链路：同样的功率，链路电压低一档、线径细一档，压降就成倍上升。我们按“先算压降、再定电压、后配容量”的顺序做方案，把 ΔU=2ρLI/S 的计算结果写进技术协议，交付时用实测压降复核。</p>
<ul><li>链路核算：长度、线径、末端负载与同时系数逐项列出，压降控制在 8% 以内</li>
<li>环境适配：标准、低温 -40 ℃、C5-M 防腐、高原四个配置，柜体与涂层分开选</li>
<li>保护配置：局端 20 kA、分支 10 kA、远端 5 kA 三级 SPD，等电位与独立接地</li>
<li>监测：RS485/Modbus 标准配置，无人值守站点可加 4G 上传</li></ul>
<h2>制造与质量</h2>
<p>整机在厂内完成装配、老化与带载测试：每台设备出厂前做 8 小时满载老化并留存电压、电流、温升记录；成套系统在厂内完成局端与远端的联调，现场只需按图接线与复核压降。</p>
<h2>服务方式</h2>
<p>选型阶段提供链路核算与型号建议；交付阶段提供接线图、参数表、压降核算表与调试指导；运行阶段提供备件与远程支持，常用功率模块与远端机常备库存。</p>
<h2>联系</h2>
<p>{co['addr']}<br>电话 {co['tel']}　手机/微信 {co['mobile']}<br>邮箱 {co['email']}</p>
"""
            self.render("page.html", "about/index.html",
                        title=f"公司介绍 - {co['name']}",
                        desc=f"{co['name']}：{self.site['cn_name']}研发制造能力、链路核算方法、出厂老化与质量控制，地址{co['addr']}。",
                        canonical=site_url(self.site) + "/about/", alt_zh=site_url(self.site) + "/about/", alt_en="",
                        jsonld=[self.ld_breadcrumb([dict(name="公司介绍", url="/about/")], "/about/"), self.ld_org()],
                        nav_on="about", banner_title="公司介绍：远供系统研发与制造",
                        banner_sub="局端、远端、升压与防雷监测全链条自研，按链路核算交付。",
                        crumb=[dict(name="公司介绍", url="/about/")], body=body)
        else:
            body = f"""
<h2>{co['en']}</h2>
<p>Based in Jinan, Shandong, we design and manufacture DC remote power supply systems: local-end generators, remote step-down units, boosters and surge/monitoring units from 0.3 to 30 kW at 280–800 V DC, for road and rail tunnels, metro sections, 5G remote sites, highway CCTV, utility tunnels, mines, islands and PV/storage sites.</p>
<p><img src="/assets/img/hall-line.webp" alt="Nenghua DC remote supply production line" width="1600" height="1200" style="border-radius:5px;border:1px solid #e3e9f1"></p>
<h2>How we design a link</h2>
<p>The difficulty is the link, not the converter: one voltage class lower or one cable size thinner multiplies the drop. We size in the order drop → voltage class → capacity, and the ΔU = 2ρLI/S calculation goes into the technical agreement, verified against measured drop at commissioning.</p>
<ul><li>Link calculation: length, cable, end load and diversity factor, drop held under 8%</li>
<li>Environmental options: standard, -40 °C low temperature, C5-M anti-corrosion, high altitude</li>
<li>Protection: 20 kA at the local end, 10 kA at branch points, 5 kA at remote units</li>
<li>Monitoring: RS485/Modbus as standard, optional 4G for unattended sites</li></ul>
<h2>Manufacturing and quality</h2>
<p>Every unit is assembled, burned in and load-tested in-house: 8 hours at full load with voltage, current and temperature records; systems are integrated and tested as a pair before shipment.</p>
<h2>Support</h2>
<p>Sizing sheets and link calculations at quotation, wiring diagrams and commissioning support at delivery, spares and remote support in operation.</p>
<h2>Contact</h2>
<p>{co['addr_en']}<br>Tel {co['tel']}　Mobile/WeChat {co['mobile']}<br>Email {co['email']}</p>
"""
            self.render("page.html", "about/index.html",
                        title=f"Company - {co['en']}",
                        desc=f"{co['en']}: DC remote power supply engineering, manufacturing, burn-in and quality control in Jinan, China.",
                        canonical=site_url(self.site, "en") + "/about/",
                        alt_zh=site_url(self.site, "zh") + "/about/", alt_en="",
                        jsonld=[self.ld_breadcrumb([dict(name="Company", url="/about/")], "/about/"), self.ld_org()],
                        nav_on="about", banner_title="Company: DC remote supply engineering",
                        banner_sub="Local ends, remote units, boosters and protection, designed around the link.",
                        crumb=[dict(name="Company", url="/about/")], body=body)
        self.add_url("/about/", pri=0.6)

        # contact
        if self.zh:
            body = f"""
<h2>联系方式</h2>
<div class="table-wrap"><table class="spec-table">
<tr><th>公司</th><td>{co['name']}</td></tr>
<tr><th>地址</th><td>{co['addr']}</td></tr>
<tr><th>电话</th><td>{co['tel']}</td></tr>
<tr><th>手机 / 微信</th><td>{co['mobile']}</td></tr>
<tr><th>WhatsApp</th><td>{co['whatsapp']}</td></tr>
<tr><th>邮箱</th><td>{co['email']}</td></tr>
<tr><th>工作时间</th><td>{co['hours']}</td></tr>
</table></div>
<h2>询价需要提供的信息</h2>
<ol><li>链路长度（km）与敷设方式（桥架/穿管/直埋）</li>
<li>末端负载总功率与分布（单点集中或多点分支）</li>
<li>既有电缆的线径、材质与芯数，或允许新敷线径</li>
<li>链路电压等级与末端设备电压（48 V / 24 V / 220 V）</li>
<li>现场环境：温度、防护等级、雷暴与盐雾情况</li>
<li>执行标准与验收要求（如 JTG/T D70/2-01、YD/T 1058）</li></ol>
<h2>微信扫码</h2>
<p><img src="/assets/img/wechat-qr.png" alt="微信二维码" width="180" height="180" style="border:1px solid #e3e9f1;padding:6px;background:#fff"></p>
<p>扫码添加微信，发送链路条件，工作日 30 分钟内响应。</p>
<h2>到厂路线</h2>
<p>{co['addr']}，来访请提前电话预约。</p>
"""
            self.render("page.html", "contact/index.html",
                        title=f"联系我们 - {co['name']}",
                        desc=f"{co['name']}联系方式：{co['tel']}，{co['addr']}，提供链路核算、选型与报价。",
                        canonical=site_url(self.site) + "/contact/", alt_zh=site_url(self.site) + "/contact/", alt_en="",
                        jsonld=[self.ld_breadcrumb([dict(name="联系我们", url="/contact/")], "/contact/"), self.ld_org()],
                        nav_on="contact", banner_title="联系我们 / 获取远供方案",
                        banner_sub="电话、微信、邮箱均可，提供链路条件即可获得压降核算与型号建议。",
                        crumb=[dict(name="联系我们", url="/contact/")], body=body)
        else:
            body = f"""
<h2>Contact</h2>
<div class="table-wrap"><table class="spec-table">
<tr><th>Company</th><td>{co['en']}</td></tr>
<tr><th>Address</th><td>{co['addr_en']}</td></tr>
<tr><th>Tel</th><td>{co['tel']}</td></tr>
<tr><th>Mobile / WeChat</th><td>{co['mobile']}</td></tr>
<tr><th>WhatsApp</th><td>{co['whatsapp']}</td></tr>
<tr><th>Email</th><td>{co['email']}</td></tr>
<tr><th>Hours</th><td>{co['hours_en']}</td></tr>
</table></div>
<h2>What we need to quote</h2>
<ol><li>Link length (km) and installation method</li>
<li>Total end load and its distribution</li>
<li>Existing cable size, material and cores, or the size you can install</li>
<li>Link voltage class and end-device voltage (48 V / 24 V / 220 V)</li>
<li>Site conditions: temperature, ingress protection, lightning and salt spray</li>
<li>Applicable standards and acceptance requirements</li></ol>
<h2>WeChat QR</h2>
<p><img src="/assets/img/wechat-qr.png" alt="WeChat QR" width="180" height="180" style="border:1px solid #e3e9f1;padding:6px;background:#fff"></p>
<h2>Visit</h2>
<p>{co['addr_en']} — please call ahead.</p>
"""
            self.render("page.html", "contact/index.html",
                        title=f"Contact - {co['en']}",
                        desc=f"Contact {co['en']}: tel {co['tel']}, {co['addr_en']}. Link calculation, sizing and quotations.",
                        canonical=site_url(self.site, "en") + "/contact/",
                        alt_zh=site_url(self.site, "zh") + "/contact/", alt_en="",
                        jsonld=[self.ld_breadcrumb([dict(name="Contact", url="/contact/")], "/contact/"), self.ld_org()],
                        nav_on="contact", banner_title="Contact / request a link calculation",
                        banner_sub="Send the link conditions and we return a drop calculation and model recommendation.",
                        crumb=[dict(name="Contact", url="/contact/")], body=body)
        self.add_url("/contact/", pri=0.7)

        # faq
        faqs = []
        pool = CP.FAQ_POOL if self.zh else CP.FAQ_POOL_EN
        for s in CP.SERIES:
            for q, a in pool[s["code"]][:2]:
                faqs.append(((s["cn"] + "：" + q) if self.zh else (s["en"] + ": " + q), a))
        if self.zh:
            body = "<h2>常见问题</h2><div class='faq'>" + "".join(
                f"<details><summary>{q}</summary><div class='ans'>{a}</div></details>" for q, a in faqs) + "</div>"
            body += f"<h2>没有找到答案？</h2><p>把链路条件发到 {co['email']} 或致电 {co['tel']}，工程师会给出针对性答复。</p>"
        else:
            body = "<h2>FAQ</h2><div class='faq'>" + "".join(
                f"<details><summary>{q}</summary><div class='ans'>{a}</div></details>" for q, a in faqs) + "</div>"
            body += f"<h2>Still stuck?</h2><p>Email {co['email']} or call {co['tel']}.</p>"
        self.render("page.html", "faq/index.html",
                    title=(f"常见问题 - {self.site['cn_name']} - {co['name']}" if self.zh
                           else f"FAQ - {self.site['en_head']} - {co['en']}"),
                    desc=(f"{self.site['cn_name']}常见问题：能传多远、末端电压偏低、远端机数量、防雷与绝缘监测、S/L/F/H 配置差异、能否替代市电引入。"
                          if self.zh else
                          "FAQ on reach, low terminal voltage, number of remote units, surge protection and insulation monitoring, option suffixes and utility replacement."),
                    canonical=site_url(self.site, self.lang) + "/faq/",
                    alt_zh=site_url(self.site, "zh") + "/faq/", alt_en="",
                    jsonld=[self.ld_faq(faqs[:8]), self.ld_breadcrumb([dict(name=("常见问题" if self.zh else "FAQ"), url="/faq/")], "/faq/")],
                    nav_on="faq", banner_title=("常见问题" if self.zh else "Frequently asked questions"),
                    banner_sub=("选型、替换、防雷与维护的高频问题。" if self.zh else "Selection, retrofit, protection and maintenance."),
                    crumb=[dict(name=("常见问题" if self.zh else "FAQ"), url="/faq/")], body=body)
        self.add_url("/faq/", pri=0.6)

        html404 = f"""<!DOCTYPE html><html lang="{'zh-CN' if self.zh else 'en'}"><head><meta charset="utf-8">
<title>{'页面不存在' if self.zh else 'Not found'} - {co['name']}</title>
<meta name="robots" content="noindex"><link rel="stylesheet" href="{self.base}/assets/style.css"></head>
<body><div style="min-height:70vh;display:grid;place-items:center;text-align:center;padding:40px">
<div><div style="font-size:72px;font-weight:800;color:#0a1a2f">404</div>
<p style="color:#5d7088;margin:12px 0 24px">{'页面不存在或已迁移' if self.zh else 'Page not found'}</p>
<a class="btn btn-pri" href="{self.base}/">{'返回首页' if self.zh else 'Home'}</a></div></div></body></html>"""
        open(os.path.join(self.out, "404.html"), "w", encoding="utf-8").write(html404)

    # ---------------- json-ld ----------------
    def _org_name(self):
        return COMPANY["name"] if self.zh else COMPANY["en"]

    def ld_org(self):
        return json.dumps({
            "@context": "https://schema.org", "@type": ["Organization", "LocalBusiness"],
            "name": self._org_name(),
            "alternateName": COMPANY["short"] if self.zh else "Nenghua Power",
            "url": site_url(self.site, self.lang),
            "telephone": COMPANY["tel"], "email": COMPANY["email"],
            "address": {"@type": "PostalAddress",
                        "streetAddress": COMPANY["addr"] if self.zh else COMPANY["addr_en"],
                        "addressLocality": "济南市" if self.zh else "Jinan",
                        "addressRegion": "山东省" if self.zh else "Shandong",
                        "postalCode": COMPANY["postcode"], "addressCountry": "CN"},
            "geo": {"@type": "GeoCoordinates", "latitude": COMPANY["lat"], "longitude": COMPANY["lng"]},
            "openingHours": "Mo-Sa 08:30-18:00", "priceRange": "CNY",
        }, ensure_ascii=False)

    def ld_website(self):
        return json.dumps({
            "@context": "https://schema.org", "@type": "WebSite",
            "name": (f"{self.site['cn_name']} - {COMPANY['short']}" if self.zh
                     else f"{self.site['en_head']} - {COMPANY['en']}"),
            "url": site_url(self.site, self.lang),
            "inLanguage": "zh-CN" if self.zh else "en",
        }, ensure_ascii=False)

    def ld_breadcrumb(self, crumb, path):
        items = [{"@type": "ListItem", "position": 1,
                  "name": "首页" if self.zh else "Home",
                  "item": site_url(self.site, self.lang) + "/"}]
        for i, c in enumerate(crumb, start=2):
            items.append({"@type": "ListItem", "position": i, "name": c["name"],
                          "item": site_url(self.site, self.lang) + c["url"]})
        return json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList",
                           "itemListElement": items}, ensure_ascii=False)

    def ld_collection(self, name, path, items):
        return json.dumps({
            "@context": "https://schema.org", "@type": "CollectionPage", "name": name,
            "url": site_url(self.site, self.lang) + path,
            "mainEntity": {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": site_url(self.site, self.lang) + x["url"]}
                for i, x in enumerate(items[:24])]},
        }, ensure_ascii=False)

    def ld_product(self, p, cc, url):
        props = [{"@type": "PropertyValue", "name": k, "value": v} for k, v in cc["params"][:6]]
        ser = CAT_BY_CODE[p["series"]["code"]]
        return json.dumps({
            "@context": "https://schema.org", "@type": "Product",
            "name": f"{p['model']} {ser['name'] if self.zh else ser['en']}",
            "sku": p["model"], "model": p["model"],
            "description": (f"{p['p']} kW, {p['v']} V DC, {p['i']} A"),
            "brand": {"@type": "Brand", "name": COMPANY["short"] if self.zh else "Nenghua Power"},
            "manufacturer": {"@type": "Organization", "name": self._org_name()},
            "url": site_url(self.site, self.lang) + url,
            "additionalProperty": props,
        }, ensure_ascii=False)

    def ld_article(self, card, it, url):
        return json.dumps({
            "@context": "https://schema.org", "@type": "Article",
            "headline": card["title"][:110], "description": card["excerpt"],
            "datePublished": card["date"], "dateModified": card["date"],
            "author": {"@type": "Organization", "name": self._org_name()},
            "publisher": {"@type": "Organization", "name": self._org_name()},
            "mainEntityOfPage": site_url(self.site, self.lang) + url,
            "articleSection": card["cat_name"],
            "inLanguage": "zh-CN" if self.zh else "en",
        }, ensure_ascii=False)

    def ld_faq(self, faqs):
        return json.dumps({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs[:4]],
        }, ensure_ascii=False)

    # ---------------- seo ----------------
    def build_seo(self):
        s = self.site
        base = site_url(self.site, self.lang)
        prod = [u for u in self.urls if u[0].startswith("/products/")]
        news = [u for u in self.urls if u[0].startswith("/news/")]
        page = [u for u in self.urls if not u[0].startswith(("/products/", "/news/"))]

        def sm(urls):
            rows = "".join(f"<url><loc>{base}{u[0]}</loc><lastmod>{u[1]}</lastmod>"
                           f"<changefreq>{u[3]}</changefreq><priority>{u[2]:.1f}</priority></url>" for u in urls)
            return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + rows + "</urlset>")

        os.makedirs(self.out, exist_ok=True)
        open(os.path.join(self.out, "sitemap-products.xml"), "w", encoding="utf-8").write(sm(prod))
        open(os.path.join(self.out, "sitemap-news.xml"), "w", encoding="utf-8").write(sm(news))
        open(os.path.join(self.out, "sitemap-pages.xml"), "w", encoding="utf-8").write(sm(page))
        now = TODAY.strftime("%Y-%m-%d")
        names = ["sitemap-pages", "sitemap-products", "sitemap-news"]
        if self.zh and os.path.isdir(os.path.join(self.out, "en")):
            names += [f"en/sitemap-{n}" for n in ("pages", "products", "news")]
        idx = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<sitemap><loc>{base}/{n}.xml</loc><lastmod>{now}</lastmod></sitemap>" for n in names)
               + "</sitemapindex>")
        open(os.path.join(self.out, "sitemap.xml"), "w", encoding="utf-8").write(idx)
        open(os.path.join(self.out, "robots.txt"), "w", encoding="utf-8").write(
            f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n")

        top = self.cards[:12]
        if self.zh:
            lines = [f"# {s['cn_name']} - {COMPANY['name']}", "", f"> {s['intro']}", "",
                     f"站点：{base}/　语言：zh-CN（英文版 {site_url(self.site,'en')}/）",
                     f"公司：{COMPANY['name']}，地址：{COMPANY['addr']}，电话：{COMPANY['tel']}，邮箱：{COMPANY['email']}",
                     "", "## 产品（按产品线）"]
            for c in CATS:
                lines.append(f"- {c['name']}：{base}/products/{c['slug']}/ — {c['desc']}")
            lines.append(f"- 按应用分类：{base}/products/application/")
            lines += ["", "## 应用案例"]
            for sc in CN.SCEN:
                lines.append(f"- {sc['name']}：{base}/cases/{sc['key']}/ — {sc['dist'][0]}–{sc['dist'][1]} km，"
                             f"{sc['load'][0]}–{sc['load'][1]} kW")
            lines += ["", "## 重点内容"]
            for t in top:
                lines.append(f"- {t['title']}：{base}{t['url']}")
            lines += ["", "## 说明",
                      "- 产品参数为额定条件下的保证值，电压档与防护配置可按现场调整。",
                      "- 文章中的压降与容量为工程算例，实施前请按实测线径与长度复核。",
                      f"- 引用请注明来源：{COMPANY['name']}（{base}/）。"]
        else:
            lines = [f"# {s['en_head']} - {COMPANY['en']}", "", f"> {s['intro_en']}", "",
                     f"Site: {base}/  Language: en (Chinese {site_url(self.site,'zh')}/)",
                     f"Company: {COMPANY['en']}, {COMPANY['addr_en']}, tel {COMPANY['tel']}, {COMPANY['email']}",
                     "", "## Products"]
            for c in CATS:
                lines.append(f"- {c['en']}: {base}/products/{c['slug']}/ — {c['desc_en']}")
            lines.append(f"- By application: {base}/products/application/")
            lines += ["", "## Case studies"]
            for sc in CN.SCEN:
                lines.append(f"- {sc['en']}: {base}/cases/{sc['key']}/")
            lines += ["", "## Selected notes"]
            for t in top:
                lines.append(f"- {t['title']}: {base}{t['url']}")
            lines += ["", "## Notes",
                      "- Ratings are guaranteed values; voltage class and protection options are configurable.",
                      "- Worked examples must be re-checked against measured cable data.",
                      f"- Cite as: {COMPANY['en']} ({base}/)."]
        open(os.path.join(self.out, "llms.txt"), "w", encoding="utf-8").write("\n".join(lines))

        items = "".join(
            f"<item><title>{esc(t['title'])}</title><link>{base}{t['url']}</link>"
            f"<guid>{base}{t['url']}</guid><pubDate>{t['date']}T08:00:00+08:00</pubDate>"
            f"<description>{esc(t['excerpt'])}</description></item>" for t in top)
        rss = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
               f"<title>{esc(s['cn_name'] if self.zh else s['en_head'])}</title><link>{base}/</link>"
               f"<description>{esc(s['intro'] if self.zh else s['intro_en'])}</description>"
               f"<language>{'zh-CN' if self.zh else 'en'}</language>{items}</channel></rss>")
        open(os.path.join(self.out, "rss.xml"), "w", encoding="utf-8").write(rss)

        if self.zh:
            PUB.write_scaffold(self.out, self.site, len(self.products))
            open(os.path.join(self.out, "CNAME"), "w", encoding="utf-8").write(f"{s['sub']}.nhpwr.com\n")
            open(os.path.join(self.out, ".nojekyll"), "w", encoding="utf-8").write("")
            for _vf in ("BingSiteAuth.xml", "baidu_verify_codeva-2cpeRtm2W2.html"):
                _p = os.path.join(os.path.dirname(os.path.abspath(__file__)), _vf)
                if os.path.exists(_p):
                    open(os.path.join(self.out, _vf), "w", encoding="utf-8").write(open(_p, encoding="utf-8").read())
            _bing = os.path.join(os.path.dirname(os.path.abspath(__file__)), "BingSiteAuth.xml")
            if os.path.exists(_bing):
                open(os.path.join(self.out, "BingSiteAuth.xml"), "w", encoding="utf-8").write(
                    open(_bing, encoding="utf-8").read())
        with open(os.path.join(self.root_out, f"new-urls-{self.lang}.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(site_url(self.site, self.lang) + u for u in self.new_urls) + "\n")


def main():
    lang = "zh"
    if "--lang" in sys.argv:
        lang = sys.argv[sys.argv.index("--lang") + 1]
    b = Builder(SUB, lang)
    r = b.build()
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
