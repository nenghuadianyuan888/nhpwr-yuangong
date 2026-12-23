# -*- coding: utf-8 -*-
"""产品文章草稿引擎（远距离供电 / 直流远供）。

职业分工：
- 队列文件 _build/drafts/queue-{zh,en}.jsonl：每行 {i, m(型号), a(archetype)}，共 3000 条/语言
- 状态文件 _build/drafts/state.json：{"zh": 已发布条数, "en": 已发布条数}
- 构建时只渲染“已发布条数”之前的条目；其余仍在草稿箱，不进 sitemap、不被推送。

archetype：
  select —— 选型指南（功率/电压/配置怎么定）
  calc   —— 压降与线径核算（真实公式，含三档线径对照表）
  fault  —— 现场故障排查（末端电压低、过流、高温降额）
"""
import json
import os

RHO = 0.0175          # 铜电阻率 Ω·mm²/m
DROP_MAX = 0.07       # 允许压降 7%
GAUGES = [4, 6, 10]   # mm²

SLUG_BY_CODE = {"JG": "local-end", "YD": "remote-end", "YS": "booster", "SD": "tunnel",
                "JZ": "base-station", "JK": "cctv", "FL": "protection"}
INPUT_CN = {"JG": "AC 220/380 V，三相或单相", "YD": "280–800 V DC 宽输入", "YS": "280–800 V DC 输入",
            "SD": "AC 380 V 三相", "JZ": "AC 220 V 单相 / 光缆铜线", "JK": "AC 220 V 单相",
            "FL": "串联于远供回路"}
INPUT_EN = {"JG": "AC 220/380 V, single or three phase", "YD": "280–800 V DC wide input", "YS": "280–800 V DC input",
            "SD": "AC 380 V three phase", "JZ": "AC 220 V single phase / copper pair", "JK": "AC 220 V single phase",
            "FL": "series in the loop"}

ARCH = ["select", "calc", "fault"]
ARCH_CN = {"select": "选型指南", "calc": "压降核算", "fault": "故障排查"}
ARCH_EN = {"select": "Selection Guide", "calc": "Voltage-Drop Check", "fault": "Field Troubleshooting"}


# ------------------------------------------------------------------ 工具
def _i(p, v):
    """额定电流（A），按 94% 效率折算。"""
    return round(p * 1000 / v / 0.94, 2)


def _max_km(v, i, s, drop=DROP_MAX):
    """给定电压/电流/线径，压降不超过 drop 时的最大链路长度（km）。"""
    r_per_km = 2 * RHO * 1000 / s
    return round(v * drop / i / r_per_km, 1)


def _drop_pct(v, i, s, km):
    r = 2 * RHO * km * 1000 / s
    return round(i * r / v * 100, 1)


def _fmt(x):
    if isinstance(x, float):
        return f"{x:g}"
    return str(x)


TARGET_KM = {"JG": 5.0, "YD": 4.0, "YS": 8.0, "SD": 3.0, "JZ": 6.0, "JK": 2.0, "FL": 3.0}


def _pick_km(v, i, code="JG"):
    """链路长度：取该场景典型长度，但不超过 2×6 mm² 压降 7% 可达距离的 90%。

    低功率小电压型号（如 1 kW/280 V）真实只能带短链路，这里如实收短并取整到 0.1 km。
    """
    reach = _max_km(v, i, 6) * 0.9
    km = min(TARGET_KM.get(code, 4.0), reach)
    km = round(max(0.2, km), 1)
    return min(20.0, km)


def _short_link(v, i, code="JG"):
    """本型号是否属于“只能带短链路”，用于正文如实说明。"""
    return _max_km(v, i, 6) < TARGET_KM.get(code, 4.0) * 0.6


SCENE_BY_CODE = {
    "JG": ("公路隧道与基站拉远的局端侧", "road tunnel and site-remote local end"),
    "YD": ("隧道洞身与监控立杆的末端负载", "tunnel body and CCTV pole loads"),
    "YS": ("10 km 以上干线或线径不足的既有电缆", "trunks beyond 10 km or undersized existing cable"),
    "SD": ("隧道分区成套交付", "tunnel section turnkey delivery"),
    "JZ": ("山区与海岛 5G 拉远站", "mountain and island 5G remote sites"),
    "JK": ("高速公路与管廊监控杆", "highway and utility-tunnel CCTV poles"),
    "FL": ("雷暴高发区与沿海盐雾站点", "high-lightning and coastal salt-spray sites"),
}

CFG_CN = {"S": "标准型（−25…+55 ℃、IP54）", "L": "低温型（−40 ℃ 起动、防凝露加热）",
          "F": "防腐型（C5-M 涂层、盐雾 720 h）", "H": "高原型（3000 m 降额曲线）",
          "D": "双路热备型（主备自动切换）"}
CFG_EN = {"S": "standard (-25 to +55 °C, IP54)", "L": "low temperature (-40 °C start, anti-condensation heater)",
          "F": "anti-corrosion (C5-M coating, 720 h salt spray)", "H": "high altitude (derating above 3000 m)",
          "D": "dual redundant (automatic changeover)"}


# ------------------------------------------------------------------ 队列
def build_queue(site, products, lang="zh"):
    """1000 型号 × 3 archetype = 3000 条草稿队列。"""
    q = []
    for p in products:
        for a in ARCH:
            q.append(dict(i=len(q), m=p["model"], a=a))
    return q


def draft_dir(root):
    return os.path.join(root, "_build", "drafts")


def queue_path(root, lang):
    return os.path.join(draft_dir(root), f"queue-{lang}.jsonl")


def state_path(root):
    return os.path.join(draft_dir(root), "state.json")


def read_state(root):
    try:
        with open(state_path(root), encoding="utf-8") as f:
            st = json.load(f)
    except Exception:
        st = {}
    return {"zh": int(st.get("zh", 0)), "en": int(st.get("en", 0))}


def write_state(root, st):
    os.makedirs(draft_dir(root), exist_ok=True)
    with open(state_path(root), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


def read_queue(root, lang):
    fp = queue_path(root, lang)
    if not os.path.isfile(fp):
        return []
    out = []
    with open(fp, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


# ------------------------------------------------------------------ 渲染
def _params(p, lang):
    s = p["series"]
    cfg = p.get("cfg", {}) or {}
    zh = lang == "zh"
    L = (lambda a, b: a if zh else b)
    rows = [
        (L("型号", "Model"), p["model"]),
        (L("产品线", "Product line"), s["cn"] if zh else s["en"]),
        (L("额定功率", "Rated power"), f"{_fmt(p['p'])} kW"),
        (L("输出电压", "Output voltage"), f"{p['v']} V DC"),
        (L("额定电流", "Rated current"), f"{_fmt(p['i'])} A"),
        (L("输入", "Input"), INPUT_CN.get(s["code"], "AC 220/380 V") if zh else INPUT_EN.get(s["code"], "AC 220/380 V")),
        (L("冷却", "Cooling"), p["cooling"] if zh else "forced air"),
        (L("防护", "Ingress"), cfg.get("ip", "IP54")),
        (L("配置", "Option"), cfg.get("cn", "标准型") if zh else cfg.get("en", "standard")),
    ]
    return rows


def _table(rows, lang):
    h = ("项目", "取值") if lang == "zh" else ("Item", "Value")
    body = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
    return (f'<div class="table-wrap"><table class="spec-table"><thead><tr>'
            f'<th>{h[0]}</th><th>{h[1]}</th></tr></thead><tbody>{body}</tbody></table></div>')


def _table3(rows, heads, lang):
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    th = "".join(f"<th>{h}</th>" for h in heads)
    return (f'<div class="table-wrap"><table class="spec-table"><thead><tr>{th}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def _slug(entry, lang):
    return f"{entry['a']}-{entry['m'].lower().replace('.', '-')}"


def _title(entry, p, lang):
    s = p["series"]
    name = s["cn"] if lang == "zh" else s["en"]
    v, i, pw = p["v"], p["i"], _fmt(p["p"])
    if entry["a"] == "select":
        return (f"{p['model']} 选型：{pw} kW / {v} V {name}的功率、电压与配置怎么定" if lang == "zh"
                else f"{p['model']} selection: sizing a {pw} kW / {v} V {name.lower()}")
    if entry["a"] == "calc":
        km = _pick_km(v, i, p['series']['code'])
        return (f"{p['model']} 压降核算：{km} km 链路、{_fmt(i)} A 电流下 4/6/10 mm² 电缆分别怎么选" if lang == "zh"
                else f"{p['model']} voltage-drop check: {km} km link at {_fmt(i)} A on 4/6/10 mm² cable")
    return (f"{p['model']} 现场故障排查：末端电压偏低、过流保护与高温降额的判定顺序" if lang == "zh"
            else f"{p['model']} troubleshooting: low end voltage, over-current trips and thermal derating")


def _excerpt(entry, p, lang):
    s = p["series"]
    km = _pick_km(p["v"], p["i"], p["series"]["code"])
    if lang == "zh":
        if entry["a"] == "select":
            return (f"{p['model']} 是 {_fmt(p['p'])} kW / {p['v']} V 的{s['cn']}，额定 {_fmt(p['i'])} A。"
                    f"按“末端功率÷0.92×1.2”定容量、按链路长度定电压档、按环境定 S/L/F/H 配置，附参数表与订货清单。")
        if entry["a"] == "calc":
            return (f"以 {p['model']} 为例，{km} km 链路、{_fmt(p['i'])} A 电流，2×4 mm² 压降 "
                    f"{_drop_pct(p['v'], p['i'], 4, km)}%、2×6 mm² {_drop_pct(p['v'], p['i'], 6, km)}%、"
                    f"2×10 mm² {_drop_pct(p['v'], p['i'], 10, km)}%，给出达标线径与可传距离上限。")
        return (f"{p['model']} 现场三类高频现象：末端电压偏低、过流保护动作、夏季高温降额。"
                f"按“先量压降、再查接头、后看散热”的顺序判定，附判据表与备件建议。")
    if entry["a"] == "select":
        return (f"{p['model']} is a {_fmt(p['p'])} kW / {p['v']} V {s['en'].lower()} rated {_fmt(p['i'])} A. "
                f"Size by end load / 0.92 x 1.2, set the voltage class by link length, then choose S/L/F/H.")
    if entry["a"] == "calc":
        return (f"For {p['model']} on a {km} km link at {_fmt(p['i'])} A the drop is "
                f"{_drop_pct(p['v'], p['i'], 4, km)}% on 2x4 mm², {_drop_pct(p['v'], p['i'], 6, km)}% on 2x6 mm² and "
                f"{_drop_pct(p['v'], p['i'], 10, km)}% on 2x10 mm², with the compliant gauge and reach limit.")
    return (f"Three recurring field symptoms on the {p['model']}: low end voltage, over-current trips and summer "
            f"thermal derating, with a check order, decision table and spare-parts advice.")


def _body(entry, p, lang, base):
    s = p["series"]
    name = s["cn"] if lang == "zh" else s["en"]
    v, i, pw = p["v"], p["i"], _fmt(p["p"])
    scene_cn, scene_en = SCENE_BY_CODE.get(s["code"], ("远供链路", "remote-supply link"))
    km = _pick_km(v, i, s["code"])
    max6 = _max_km(v, i, 6)
    cat_url = f"/products/{SLUG_BY_CODE.get(s['code'], 'local-end')}/"
    prod_url = f"/products/{SLUG_BY_CODE.get(s['code'], 'local-end')}/{p['slug'].replace('.html', '')}/"
    d4, d6, d10 = _drop_pct(v, i, 4, km), _drop_pct(v, i, 6, km), _drop_pct(v, i, 10, km)

    if lang == "zh":
        head = f"<p>{p['model']} 属于{name}，额定 {pw} kW、{v} V 直流、{_fmt(i)} A，典型用于{scene_cn}。"
        if entry["a"] == "select":
            return "\n".join([
                head + "本篇把型号参数、链路条件和配置选项放在一张表里，给出可直接写进技术协议的选型结论。</p>",
                "<h2>型号参数</h2>", _table(_params(p, lang), lang),
                "<h2>第一步：按末端功率定容量</h2>",
                f"<p>末端负载先乘同时系数（一般 0.85–0.9），再留 20% 余量：P<sub>局端</sub> = P<sub>末端</sub> ÷ 0.92 × 1.2。"
                f"反算这台 {p['model']}：可带末端约 {round(p['p'] * 0.92 / 1.2, 2)} kW，"
                f"按 0.3 kW 一台远端机、同时系数 0.8 计，约 {int(p['p'] * 0.92 / 0.3 * 0.8)} 台。</p>",
                "<h2>第二步：按链路长度定电压档</h2>",
                f"<p>同样 {_fmt(i)} A 的电流，{v} V 链路在 2×6 mm² 铜缆上压降 7% 的可达距离约 {max6} km。"
                f"若实测长度明显超过这个数，应升到更高电压档，而不是加粗电缆——线径每加一档成本上升快，电压升一档电流直接下降。</p>",
                "<h2>第三步：按环境定配置</h2>",
                "<ul><li>洞口、海边、化工厂区：选 F（C5-M 涂层，盐雾 720 h）</li>"
                "<li>北方隧道、高原站点：选 L（−40 ℃ 起动）或 H（3000 m 以上按降额曲线）</li>"
                "<li>不可断电的监控主干：选 D（双路热备，主备自动切换）</li></ul>",
                "<h2>与相邻型号的差别</h2>",
                f"<p>同电压档下，功率每上一档，可带远端机数量线性增加，但电缆截面要按额定电流重新核；"
                f"同功率下，电压每上一档，同样线径的可达距离约增加 {(800 / 280 - 1) * 100:.0f}% 量级。"
                f"具体对照见 <a href=\"{cat_url}\">{name}全部型号</a>。</p>",
                "<h2>订货与验收清单</h2>",
                "<ol><li>技术协议里写清：链路长度、线径与材质、末端功率、同时系数、允许压降</li>"
                "<li>随货资料：出厂满载老化 8 h 记录、参数表、接线图、SPD 规格</li>"
                "<li>到货验收：绝缘电阻（≥10 MΩ/500 V）、空载与满载输出电压、保护动作值</li></ol>",
                f"<p>型号详情与图纸见 <a href=\"{prod_url}\">{p['model']} 产品页</a>。</p>",
            ])
        if entry["a"] == "calc":
            rows = [("链路长度 Link", f"{km} km"),
                    ("额定电流 Current", f"{_fmt(i)} A"),
                    ("链路电压 Voltage", f"{v} V DC"),
                    ("允许压降 Allowable", "7%（部分项目 8%）")]
            gauge_rows = [(f"2×{g} mm²", f"{_drop_pct(v, i, g, km)}%",
                           f"{_max_km(v, i, g)} km")
                          for g in GAUGES]
            return "\n".join([
                head + "本篇按 ΔU = 2ρLI/S 逐档核算，给出这条链路该用多粗的线。</p>",
                "<h2>核算模型</h2>",
                "<p>双线回路的线路电阻 R = 2ρL/S（ρ = 0.0175 Ω·mm²/m 取铜），压降率 = I·R / U × 100%。"
                "把长度换成 m、截面换成 mm²，直接代数即可；温度按 70 ℃ 运行时电阻再乘 1.2 更保守。</p>",
                "<h2>本链路参数</h2>", _table(rows, lang),
                "<h2>三档线径对照</h2>",
                _table3(gauge_rows, ("线径 Gauge", "压降 Drop", "压降 7% 可达距离 Reach"), lang),
                "<h2>结论</h2>",
                f"<p>{km} km 链路在 {_fmt(i)} A 下：2×4 mm² 压降 {d4}%"
                f"{'，已超标' if d4 > 7 else '，勉强可用'}；2×6 mm² 为 {d6}%"
                f"{'，满足 7% 要求' if d6 <= 7 else '，仍超标'}；2×10 mm² 为 {d10}%。"
                f"若现场只能用 2×4 mm²，则 {p['model']} 的有效输送距离应压到 "
                f"{_max_km(v, i, 4)} km 以内，或在链路中段加一台升压器。</p>",
                (f"<p>需要说明的是：{p['model']} 属 {v} V / {pw} kW 档，经济输送距离本身就在 1 km 量级，"
                 f"这是电压与功率决定的上限，不是产品缺陷。若项目链路明显更长，应按“先升电压、再谈线径”的原则"
                 f"改选 500–800 V 机型，或在链路中段串入升压器。</p>"
                 if _short_link(v, i, s["code"]) else
                 f"<p>{p['model']} 的 {v} V 档在 2×6 mm² 上可覆盖 {_max_km(v, i, 6)} km，"
                 f"本链路 {km} km 仍有余量，按上表选线即可。</p>"),
                "<h2>施工复核</h2>",
                "<ol><li>接头压接后用微欧计测接触电阻，单点 ≤20 μΩ</li>"
                "<li>送电后实测首末端电压差，与计算结果偏差超过 15% 要查接头与线径是否与设计一致</li>"
                "<li>满载运行 1 h 后测电缆表皮温度，超过 60 ℃ 说明截面偏小</li></ol>",
                f"<p>相关型号参数见 <a href=\"{prod_url}\">{p['model']}</a>。</p>",
            ])
        sym_rows = [("末端电压偏低（负载一投就掉）", "先算压降，再查接头氧化与线径是否与设计一致", "实测压降 > 设计值 1.5 倍即判链路问题"),
                    ("过流保护频繁动作", "查负载启动冲击与远端机数量是否超出容量", "启动电流 > 1.5 倍额定且持续 2 s 以上需加软启动"),
                    ("夏季高温降额", "查柜内温度与风道是否堵塞", "柜内 > 55 ℃ 且风扇正常时按降额曲线核算")]
        return "\n".join([
            head + "本篇按“先量压降、再查接头、后看散热”的顺序给出判定方法。</p>",
            "<h2>三类高频现象</h2>",
            "<p>现场报修里，{name}的问题八成落在三处：末端电压低、过流跳闸、夏天带不满载。"
            "三者表象相似，处置路径完全不同，先分类再动手。</p>".replace("{name}", name),
            "<h2>判定顺序与判据</h2>",
            _table3(sym_rows, ("现象 Symptom", "先查 What to check", "判据 Criterion"), lang),
            "<h2>末端电压偏低怎么定位</h2>",
            f"<p>先断开负载量空载电压，应为 {v} V ±1%；再逐台投入，记录每投一台的电压跌落。"
            f"若跌落与台数近似线性，是链路电阻问题（压降）；若某一台投入时阶跃式跌落，是那台远端机输入异常。"
            f"本型号在 2×6 mm²、{_fmt(i)} A 条件下压降 7% 对应 {max6} km，超过这个长度就要考虑升压。</p>",
            "<h2>过流与降额</h2>",
            f"<p>{p['model']} 的过流点为额定 110%–120%，短时 150% 允许 5 s。"
            "若一上电就跳，先确认远端机总数是否超过容量上限；若运行中随机跳，重点查电缆绝缘与接头进水。"
            "高温降额按柜内温度触发：55 ℃ 以上线性降额，65 ℃ 降到 70%。</p>",
            "<h2>备件与预防</h2>",
            "<ul><li>常备：输入 SPD 模块、风扇、熔断器、接线端子</li>"
            "<li>每季度：清灰、复紧端子、测接地电阻（≤4 Ω）</li>"
            "<li>雷雨季前：检查 SPD 指示窗，变色即换</li></ul>",
            f"<p>需要原厂判定时，把实测电压、电流与柜内温度发给我们；型号参数见 <a href=\"{prod_url}\">{p['model']}</a>。</p>",
        ])

    # ---------------- English
    head = (f"<p>{p['model']} is a {pw} kW / {v} V DC {s['en'].lower()} rated {_fmt(i)} A, "
            f"typically used for {scene_en}.")
    if entry["a"] == "select":
        return "\n".join([
            head + " This page puts the datasheet, the link conditions and the options in one table and ends with a sizing conclusion you can paste into a technical agreement.</p>",
            "<h2>Datasheet</h2>", _table(_params(p, lang), lang),
            "<h2>Step 1: size by end load</h2>",
            f"<p>Apply a diversity factor (usually 0.85–0.9) to the end load and keep 20% headroom: "
            f"P(local) = P(end) / 0.92 x 1.2. For this model that is about {round(p['p'] * 0.92 / 1.2, 2)} kW of end load, "
            f"or roughly {int(p['p'] * 0.92 / 0.3 * 0.8)} remote units at 0.3 kW each with 0.8 diversity.</p>",
            "<h2>Step 2: set the voltage class by link length</h2>",
            f"<p>At {_fmt(i)} A a {v} V link reaches about {max6} km on 2x6 mm² copper at a 7% drop. "
            f"If the measured length is longer, move up a voltage class instead of going up a cable size: "
            f"cable cost scales with cross-section, current falls directly with voltage.</p>",
            "<h2>Step 3: choose the environmental option</h2>",
            "<ul><li>Portal, coastal or chemical sites: F (C5-M coating, 720 h salt spray)</li>"
            "<li>Northern tunnels and high altitude: L (-40 °C start) or H (derating above 3000 m)</li>"
            "<li>Uninterruptible CCTV trunks: D (dual redundant with automatic changeover)</li></ul>",
            "<h2>How it differs from neighbouring models</h2>",
            f"<p>At the same voltage class each power step adds remote-unit capacity but the cable must be re-checked "
            f"against the new current; at the same power each voltage step multiplies reach at a fixed gauge. "
            f"See <a href=\"{cat_url}\">all {s['en'].lower()} models</a>.</p>",
            "<h2>Order and acceptance checklist</h2>",
            "<ol><li>Technical agreement: link length, cable gauge and material, end load, diversity factor, allowable drop</li>"
            "<li>Documents: 8 h full-load burn-in record, datasheet, wiring diagram, SPD specification</li>"
            "<li>Acceptance: insulation (>=10 MOhm at 500 V), no-load and full-load output voltage, protection set points</li></ol>",
            f"<p>Model page: <a href=\"{prod_url}\">{p['model']}</a>.</p>",
        ])
    if entry["a"] == "calc":
        rows = [("Link length", f"{km} km"), ("Rated current", f"{_fmt(i)} A"),
                ("Link voltage", f"{v} V DC"), ("Allowable drop", "7% (8% on some projects)")]
        gauge_rows = [(f"2x{g} mm²", f"{_drop_pct(v, i, g, km)}%", f"{_max_km(v, i, g)} km") for g in GAUGES]
        return "\n".join([
            head + " This page works through dU = 2 rho L I / S for each gauge and states which cable this link needs.</p>",
            "<h2>The model</h2>",
            "<p>Loop resistance R = 2 rho L / S with rho = 0.0175 Ohm mm²/m for copper; drop = I R / U x 100%. "
            "Use metres and mm² directly; for a 70 °C conductor multiply resistance by 1.2 to stay conservative.</p>",
            "<h2>This link</h2>", _table(rows, lang),
            "<h2>Three gauges compared</h2>",
            _table3(gauge_rows, ("Gauge", "Drop", "Reach at 7%"), lang),
            "<h2>Conclusion</h2>",
            f"<p>Over {km} km at {_fmt(i)} A: 2x4 mm² gives {d4}%"
            f"{' (over limit)' if d4 > 7 else ' (marginal)'}, 2x6 mm² {d6}%"
            f"{' (compliant)' if d6 <= 7 else ' (still over)'} and 2x10 mm² {d10}%. "
            f"If only 2x4 mm² is available, limit the run to about {_max_km(v, i, 4)} km or add a booster mid-link.</p>",
            "<h2>Field verification</h2>",
            "<ol><li>Micro-ohm the joints: <=20 micro-Ohm per joint</li>"
            "<li>Compare measured end-to-end drop with the calculation; more than 15% off means joints or gauge differ from design</li>"
            "<li>After 1 h at full load the cable sheath should stay below 60 °C; hotter means the section is undersized</li></ol>",
            f"<p>Datasheet: <a href=\"{prod_url}\">{p['model']}</a>.</p>",
        ])
    sym_rows = [("Low end voltage under load", "calculate drop, then check joints and actual gauge", "measured drop >1.5x design"),
                ("Frequent over-current trips", "check start-up inrush and total remote-unit count", "inrush >1.5x rated for >2 s"),
                ("Summer derating", "check cabinet temperature and airflow", ">55 °C in cabinet with fans running")]
    return "\n".join([
        head + " This page gives a check order: measure the drop first, then the joints, then the thermal path.</p>",
        "<h2>Three recurring symptoms</h2>",
        "<p>Most field calls on this model fall into three buckets: low end voltage, over-current trips and inability to "
        "hold full load in summer. They look alike and are fixed differently, so classify first.</p>",
        "<h2>Check order</h2>",
        _table3(sym_rows, ("Symptom", "Check first", "Criterion"), lang),
        "<h2>Locating a low end voltage</h2>",
        f"<p>Measure no-load output first: it should be {v} V +/-1%. Then bring remote units on one by one and record each step. "
        f"A linear fall with unit count is cable resistance; a step change on one unit is that unit's input stage. "
        f"At {_fmt(i)} A on 2x6 mm² a 7% drop corresponds to {max6} km.</p>",
        "<h2>Over-current and derating</h2>",
        f"<p>The trip point is 110–120% of rated with 150% allowed for 5 s. Trips at power-up usually mean too many remote "
        f"units; random trips during operation point to insulation or water ingress. Derating starts at 55 °C inside the cabinet "
        f"and reaches 70% output at 65 °C.</p>",
        "<h2>Spares and prevention</h2>",
        "<ul><li>Keep: input SPD modules, fans, fuses, terminal blocks</li>"
        "<li>Quarterly: clean filters, re-torque terminals, earth resistance <=4 Ohm</li>"
        "<li>Before the lightning season: check SPD status windows and replace on colour change</li></ul>",
        f"<p>Send measured voltage, current and cabinet temperature for a factory judgement; datasheet: "
        f"<a href=\"{prod_url}\">{p['model']}</a>.</p>",
    ])


def render(entry, p, lang, base=""):
    return dict(
        slug=_slug(entry, lang),
        title=_title(entry, p, lang),
        excerpt=_excerpt(entry, p, lang),
        body=_body(entry, p, lang, base),
        faqs=_faqs(entry, p, lang),
        arch=entry["a"],
        model=p["model"],
    )


def _faqs(entry, p, lang):
    v, i = p["v"], p["i"]
    if lang == "zh":
        return [
            (f"{p['model']} 能带多少台远端机？",
             f"按 0.3 kW/台、同时系数 0.8 计约 {int(p['p'] * 0.92 / 0.3 * 0.8)} 台；实际以末端总功率 ÷ 0.92 × 1.2 不超过 {_fmt(p['p'])} kW 为准。"),
            (f"{p['model']} 在 2×6 mm² 电缆上能传多远？",
             f"{v} V、{_fmt(i)} A 条件下压降 7% 对应约 {_max_km(v, i, 6)} km；超过则升压或加粗线径。"),
            ("铭牌后缀 S/L/F/H/D 是什么？",
             "只是环境与冗余选项：标准、低温、防腐、高原、双路热备，电气参数不变。"),
        ]
    return [
        (f"How many remote units can the {p['model']} feed?",
         f"About {int(p['p'] * 0.92 / 0.3 * 0.8)} at 0.3 kW each with 0.8 diversity; in practice keep end load / 0.92 x 1.2 below {_fmt(p['p'])} kW."),
        (f"How far does the {p['model']} reach on 2x6 mm² cable?",
         f"About {_max_km(v, i, 6)} km at a 7% drop with {v} V and {_fmt(i)} A; beyond that raise the voltage class or the gauge."),
        ("What do the S / L / F / H / D suffixes mean?",
         "Environmental and redundancy options only: standard, low temperature, anti-corrosion, high altitude, dual redundant."),
    ]
