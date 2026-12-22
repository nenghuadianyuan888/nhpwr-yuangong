# -*- coding: utf-8 -*-
"""资讯内容引擎（远距离供电 / 直流远供）：10 类场景 × 6 类选题，每篇含核算数据与结论段。"""
import hashlib
import math

LANG = "zh"


def set_lang(x):
    global LANG
    LANG = x


def _t(zh, en):
    return zh if LANG == "zh" else en


SCEN = [
    dict(key="road-tunnel", name="公路隧道", en="Road tunnel",
         dist=(1.5, 9.0), load=(3, 60), uline=[400, 540, 600], cable=[2.5, 4, 6],
         temp="-25～+55 ℃（洞口段）", ip="IP55", std="JTG/T D70/2-01、GB 51348",
         pains=["洞口与洞身温差大，远端机夏季高温降额", "长隧道压降大，末端电压不足导致灯具闪烁",
                "洞内潮湿、尾气腐蚀，接头与端子氧化快"],
         metrics=[("末端电压偏差", "≤±5%"), ("链路可用率", "≥99.5%"), ("接地电阻", "≤4 Ω")],
         subs=["洞口照明回路", "洞身基本照明", "射流风机控制箱", "情报板与监控", "紧急电话与消防指示"],
         series=["SD", "JG", "YD"]),
    dict(key="rail-tunnel", name="铁路隧道", en="Railway tunnel",
         dist=(2.0, 12.0), load=(5, 80), uline=[540, 600, 800], cable=[4, 6, 10],
         temp="-30～+50 ℃", ip="IP55", std="TB 10008、TB 10220",
         pains=["区间无市电，牵引回流干扰监测信号", "长隧道远端数量多，单点故障排查慢",
                "施工天窗短，设备需预装预调"],
         metrics=[("电磁兼容", "GB/T 17626 四级"), ("远端定位时间", "≤3 min"), ("MTBF", "≥80,000 h")],
         subs=["洞内照明", "防灾救援设备", "通信直放站", "洞口信号机", "区间监控"],
         series=["SD", "JG", "YS"]),
    dict(key="metro", name="城市地铁区间", en="Metro section",
           dist=(1.0, 6.0), load=(2, 30), uline=[400, 540], cable=[2.5, 4, 6],
           temp="0～+45 ℃", ip="IP54", std="GB 50157、GB 51348",
           pains=["区间潮湿、凝露导致绝缘下降", "夜间检修时间短，故障需快换", "与牵引系统共用走廊，干扰强"],
           metrics=[("绝缘电阻", "≥10 MΩ"), ("更换单元时间", "≤30 min"), ("噪声", "≤55 dB(A)")],
           subs=["区间照明", "疏散指示", "区间摄像机", "泵房控制", "广告灯箱"],
           series=["SD", "JK", "JG"]),
    dict(key="5g", name="5G 基站拉远", en="5G remote radio site",
           dist=(0.5, 5.0), load=(0.6, 12), uline=[280, 400, 540], cable=[1.5, 2.5, 4],
           temp="-40～+55 ℃", ip="IP65", std="YD/T 1058、YD 5098",
           pains=["山区站点市电引入成本高、周期长", "RRU 峰值功率高，末端电压跌落", "雷击与浪涌导致远端机损坏"],
           metrics=[("输出电压精度", "±1%"), ("防雷等级", "差模 6 kV / 共模 10 kV"), ("年故障率", "≤1%")],
           subs=["山区拉远站", "海岛站", "路灯杆微站", "室分信源", "应急通信车"],
           series=["JZ", "JG", "YD"]),
    dict(key="highway-cctv", name="高速公路监控", en="Highway CCTV",
           dist=(1.0, 15.0), load=(0.3, 8), uline=[400, 540, 600], cable=[1.5, 2.5, 4],
           temp="-30～+60 ℃", ip="IP65", std="GB 51348、JTG D80",
           pains=["立杆分散，逐点报装成本高", "远距离末端电压不足，摄像机重启", "雷击损坏集中在立杆侧"],
           metrics=[("末端电压", "≥44 V DC"), ("链路压降", "≤8%"), ("防雷", "20 kA SPD")],
           subs=["主线摄像机", "收费站监控", "隧道口情报板", "服务区照明", "边坡监测"],
           series=["JK", "JG", "FL"]),
    dict(key="utility-tunnel", name="综合管廊", en="Utility tunnel",
           dist=(0.8, 5.0), load=(1, 25), uline=[400, 540], cable=[2.5, 4, 6],
           temp="5～+40 ℃", ip="IP54", std="GB 50838、GB 51348",
           pains=["舱室多、回路杂，计量与保护要求高", "潮湿环境绝缘监测缺失", "检修分区需要分段断电"],
           metrics=[("分区隔离", "≤1 舱"), ("绝缘监测", "实时"), ("防护等级", "IP54 以上")],
           subs=["电力舱监控", "水信舱照明", "通风机控制", "消防联动", "人员定位基站"],
           series=["JG", "YD", "FL"]),
    dict(key="mine", name="矿山井下", en="Mine underground",
           dist=(0.5, 4.0), load=(2, 20), uline=[280, 400], cable=[4, 6, 10],
           temp="-10～+40 ℃", ip="IP54", std="GB 3836、AQ 1029",
           pains=["井下严禁非防爆设备，选型受限", "巷道潮湿、粉尘大，散热条件差", "供电距离受限于安全规程"],
           metrics=[("防爆等级", "Ex d I / Ex ib I"), ("绝缘监视", "在线"), ("漏电保护", "≤30 mA·s")],
           subs=["井下照明", "皮带机监控", "排水泵控制", "人员定位", "瓦斯监测基站"],
           series=["SD", "JG", "FL"]),
    dict(key="mountain", name="山区与海岛站点", en="Mountain and island site",
           dist=(3.0, 20.0), load=(0.5, 10), uline=[540, 600, 800], cable=[2.5, 4, 6],
           temp="-35～+55 ℃", ip="IP66", std="YD/T 1058、GB/T 34940",
           pains=["市电引入距离远、造价高", "台风与盐雾腐蚀严重", "运维上站成本高，需远程监测"],
           metrics=[("盐雾等级", "C5-M"), ("远程告警", "全量上传"), ("年可用率", "≥99%")],
           subs=["海岛基站", "山顶微波站", "森林防火监控", "气象观测点", "边境监控"],
           series=["JZ", "YS", "JG"]),
    dict(key="emergency", name="应急通信与抢险", en="Emergency communications",
           dist=(0.3, 3.0), load=(1, 15), uline=[280, 400, 540], cable=[2.5, 4],
           temp="-20～+50 ℃", ip="IP54", std="YD/T 1058",
           pains=["到场即用，接线不能出错", "发电机供电波动大", "现场无固定接地"],
           metrics=[("启动时间", "≤30 s"), ("输入适应", "AC 176–264 V"), ("便携重量", "≤35 kg")],
           subs=["应急通信车", "抢险照明", "临时监控", "移动泵站", "指挥所供电"],
           series=["JG", "YD", "JZ"]),
    dict(key="pv-storage", name="光伏与储能配套远供", en="PV and storage remote supply",
           dist=(1.0, 8.0), load=(1, 20), uline=[400, 540, 600], cable=[4, 6, 10],
           temp="-30～+60 ℃", ip="IP65", std="GB/T 34120、GB 51348",
           pains=["光伏出力波动，母线电压漂移", "蓄电池组与远供并联时的环流", "夜间负载由电池承担，容量核算难"],
           metrics=[("母线电压波动", "≤±3%"), ("充放电效率", "≥93%"), ("防逆流", "≤1% 额定")],
           subs=["光伏基站", "光储一体化站点", "离网监控", "微电网末端", "储能舱辅助供电"],
           series=["JZ", "JG", "YS"]),
]

CATS = ["case", "guide", "qa", "maint", "process", "buying"]

SCALES = [
    ("单点新增", 0.8), ("单区段改造", 1.3), ("长距离干线", 1.9), ("多点分支", 1.1), ("整段新建", 2.4),
]
SCALES_EN = [("single point", 0.8), ("section retrofit", 1.3), ("long trunk", 1.9), ("multi-branch", 1.1), ("greenfield section", 2.4)]

VARIANTS = ["", "（洞口段）", "（洞身段）", "（既有电缆改造）", "（新建干线）",
            "（雷暴高发区）", "（高海拔）", "（盐雾环境）", "（无人值守）", "（分期建设）"]
VARIANTS_EN = ["", " (portal section)", " (tunnel body)", " (existing cable retrofit)", " (new trunk)",
               " (high-lightning area)", " (high altitude)", " (salt-spray site)", " (unattended)", " (phased build)"]

TOPICS = {
    "guide": ["电压等级怎么定", "线径与压降核算", "局端与远端配比", "传输距离上限", "防护与防腐选型",
              "监测与通信方案", "备用与冗余配置", "与光伏储能配合"],
    "qa": ["远供能传多远", "末端电压为什么偏低", "能不能用原有网线", "多台远端机怎么并联",
           "雷击后为什么整段掉电", "48 V 负载能不能直接接", "电缆发热正常吗", "能否替代市电引入"],
    "maint": ["末端频繁重启", "局端过流保护动作", "远端机高温降额", "线路绝缘下降报警",
              "输出电压波动大", "通信中断", "防雷模块失效", "接头氧化发热"],
    "process": ["压降与线径计算规范", "接地与等电位做法", "电缆敷设与接头工艺", "验收试验项目",
                "标识与竣工资料", "防雷与浪涌保护配置"],
    "buying": ["技术协议要写清哪几条", "验收与老化试验", "备件与响应条款", "价格构成与核算方式"],
}


def _stable(t):
    return int(hashlib.md5(str(t).encode("utf-8")).hexdigest(), 16)


CASE_T = [
    "{n}{v}{s}：{p} kW 局端 + {k} 台远端机的远供配置",
    "{n}{v}{s}，{L} km 链路怎么配电源",
    "{s}的远供方案——{n} {p} kW 算例（{L} km）",
]
GUIDE_T = [
    "{n}远供选型：{f}怎么定",
    "{n}{v}的{f}：核算与取值",
    "从{f}看{n}远供的容量与型号",
]
QA_T = [
    "{n}：{f}？",
    "{f}——{n}工况下的实际答案",
]
MAINT_T = [
    "{n}远供{f}：原因与处理",
    "{f}怎么排查——{n}现场清单",
]
PROC_T = [
    "{n}远供{f}：做法与验收",
    "{f}的工程口径（{n}）",
]
BUY_T = [
    "{n}远供采购：{f}",
    "签{n}远供合同前，{f}要写进去",
]


def _pick(pool, seed):
    return pool[seed % len(pool)]


def build_news_plan():
    """应用案例 1000 篇 + 技术文章 1000 篇。"""
    items = []
    for vi, var in enumerate(VARIANTS):
        for si, sc in enumerate(SCEN):
            for sub in sc["subs"]:
                for ki, (scale, mult) in enumerate(SCALES):
                    items.append(dict(cat="case", ind=sc, focus=sub, var=var, var_i=vi,
                                      view=scale, mult=mult, sub_i=ki))
    cases = items[:1000]
    tech = []
    for cat in ["guide", "qa", "maint", "process", "buying"]:
        for ti, topic in enumerate(TOPICS[cat]):
            for sc in SCEN:
                tech.append(dict(cat=cat, ind=sc, focus=topic, topic_i=ti))
    # 用变体与场景轮转扩到 1000 篇，标题带变体以区分
    full = []
    vi = 0
    while len(full) < 1000:
        for it in tech:
            n = dict(it)
            n["var"] = VARIANTS[vi % len(VARIANTS)]
            n["var_i"] = vi % len(VARIANTS)
            full.append(n)
            if len(full) >= 1000:
                break
        vi += 1
    return cases + full[:1000]


def slugify(item, i):
    return f"{item['cat']}-{item['ind']['key']}-{i:04d}-{_stable(item['focus'] + str(item.get('var_i', 0))) % 10000}.html"


def case_data(item, i):
    sc = item["ind"]
    c = calc(sc, i)
    return c


def make_title(item, i):
    sc = item["ind"]
    k = _stable(str(item["focus"]) + sc["key"] + str(i) + str(item.get("var_i", 0)))
    var = "" if LANG == "zh" else ""
    if item["cat"] == "case":
        if LANG == "zh":
            return _pick(CASE_T, k).format(n=sc["name"], v=item["var"], s=item["view"], p=item["p"],
                                           k=item.get("n_remote", ""), L=item.get("L", ""))
        en_var = " (daily update)" if item.get("daily") else VARIANTS_EN[item.get("var_i", 0) % len(VARIANTS_EN)]
        return (f"{sc['en']}{en_var} {SCALES_EN[item.get('sub_i', 0)][0]}: "
                f"{item['p']} kW local end with {item.get('n_remote', '')} remote units")
    f = item["focus"]
    var = item["var"] if LANG == "zh" else (" (daily update)" if item.get("daily") else VARIANTS_EN[item.get("var_i", 0) % len(VARIANTS_EN)])
    if LANG == "zh":
        pool = {"guide": GUIDE_T, "qa": QA_T, "maint": MAINT_T, "process": PROC_T, "buying": BUY_T}[item["cat"]]
        return _pick(pool, k).format(n=sc["name"], f=f, v=var)
    pool = {"guide": [f"{sc['en']} remote supply: how to fix {f}"],
            "qa": [f"{sc['en']}: {f}?"],
            "maint": [f"{f} on a {sc['en'].lower()} link: causes and fixes"],
            "process": [f"{f} for {sc['en'].lower()} remote supply"],
            "buying": [f"Buying remote supply for {sc['en'].lower()}: {f}"]}[item["cat"]]
    return pool[0] + var


def calc(sc, i):
    """按场景与序号生成自洽的核算数据：距离、链路电压、线径、电流、压降、损耗、局端容量。
    选线逻辑：先按场景电压档由低到高试，再按线径由细到粗试，满足压降 ≤7.5% 即定；
    若最大电压档与最大线径仍不满足，则按可传容量折算末端负载（长链路必须分段或降载）。"""
    dmin, dmax = sc["dist"]
    L = round(dmin + (dmax - dmin) * ((i * 37) % 100) / 100.0, 1)
    lmin, lmax = sc["load"]
    P = round(lmin + (lmax - lmin) * ((i * 53) % 100) / 100.0, 1)
    eff_tx = 0.94
    S, R, dU, U, I, dUp = None, 0.0, 0.0, 0, 0.0, 100.0
    for _ in range(16):
        for uv in sorted(sc["uline"]):
            U = uv
            I = round(P * 1000 / (U * eff_tx), 1)
            for cand in (2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120):
                R = 0.0175 * 2 * L * 1000 / cand
                dU = I * R
                S = cand
                if dU / U <= 0.075:
                    break
            if dU / U <= 0.075:
                break
        dUp = round(dU / U * 100, 1)
        if dUp <= 8.0 or P <= lmin:
            break
        P = round(max(lmin, P * 0.85), 1)
    R = round(R, 3)
    dU = round(dU, 1)
    loss = round(I * I * R / 1000, 2)
    n_remote = max(1, round(P / (0.3 + (i % 5) * 0.1)))
    model_kw = min([1, 2, 3, 5, 8, 10, 15, 20, 25, 30], key=lambda x: abs(x - (P + loss) / eff_tx * 1.2))
    return dict(L=L, P=P, U=U, S=S, I=I, R=R, dU=dU, dUp=dUp, loss=loss,
                n_remote=n_remote, model_kw=model_kw, eff=int(eff_tx * 100))


def _extra(item, i):
    c = calc(item["ind"], i)
    item["L"], item["p"], item["n_remote"] = c["L"], c["model_kw"], c["n_remote"]
    return c


def _p(x):
    return "<p>" + x + "</p>"


def _table(c, sc):
    if LANG == "zh":
        rows = [("链路长度", f"{c['L']} km"),
                ("末端负载", f"{c['P']} kW"),
                ("链路电压", f"{c['U']} V DC"),
                ("电缆截面", f"2×{c['S']} mm² 铜芯"),
                ("链路电流", f"{c['I']} A"),
                ("回路电阻", f"{c['R']} Ω"),
                ("线路压降", f"{c['dU']} V（{c['dUp']}%）"),
                ("线路损耗", f"{c['loss']} kW"),
                ("远端机数量", f"{c['n_remote']} 台（按 0.3–0.7 kW/台）"),
                ("建议局端容量", f"{c['model_kw']} kW")]
        head = "核算结果"
    else:
        rows = [("Link length", f"{c['L']} km"),
                ("End load", f"{c['P']} kW"),
                ("Link voltage", f"{c['U']} V DC"),
                ("Cable", f"2×{c['S']} mm² copper"),
                ("Link current", f"{c['I']} A"),
                ("Loop resistance", f"{c['R']} Ω"),
                ("Line drop", f"{c['dU']} V ({c['dUp']} %)"),
                ("Line loss", f"{c['loss']} kW"),
                ("Remote units", f"{c['n_remote']} (0.3–0.7 kW each)"),
                ("Local-end size", f"{c['model_kw']} kW")]
        head = "Calculation"
    body = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
    return f"<h2>{head}</h2><div class=\"table-wrap\"><table class=\"spec-table\">{body}</table></div>"


def _calc_note(c):
    if LANG == "zh":
        ok = "满足 ≤8% 的工程习惯要求" if c["dUp"] <= 8 else "已超过 8%，需要提高电压等级或加大线径"
        return _p(f"按 I = P/(U×0.94) 得到链路电流 {c['I']} A，回路电阻 R = 2ρL/S = {c['R']} Ω，"
                  f"压降 {c['dU']} V，占链路电压的 {c['dUp']}%，{ok}。"
                  f"局端容量按 (负载 + 线损) ÷ 0.94 × 1.2 余量取 {c['model_kw']} kW。")
    return _p(f"With I = P/(U×0.94) = {c['I']} A and R = 2ρL/S = {c['R']} Ω, the drop is {c['dU']} V "
              f"({c['dUp']}% of link voltage). Local-end size = (load + loss) ÷ 0.94 × 1.2 = {c['model_kw']} kW.")


def _pains(sc):
    if LANG == "zh":
        return _p(f"{sc['name']}的远供难点集中在三点：{sc['pains'][0]}；{sc['pains'][1]}；{sc['pains'][2]}。"
                  f"它们的共同根源是“距离长 + 末端分散 + 环境恶劣”，因此电源要按链路而不是按单点设计。")
    return _p(f"Three difficulties dominate {sc['en'].lower()} links: {sc['pains'][0]}; {sc['pains'][1]}; {sc['pains'][2]}.")


def _metrics(sc, c):
    if LANG == "zh":
        rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in sc["metrics"])
        rows += f"<tr><th>本次压降</th><td>{c['dUp']}%（限值 8%）</td></tr>"
        return (f"<h2>验收指标</h2><div class=\"table-wrap\"><table class=\"spec-table\">{rows}</table></div>"
                "<p>验收建议同时记录空载与满载的末端电压、链路电流与接头温升，并与本表逐项对照；"
                "执行标准参照 " + sc["std"] + "。</p>")
    rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in sc["metrics"])
    rows += f"<tr><th>Computed drop</th><td>{c['dUp']}% (limit 8%)</td></tr>"
    return f"<h2>Acceptance</h2><div class=\"table-wrap\"><table class=\"spec-table\">{rows}</table></div>"


def _concl(item, c, i):
    if LANG == "zh":
        opts = [
            f"结论：{item['ind']['name']}的远供方案，先按 {c['L']} km、{c['P']} kW、{c['U']} V 把压降算清，"
            f"再定 {c['model_kw']} kW 局端与 {c['n_remote']} 台远端机，最后按环境选防护配置。参数算得出来，方案才站得住。",
            f"一句话总结：这条 {c['L']} km 链路的瓶颈在压降（{c['dUp']}%）而不在电源功率；"
            f"线径从 2×{c['S']} mm² 提高一档，或把链路电压提一档，比换更大的局端更有效。",
            f"落地顺序：核算（{c['I']} A / {c['dUp']}%）→ 选线径 → 定 {c['model_kw']} kW 局端容量 → 配 {c['n_remote']} 台远端 → 加防雷与监测。"
            "任何一步跳过，后期都要用停工来补。",
        ]
        return ["<h2>结论</h2>", _p(_pick(opts, i))]
    return ["<h2>Conclusion</h2>", _p(
        f"The drop ({c['dUp']}%) governs this {c['L']} km link, not the local-end power. "
        f"One step up in cable size or link voltage is usually cheaper than a bigger local end.")]


def _keypoints(c, sc, item, i):
    if LANG != "zh":
        return ('<div class="keybox"><div class="kb-h">KEY POINTS</div><ul>'
                f"<li>{c['L']} km link, {c['P']} kW end load at {c['U']} V DC.</li>"
                f"<li>Link current {c['I']} A, drop {c['dUp']}%, loss {c['loss']} kW.</li>"
                f"<li>{c['n_remote']} remote units; local end sized {c['model_kw']} kW.</li>"
                "</ul></div>")
    pts = [f"<li>链路 {c['L']} km、末端 {c['P']} kW、链路电压 {c['U']} V，链路电流 {c['I']} A。</li>",
           f"<li>压降 {c['dUp']}%（限值 8%），线损 {c['loss']} kW，线径 2×{c['S']} mm²。</li>",
           f"<li>远端 {c['n_remote']} 台，局端按 {c['model_kw']} kW 配置，留 1.2 倍余量。</li>",
           f"<li>防护按 {sc['ip']}、温度 {sc['temp']} 选型，雷暴区必配 20 kA SPD。</li>",
           f"<li>验收看三项：{sc['metrics'][0][0]}、{sc['metrics'][1][0]}、接头温升。</li>"]
    sel = [pts[i % 5], pts[(i + 2) % 5], pts[(i + 4) % 5]]
    return '<div class="keybox"><div class="kb-h">本文要点 / KEY POINTS</div><ul>' + "".join(sel) + "</ul></div>"


def article_body(item, i, site, products_by_series, links):
    sc = item["ind"]
    c = _extra(item, i)
    f = item["focus"]
    cat = item["cat"]
    blocks = []

    if LANG == "zh":
        lead = (f"{sc['name']}的远供链路通常在 {sc['dist'][0]}–{sc['dist'][1]} km、末端负载 {sc['load'][0]}–{sc['load'][1]} kW 之间，"
                f"链路电压取 {'/'.join(str(x) for x in sc['uline'])} V。本文以 {c['L']} km、{c['P']} kW 的工况为算例，"
                f"围绕{item['focus']}{item['var']}，把压降、线径、局端容量与远端配置一步步算出来。")
    else:
        lead = (f"{sc['en']} links typically span {sc['dist'][0]}–{sc['dist'][1]} km with {sc['load'][0]}–{sc['load'][1]} kW of end load. "
                f"This note works through a {c['L']} km, {c['P']} kW case on {item['focus']}.")
    blocks.append(_p(lead))

    if cat == "case":
        blocks += _case_blocks(sc, c, item, i)
    elif cat == "guide":
        blocks += _guide_blocks(sc, c, item, i)
    elif cat == "qa":
        blocks += _qa_blocks(sc, c, item, i)
    elif cat == "maint":
        blocks += _maint_blocks(sc, c, item, i)
    elif cat == "process":
        blocks += _process_blocks(sc, c, item, i)
    else:
        blocks += _buy_blocks(sc, c, item, i)
    return blocks


def _case_blocks(sc, c, item, i):
    if LANG != "zh":
        return [_p(f"Scope: {item['view']} at {sc['en'].lower()}, {c['L']} km, {c['P']} kW."), _table(c, sc), _calc_note(c), _concl(item, c, i)]
    p1 = _p(f"项目条件：{sc['name']}{item['var']}，链路长度 {c['L']} km，末端负载合计约 {c['P']} kW，"
            f"负载类型为{item['focus']}，现场环境 {sc['temp']}、防护要求 {sc['ip']}，执行 {sc['std']}。")
    p2 = _p(f"该场景的典型问题：{sc['pains'][0]}；{sc['pains'][1]}。方案因此按“局端集中 + 远端分散 + 链路监测”三层设计，"
            f"而不是把市电逐点引入。")
    conf = _p(f"配置：1 台 {c['model_kw']} kW 局端（{c['U']} V 输出，效率 94%）+ {c['n_remote']} 台远端机"
              f"（每台 48 V/24 V 输出，按负载 0.3–0.7 kW 分配）+ 分支配电与 20 kA 防雷。"
              f"电缆选 2×{c['S']} mm² 铜芯，接头按 {c['I']} A 选型，两端挂牌标注极性。")
    impl = ("<h2>实施要点</h2><ol>"
            "<li>先核对既有电缆的绝缘与线径，老旧线路须做 500 V 摇测，绝缘 ≥10 MΩ 才可复用。</li>"
            "<li>局端与远端按分区编号，配电图上标注每段压降核算值，便于后期扩容。</li>"
            "<li>远端机上电前先测输入电压，确认在 280–800 V 宽输入范围内再带载。</li>"
            "<li>投运首月每周记录末端电压与接头温度，形成基线，之后按季度巡检。</li></ol>")
    return [p1, _table(c, sc), _calc_note(c), _pains(sc), conf, _keypoints(c, sc, item, i), impl,
            _metrics(sc, c), _concl(item, c, i),
            _p("说明：本案例为典型工况的工程化配置示例，数据由压降公式推算，不含客户名称与商业信息；现场实施以实测与设计院图纸为准。")]


def _guide_blocks(sc, c, item, i):
    f = item["focus"]
    if LANG != "zh":
        return [_table(c, sc), _calc_note(c), _concl(item, c, i)]
    guides = {
        "电压等级怎么定": f"链路电压越高，同功率下电流越小、压降越小，但对电缆绝缘与远端机输入范围要求更高。"
                          f"本算例 {c['L']} km、{c['P']} kW，若取 {c['U']} V 压降为 {c['dUp']}%；"
                          f"降到下一档电压，压降约放大 {(560/c['U'])**1:.1f} 倍，通常需要加粗线径才能压回 8% 以内。",
        "线径与压降核算": f"压降 ΔU = 2ρLI/S，允许值一般取链路电压的 5%–8%。按 {c['U']} V、{c['I']} A，"
                          f"允许回路电阻约 {round(c['U']*0.08/c['I'], 2)} Ω，对应 2×{c['S']} mm² 铜缆的可传输距离约 "
                          f"{round(c['U']*0.08/c['I']/0.0175/2*c['S'], 0)/1000:.1f} km。",
        "局端与远端配比": f"远端机按末端实际负载分配，单台 0.3–0.7 kW 最常见。本算例 {c['P']} kW 配 {c['n_remote']} 台，"
                          f"平均每台 {round(c['P']/c['n_remote'], 2)} kW；局端容量取 {c['model_kw']} kW，同时保留 20% 扩容空间。",
        "传输距离上限": f"距离上限由压降而非电源能力决定。{c['U']} V / 2×{c['S']} mm² / {c['P']} kW 条件下，"
                        f"8% 压降对应约 {round(c['U']*0.08/c['I']/0.0175/2*c['S'], 0)/1000:.1f} km；"
                        "超限时应升压、加粗线径或中途加装远端升压器。",
        "防护与防腐选型": f"{sc['name']}环境温度 {sc['temp']}，防护不低于 {sc['ip']}。沿海与工业区选 C5-M 涂层，"
                          f"高海拔按每 1000 m 降额 5%，严寒地区要求 -40 ℃ 启动。",
        "监测与通信方案": "局端与远端统一走 RS485/Modbus，远端支持干接点告警；无人值守站点建议加 4G 模块，"
                          "把输入/输出电压、电流、温度与绝缘状态上传到监控中心。",
        "备用与冗余配置": f"重要链路按 N+1 配置功率单元，或双局端热备；本算例 {c['model_kw']} kW 若为关键回路，"
                          "建议模块化机型并预留一路备用输出。",
        "与光伏储能配合": "光伏侧母线电压随辐照漂移，远供局端应具备宽输入与恒功率输出；"
                          "电池组与远供并联时需防逆流，夜间负载按电池容量反算可支撑小时数。",
    }
    text = guides.get(f, guides["线径与压降核算"])
    return [_table(c, sc), _calc_note(c),
            "<h2>逐项说明</h2>", _p(text),
            _p(f"把上表的 {c['I']} A、{c['dUp']}%、{c['model_kw']} kW 三个数写进技术协议，比比较单价更有意义；"
               f"同一功率下不同电压等级与线径组合的成本差异，往往大于设备本身的价差。"),
            _keypoints(c, sc, item, i), _metrics(sc, c), _concl(item, c, i)]


def _qa_blocks(sc, c, item, i):
    f = item["focus"]
    if LANG != "zh":
        return [_table(c, sc), _calc_note(c), _concl(item, c, i)]
    answers = {
        "远供能传多远": f"在 {c['U']} V、2×{c['S']} mm² 铜缆、8% 压降条件下约 {round(c['U']*0.08/c['I']/0.0175/2*c['S'], 0)/1000:.1f} km。"
                        "想要更远，优先提高链路电压，其次加粗线径，最后才考虑中继升压。",
        "末端电压为什么偏低": f"末端电压 = 局端输出 − 线路压降。本算例压降 {c['dU']} V（{c['dUp']}%），"
                              "若末端仍偏低，多半是线径不足、接头氧化或远端机输入欠压保护点设置过高。",
        "能不能用原有网线": "可以，但要按实际线径（0.4–0.5 mm 铜芯）核算电阻与载流。网线单芯载流一般不超过 0.5 A，"
                            "长距离大功率场景不适合，建议改用 2×1.5 mm² 以上电力电缆。",
        "多台远端机怎么并联": "远端机是并联在链路两端电压上的，按总电流选线径与熔断器，每台单独配熔断器或小型断路器，"
                              "避免一台短路拖垮整段。",
        "雷击后为什么整段掉电": "远供链路是一根长天线，感应雷会在两端形成共模过电压。必须在局端、分支点与远端机三处配 SPD，"
                                "并做等电位与独立接地，否则一处击穿会导致整段保护动作。",
        "48 V 负载能不能直接接": "可以，但 48 V 只适合最后几十米。链路必须用高压传输，末端再由远端机降压到 48 V，"
                                 "直接长距离传 48 V 的压降与线损都不可接受。",
        "电缆发热正常吗": f"按 {c['I']} A 与 2×{c['S']} mm² 计算，线损 {c['loss']} kW，温升应在 15 K 以内；"
                            "若接头处明显发热，多为压接不良或端子氧化，应停电处理。",
        "能否替代市电引入": "多数场景可以，且能省掉报装与电费结算。前提是末端负载不超过链路容量、"
                            "原有电缆可用、且产权方允许使用该电缆。",
    }
    return [f"<h2>问题</h2>", _p(f"{sc['name']}{item['var']}：{f}？"),
            "<h2>直接回答</h2>", _p(answers.get(f, answers["远供能传多远"])),
            _table(c, sc), _calc_note(c),
            "<h2>补充说明</h2>",
            _p(f"这个问题的答案随距离、线径与电压等级变化。以本算例 {c['L']} km、{c['U']} V、2×{c['S']} mm² 为例，"
               f"链路电流 {c['I']} A、压降 {c['dUp']}%，任何一项改变都会影响结论，建议每次按同一套公式重算。"),
            "<h2>验证方法</h2><ul>"
            "<li>空载测局端输出电压，满载测末端电压，两者之差即线路压降。</li>"
            "<li>用钳形表测链路电流，与额定值对照，偏差超过 10% 查负载与短路。</li>"
            "<li>红外测温枪扫接头与端子，温升超过 20 K 需处理。</li></ul>",
            _metrics(sc, c), _concl(item, c, i)]


def _maint_blocks(sc, c, item, i):
    f = item["focus"]
    if LANG != "zh":
        return [_table(c, sc), _concl(item, c, i)]
    causes = {
        "末端频繁重启": ["末端电压低于远端机欠压保护点", "接头氧化导致接触电阻上升", "远端机过温降额后反复", "雷击残压触发保护"],
        "局端过流保护动作": ["链路短路或绝缘击穿", "远端机输入侧损坏", "负载突增超过局端限流点", "电缆进水造成漏电"],
        "远端机高温降额": ["柜内散热不足、滤网堵塞", "日照直射无遮阳", "环境温度超过设计值", "风扇故障"],
        "线路绝缘下降报警": ["电缆中间接头进水", "穿管破损与土壤腐蚀", "柜内凝露", "SPD 老化漏流"],
        "输出电压波动大": ["负载突变超出闭环响应", "采样线受干扰", "输入电压偏低触发降额", "多模块均流失衡"],
        "通信中断": ["RS485 总线终端电阻缺失", "屏蔽层未单端接地", "远端机地址冲突", "4G 信号弱"],
        "防雷模块失效": ["雷击次数超过 SPD 寿命", "SPD 选型残压过高", "接地电阻超标", "未做等电位"],
        "接头氧化发热": ["压接不实、接触面积不足", "铜铝直接连接电化学腐蚀", "未做防水处理", "长期满负荷运行"],
    }.get(f, ["负载不匹配", "接线不良", "器件老化"])
    return ["<h2>现象与判断</h2>",
            _p(f"“{f}”在{sc['name']}链路上最常见的表现是末端设备工作异常，而局端显示正常。"
               f"判断顺序：先看末端电压（本算例满载压降 {c['dUp']}%），再看接头温度，最后进柜查电源本体。"),
            "<h2>常见原因</h2><ul>" + "".join(f"<li>{x}</li>" for x in causes) + "</ul>",
            _table(c, sc),
            "<h2>处理步骤</h2><ol>"
            "<li>断开对应回路，挂牌上锁，验电放电。</li>"
            "<li>测末端电压与链路电流，与核算值（" + f"{c['I']} A / {c['dUp']}%" + "）对照。</li>"
            "<li>红外测温扫接头、端子与 SPD，定位发热点。</li>"
            "<li>摇测绝缘（≥10 MΩ），不合格则分段排查电缆与接头。</li>"
            "<li>更换器件后按 30%/60%/100% 分级带载复核，记录数据归档。</li></ol>",
            _p(f"多数“{f}”不是电源损坏，而是链路或环境问题。{sc['name']}现场湿度大、温差大，"
               "接头与端子是最薄弱的环节，建议把接头检查纳入季度巡检。"),
            _metrics(sc, c), _concl(item, c, i)]


def _process_blocks(sc, c, item, i):
    f = item["focus"]
    if LANG != "zh":
        return [_table(c, sc), _calc_note(c), _concl(item, c, i)]
    texts = {
        "压降与线径计算规范": f"设计阶段必须逐段核算压降：ΔU = 2ρLI/S，ρ 取 0.0175 Ω·mm²/m（20 ℃ 铜），"
                              f"L 用 km 换算为 m，S 为单芯截面。本算例 {c['L']} km、{c['I']} A、2×{c['S']} mm²，"
                              f"压降 {c['dU']} V（{c['dUp']}%），应写入竣工资料。",
        "接地与等电位做法": "局端、远端机、SPD 与电缆屏蔽层共用接地网，接地电阻 ≤4 Ω；"
                            "屏蔽层单端接地，避免形成环流；机柜门、安装板做等电位跨接。",
        "电缆敷设与接头工艺": "电缆与电力线保持 300 mm 以上间距，穿越处加保护管；接头采用压接 + 热缩，"
                              "压接后测接触电阻 ≤20 μΩ，并做防水与机械固定。",
        "验收试验项目": "绝缘电阻、耐压、接地电阻、空载/满载电压、压降、保护动作值、通信联调、防雷模块状态，共 8 项，逐项记录。",
        "标识与竣工资料": "两端及每个接头标注回路编号、电压等级、极性；竣工图包含链路拓扑、线径、长度与压降核算表。",
        "防雷与浪涌保护配置": "局端一级 SPD（20 kA）、分支点二级（10 kA）、远端机三级（5 kA），"
                              "残压 ≤1.5 kV，并保证 SPD 引线 ≤0.5 m。",
    }
    return [f"<h2>工程口径</h2>", _p(texts.get(f, texts["压降与线径计算规范"])),
            _table(c, sc), _calc_note(c),
            "<h2>与规范的关系</h2>",
            _p(f"{sc['name']}执行 {sc['std']}，其中对供电电压偏差、接地与防雷有明确要求。"
               f"远供方案的价值在于把“逐点引入市电”改为“集中供电 + 分布降压”，"
               f"但压降、绝缘与防雷三项必须满足规范，否则验收通不过。"),
            _keypoints(c, sc, item, i), _metrics(sc, c), _concl(item, c, i)]


def _buy_blocks(sc, c, item, i):
    f = item["focus"]
    if LANG != "zh":
        return [_table(c, sc), _concl(item, c, i)]
    texts = {
        "技术协议要写清哪几条": f"必写六条：链路长度与线径、末端负载与同时系数、链路电压与允许压降、"
                                f"局端容量与余量（本算例 {c['model_kw']} kW）、防护等级与环境温度、监测协议与告警点。",
        "验收与老化试验": "要求出厂 8 h 满载老化并留档；到场做 30%/60%/100% 分级带载，记录电压、电流、温升与波形。",
        "备件与响应条款": "建议按 5%–10% 配置功率模块与远端机备件，明确 24 h 响应、48 h 到场的服务承诺。",
        "价格构成与核算方式": f"价格由局端、远端机、电缆与施工四部分构成。本算例 {c['L']} km、{c['n_remote']} 台远端，"
                                f"电缆占总投资比重往往超过设备，选型时应整体核算而非只比设备单价。",
    }
    return [f"<h2>采购要点</h2>", _p(texts.get(f, texts["技术协议要写清哪几条"])),
            _table(c, sc),
            "<h2>评标建议</h2>",
            _p("把“压降核算表”作为投标文件必交内容，能直接筛掉只会报设备单价、不做链路计算的供应商。"
               "同时要求提供同电压等级、同环境条件的既往项目清单（可隐去客户名称）。"),
            _p("合同应约定：链路压降实测值与设计值偏差超过 1 个百分点时的整改责任，以及远端机批量故障的更换时限。"),
            _metrics(sc, c), _concl(item, c, i)]


def excerpt_of(ind, item, i):
    c = _extra(item, i) if ("L" not in item) else calc(ind, i)
    if LANG == "zh":
        return (f"{ind['name']}{item.get('var','')}：{c['L']} km 链路、{c['P']} kW 末端负载、{c['U']} V 链路电压，"
                f"链路电流 {c['I']} A，压降 {c['dUp']}%，按 {c['model_kw']} kW 局端 + {c['n_remote']} 台远端机配置。"
                f"含核算表、施工要点与验收指标。")
    return (f"{ind['en']}: {c['L']} km link, {c['P']} kW end load at {c['U']} V, "
            f"{c['I']} A, {c['dUp']}% drop, sized {c['model_kw']} kW with {c['n_remote']} remote units.")


def faqs(ind, item, i):
    c = calc(ind, i)
    if LANG != "zh":
        return [(f"How far can {c['U']} V reach over 2×{c['S']} mm²?",
                 f"About {round(c['U']*0.08/c['I']/0.0175/2*c['S'], 0)/1000:.1f} km at an 8% drop."),
                ("Is the drop or the local-end power the limiting factor?",
                 f"The drop: {c['dUp']}% on this link.")]
    return [(f"{ind['name']}链路 {c['L']} km 时末端电压还剩多少？",
             f"按 {c['U']} V 输出、2×{c['S']} mm² 铜缆估算，压降 {c['dU']} V（{c['dUp']}%），末端约 {round(c['U']-c['dU'])} V。"),
            ("压降超标先加粗线径还是提高电压？",
             "优先提高链路电压，电流同比下降，压降与线损同步下降；线径受既有管路与成本限制时更是如此。"),
            ("远端机数量增加后局端要不要换？",
             f"按同时系数 0.8 折算总负载，若接近局端额定 {c['model_kw']} kW 的 90%，建议升一档或改为模块化并联扩容。")]


# ---------------------------------------------------------------- 英文映射
SUBS_EN = {
    "洞口照明回路": "portal lighting circuit", "洞身基本照明": "tunnel body lighting",
    "射流风机控制箱": "jet fan control box", "情报板与监控": "VMS and CCTV",
    "紧急电话与消防指示": "emergency phones and fire signage",
    "洞内照明": "tunnel lighting", "防灾救援设备": "disaster relief equipment",
    "通信直放站": "communication repeater", "洞口信号机": "portal signal",
    "区间监控": "section CCTV",
    "区间照明": "section lighting", "疏散指示": "evacuation signage",
    "区间摄像机": "section cameras", "泵房控制": "pump room control",
    "广告灯箱": "advertising light box",
    "山区拉远站": "mountain remote site", "海岛站": "island site",
    "路灯杆微站": "lamp-post small cell", "室分信源": "indoor signal source",
    "应急通信车": "emergency comms vehicle",
    "主线摄像机": "mainline cameras", "收费站监控": "toll station CCTV",
    "隧道口情报板": "tunnel portal VMS", "服务区照明": "service area lighting",
    "边坡监测": "slope monitoring",
    "电力舱监控": "power compartment CCTV", "水信舱照明": "water/telecom compartment lighting",
    "通风机控制": "ventilation fan control", "消防联动": "fire interlock",
    "人员定位基站": "personnel tracking base",
    "井下照明": "underground lighting", "皮带机监控": "conveyor monitoring",
    "排水泵控制": "dewatering pump control", "人员定位": "personnel tracking",
    "瓦斯监测基站": "gas monitoring base",
    "海岛基站": "island base station", "山顶微波站": "hilltop microwave site",
    "森林防火监控": "forest fire CCTV", "气象观测点": "weather station",
    "边境监控": "border surveillance",
    "抢险照明": "emergency lighting", "临时监控": "temporary CCTV",
    "移动泵站": "mobile pump station", "指挥所供电": "command post supply",
    "光伏基站": "PV base station", "光储一体化站点": "PV-storage site",
    "离网监控": "off-grid CCTV", "微电网末端": "microgrid end",
    "储能舱辅助供电": "storage container aux supply",
}
SCALES_EN_MAP = {k: v for k, (v, _) in zip([s[0] for s in SCALES], SCALES_EN)} if False else {
    "单点新增": "single point", "单区段改造": "section retrofit", "长距离干线": "long trunk",
    "多点分支": "multi-branch", "整段新建": "greenfield section"}


TOPICS_EN = {
    "电压等级怎么定": "choosing the link voltage class",
    "线径与压降核算": "cable size and drop calculation",
    "局端与远端配比": "local-end to remote-unit ratio",
    "传输距离上限": "maximum transmission distance",
    "防护与防腐选型": "ingress protection and corrosion class",
    "监测与通信方案": "monitoring and communications",
    "备用与冗余配置": "backup and redundancy",
    "与光伏储能配合": "integration with PV and storage",
    "远供能传多远": "reach of a DC remote supply link",
    "末端电压为什么偏低": "why the terminal voltage sags",
    "能不能用原有网线": "reusing existing twisted-pair cable",
    "多台远端机怎么并联": "paralleling multiple remote units",
    "雷击后为什么整段掉电": "whole-link trip after a lightning strike",
    "48 V 负载能不能直接接": "feeding 48 V loads directly",
    "电缆发热正常吗": "cable heating: normal or not",
    "能否替代市电引入": "replacing a utility service connection",
    "末端频繁重启": "frequent remote-unit restarts",
    "局端过流保护动作": "local-end over-current trips",
    "远端机高温降额": "remote-unit thermal derating",
    "线路绝缘下降报警": "insulation-resistance alarms",
    "输出电压波动大": "output voltage fluctuation",
    "通信中断": "communication loss",
    "防雷模块失效": "SPD module failure",
    "接头氧化发热": "oxidised joints and hot spots",
    "压降与线径计算规范": "drop and cable-size calculation rules",
    "接地与等电位做法": "earthing and equipotential bonding",
    "电缆敷设与接头工艺": "cable laying and jointing",
    "验收试验项目": "acceptance test items",
    "标识与竣工资料": "labelling and as-built documents",
    "防雷与浪涌保护配置": "surge protection configuration",
    "技术协议要写清哪几条": "technical agreement clauses",
    "验收与老化试验": "acceptance and burn-in tests",
    "备件与响应条款": "spares and response terms",
    "价格构成与核算方式": "cost structure and calculation",
}
