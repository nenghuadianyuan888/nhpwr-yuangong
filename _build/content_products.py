# -*- coding: utf-8 -*-
"""产品内容引擎（远距离供电 / 直流远供）：参数矩阵 + 工程化文案，中英双语。"""
import hashlib

CO = dict(
    name="济南能华机电设备有限公司",
    short="能华机电",
)

# ---------------------------------------------------------------- 产品线
SERIES = [
    dict(
        code="JG", cat="local-end", cn="局端电源发生器", en="Local-End Power Generator",
        volt=[280, 320, 400, 500, 540, 600, 700, 800],
        pow=[1, 2, 3, 5, 8, 10, 15, 20, 25, 30],
        rise=20,
        ine="AC 220 V（≤10 kW）/ AC 380 V（≥15 kW）",
        ine_en="AC 220 V (≤10 kW) / AC 380 V (≥15 kW)",
        topo="局端机把现场交流电经 EMI 滤波、PFC 整流为直流母线，再由全桥 LLC 变换升压至 280–800 V 直流，经隔离变压器输出到远供电缆。输出电压闭环可调，具备恒压、恒功率与限流三种工作模式。",
        topo_en="The local-end unit rectifies site AC through EMI filtering and PFC, then a full-bridge LLC stage steps up to 280–800 V DC with galvanic isolation before feeding the remote-supply cable. Output is closed-loop regulated with CV, CP and current-limit modes.",
        apps=["公路隧道照明与监控供电", "5G 基站拉远供电", "高速公路视频监控", "综合管廊监控与照明"],
        apps_en=["Road tunnel lighting and CCTV", "5G remote radio heads", "Highway CCTV", "Utility tunnel monitoring"],
    ),
    dict(
        code="YD", cat="remote-end", cn="远端降压电源", en="Remote-End Step-Down Unit",
        volt=[12, 24, 48, 110, 220],
        pow=[0.1, 0.2, 0.3, 0.5, 0.8, 1, 1.5, 2, 3],
        rise=15,
        ine="DC 280–800 V（宽输入）",
        ine_en="DC 280–800 V wide input",
        topo="远端机接收电缆送来的高压直流，经输入防反接与浪涌抑制后，由隔离 DC/DC 降压到 12/24/48/110/220 V，供摄像机、RRU、交换机与照明负载使用。宽输入范围保证线路压降后仍能稳定输出。",
        topo_en="The remote unit takes the high-voltage DC from the cable, passes reverse-polarity and surge protection, and an isolated DC/DC stage delivers 12/24/48/110/220 V to cameras, RRUs, switches and lighting. The wide input range keeps output stable after line drop.",
        apps=["隧道摄像机与情报板", "基站 RRU 与传输设备", "管廊传感器与照明", "野外监控立杆"],
        apps_en=["Tunnel cameras and VMS", "RRU and transmission equipment", "Tunnel sensors and lighting", "Remote CCTV poles"],
    ),
    dict(
        code="YS", cat="booster", cn="远端升压器", en="Remote Booster",
        volt=[500, 600, 700, 800],
        pow=[0.5, 1, 2, 3, 5],
        rise=25,
        ine="DC 280–600 V",
        ine_en="DC 280–600 V",
        topo="用于超长距离或线径不足的场合：在电缆中段把电压再抬升一档，降低线路电流与压降，末端仍由远端降压机取电。升压器与局端共用同一套监测协议。",
        topo_en="For very long runs or undersized cable: a mid-point stage lifts the voltage one step to cut line current and drop, while the far end still uses a standard step-down unit. It shares the same monitoring protocol as the local end.",
        apps=["10 km 以上隧道群", "线径受限的既有电缆改造", "山区与海岛长距离供电", "应急链路补强"],
        apps_en=["Tunnel groups beyond 10 km", "Retrofit on existing thin cable", "Mountain and island links", "Emergency link reinforcement"],
    ),
    dict(
        code="SD", cat="tunnel", cn="隧道远供成套系统", en="Tunnel Remote-Supply System",
        volt=[400, 540, 600, 800],
        pow=[3, 5, 8, 10, 15, 20, 30],
        rise=20,
        ine="AC 380 V 三相",
        ine_en="AC 380 V three-phase",
        topo="成套交付：局端柜（含进线、计量、防雷、监测）+ 远端箱 + 电缆接头与接地组件，按隧道分区与灯具/摄像机回路配置，出厂完成联调与带载测试。",
        topo_en="Delivered as a system: local-end cabinet (incomer, metering, SPD, monitoring) plus remote boxes, cable joints and earthing kit, configured per tunnel zone and lighting/CCTV circuits, factory-tested under load.",
        apps=["公路隧道", "铁路隧道", "城市地下道路", "地铁区间与车站通道"],
        apps_en=["Road tunnels", "Railway tunnels", "Urban underground roads", "Metro sections"],
    ),
    dict(
        code="JZ", cat="base-station", cn="基站远供系统", en="Base-Station Remote Supply",
        volt=[280, 400, 540, 600],
        pow=[1, 2, 3, 5, 8, 10],
        rise=18,
        ine="AC 220 V 单相",
        ine_en="AC 220 V single-phase",
        topo="面向 5G/4G 拉远站：局端装在机房或综合柜内，利用原有光缆中的铜线或市话电缆，把直流送到塔下远端机，替代本地市电引入，解决取电难与电费结算问题。",
        topo_en="For 5G/4G remote sites: the local end sits in the equipment room, feeds DC over copper pairs in the existing fibre cable or telecom cable to a unit at the tower, replacing a new utility connection.",
        apps=["5G 拉远站", "山区与海岛基站", "路灯杆/监控杆基站", "室分与微站"],
        apps_en=["5G remote radio sites", "Mountain and island sites", "Pole-mounted small cells", "Indoor distribution"],
    ),
    dict(
        code="JK", cat="cctv", cn="监控远供系统", en="CCTV Remote Supply",
        volt=[280, 400, 540, 600],
        pow=[0.3, 0.5, 1, 2, 3, 5],
        rise=18,
        ine="AC 220 V 单相",
        ine_en="AC 220 V single-phase",
        topo="一台局端带多路远端：局端把交流变成高压直流，沿监控杆之间的电缆串行送出，每个立杆配一台远端机给摄像机、补光灯与交换机供电，省去每根杆单独报装。",
        topo_en="One local end feeds many remote units: AC is converted to high-voltage DC and sent along the pole-to-pole cable, with a remote unit at each pole powering camera, illuminator and switch.",
        apps=["高速公路监控", "城市道路监控", "园区与厂区监控", "水利与河道监测"],
        apps_en=["Highway CCTV", "Urban road CCTV", "Campus and plant CCTV", "Waterway monitoring"],
    ),
    dict(
        code="FL", cat="protection", cn="远供防雷与监测单元", en="Surge & Monitoring Unit",
        volt=[400, 540, 600],
        pow=[0.05, 0.1, 0.2, 0.5],
        rise=10,
        ine="DC 280–800 V",
        ine_en="DC 280–800 V",
        topo="串联在远供回路中的防雷与监测单元：三级 SPD 泄放感应雷电流，内置电压/电流采样与绝缘监测，通过 RS485 或干接点上报告警，支持故障区段定位。",
        topo_en="A series unit in the remote-supply loop: three-stage SPD divert induced surge current, with voltage/current sampling and insulation monitoring reported over RS485 or dry contacts for fault-section location.",
        apps=["雷暴高发区线路", "长距离干线与分支点", "无人值守站点", "既有线路加装监测"],
        apps_en=["High-lightning areas", "Long trunks and branch points", "Unattended sites", "Monitoring retrofit"],
    ),
]

# 环境/防护配置变体（在同一电气平台上按现场条件派生）
CONFIGS = [
    dict(key="S", cn="标准型", en="Standard", tmin=-25, tmax=55, ip="IP54", coat="喷塑", coat_en="powder coated"),
    dict(key="L", cn="低温型", en="Low-temperature", tmin=-40, tmax=55, ip="IP54", coat="低温喷塑", coat_en="low-temp coating"),
    dict(key="F", cn="防腐型", en="Anti-corrosion", tmin=-25, tmax=60, ip="IP55", coat="C5-M 重防腐", coat_en="C5-M coating"),
    dict(key="H", cn="高原型", en="High-altitude", tmin=-30, tmax=50, ip="IP55", coat="抗紫外喷塑", coat_en="UV-stable coating"),
    dict(key="D", cn="双路热备型", en="Dual-redundant", tmin=-25, tmax=55, ip="IP55", coat="喷塑", coat_en="powder coated"),
]

VOLT_CODE = {280: "280", 320: "320", 400: "400", 500: "500", 540: "540", 600: "600",
             700: "700", 800: "800", 12: "12", 24: "24", 48: "48", 110: "110", 220: "220"}


def current_of(p_kw, v):
    i = p_kw * 1000.0 / v
    if i >= 1000:
        return int(round(i / 100) * 100)
    if i >= 100:
        return int(round(i / 10) * 10)
    return round(i, 1) if i < 10 else int(round(i))


def cooling_of(i):
    return "风冷" if i < 60 else ("强制风冷" if i < 200 else "水冷")


def cooling_en(x):
    return {"风冷": "air-cooled", "强制风冷": "forced-air", "水冷": "water-cooled"}.get(x, x)


def structure_of(p_kw, code):
    if code in ("YD", "FL") and p_kw <= 0.5:
        return "壁挂/抱杆式机箱"
    if code in ("YD", "JK", "JZ") and p_kw <= 3:
        return "户外机箱（落地/抱杆两用）"
    if p_kw <= 3:
        return "19 英寸机架式（2U–4U）"
    if p_kw <= 10:
        return "落地式机柜（带脚轮）"
    return "落地式动力柜（前后开门）"


def structure_en(x):
    if "壁挂" in x:
        return "wall/pole-mount enclosure"
    if "户外机箱" in x:
        return "outdoor enclosure (floor or pole)"
    if "机架" in x:
        return "19-inch rack (2U–4U)"
    if "脚轮" in x:
        return "floor cabinet with castors"
    return "floor-standing power cabinet"


def tier_of(p_kw, code):
    if code in ("YD", "FL"):
        return ("末端小功率", "单杆/单点摄像机、RRU 与传感器供电") if p_kw <= 1 else ("多点末端", "多路末端负载与分支供电")
    if p_kw <= 3:
        return ("小功率", "单点补电、短距离链路与小型站点")
    if p_kw <= 10:
        return ("中功率", "单洞隧道、单站拉远与成组监控")
    return ("大功率", "长隧道、隧道群与多站集中供电")


def tier_en(p_kw, code):
    if code in ("YD", "FL"):
        return ("single point", "single pole, camera or RRU") if p_kw <= 1 else ("multi-point", "branched end loads")
    if p_kw <= 3:
        return ("small", "single point or short link")
    if p_kw <= 10:
        return ("medium", "single tunnel or site")
    return ("large", "long tunnel or tunnel group")


def volt_class(code, v):
    if code in ("YD",):
        return "末端直流（48 V 通信 / 24 V、12 V 监控）" if v <= 48 else "末端直流（110/220 V 设备）"
    if v <= 400:
        return "低压远供（≤400 V）"
    if v <= 600:
        return "中压远供（500–600 V）"
    return "高压远供（700–800 V）"


def volt_class_en(code, v):
    if code == "YD":
        return "end DC (48 V telecom / 24 V, 12 V CCTV)" if v <= 48 else "end DC (110/220 V equipment)"
    if v <= 400:
        return "low-voltage link (≤400 V)"
    if v <= 600:
        return "medium-voltage link (500–600 V)"
    return "high-voltage link (700–800 V)"


def build_products(site, total=1000):
    """按产品线均衡取型号：各线轮流取，凑满 total 个。"""
    per = {}
    for s in SERIES:
        rows = []
        for cfg in CONFIGS:
            for p_kw in s["pow"]:
                for v in s["volt"]:
                    i = current_of(p_kw, v)
                    cool = cooling_of(i)
                    model = f"NH-{s['code']}-{str(p_kw).replace('.', '')}K{VOLT_CODE[v]}{cfg['key']}"
                    rows.append(dict(
                        model=model, p=p_kw, v=v, i=i, cooling=cool,
                        structure=structure_of(p_kw, s["code"]),
                        series=dict(code=s["code"], cn=s["cn"], en=s["en"], volt=s["volt"], rise=s["rise"]),
                        cfg=cfg,
                        slug=model.lower() + ".html",
                    ))
        per[s["code"]] = rows
    out, idx = [], 0
    while len(out) < total:
        added = False
        for s in SERIES:
            rows = per[s["code"]]
            if idx < len(rows):
                out.append(rows[idx])
                added = True
                if len(out) >= total:
                    break
        if not added:
            break
        idx += 1
    return out


# ---------------------------------------------------------------- 单型号文案
def _fmt_i(i):
    return f"{i:,.0f}" if i >= 100 else f"{i:g}"


def product_content(p, site, company, lang="zh"):
    s = next(x for x in SERIES if x["code"] == p["series"]["code"])
    cfg = p["cfg"]
    tier, tier_desc = tier_of(p["p"], s["code"])
    vc = volt_class(s["code"], p["v"])
    i = p["i"]
    is_end = s["code"] == "YD"
    is_fl = s["code"] == "FL"
    ine = s["ine"] if lang == "zh" else s["ine_en"]
    cool = p["cooling"] if lang == "zh" else cooling_en(p["cooling"])
    struct = p["structure"] if lang == "zh" else structure_en(p["structure"])
    tmin, tmax = cfg["tmin"], cfg["tmax"]

    if lang == "zh":
        overview = [
            f"{p['model']} 是 {p['p']} kW / {p['v']} V 的{s['cn']}，额定输出电流 {_fmt_i(i)} A，"
            f"输入为 {ine}，{struct}，{cfg['cn']}（{tmin}～{tmax} ℃、{cfg['ip']}、{cfg['coat']}）。"
            f"适用于{tier_desc}。",
            f"该型号按额定连续工况设计，效率 ≥94%，输出电压调整率 ≤±1%，输出纹波 ≤1%（RMS）。"
            f"型号尾缀 {cfg['key']} 表示环境与防护配置，电气平台与同系列的其它配置一致，仅柜体、涂层与温控策略不同。",
        ]
        params = [
            ("型号", p["model"]),
            ("产品线", s["cn"]),
            ("额定功率", f"{p['p']} kW"),
            ("输入", ine),
            ("额定输出电压", f"{p['v']} V DC"),
            ("额定输出电流", f"{_fmt_i(i)} A"),
            ("输出电压范围", f"{int(p['v']*0.9)}–{int(p['v']*1.1)} V（可调）" if not is_end else f"{p['v']} V ±10%（宽输入）"),
            ("效率", "≥94%（额定点）" if not is_end else "≥92%（额定点）"),
            ("功率因数", "≥0.98（带 PFC）" if not is_end else "—"),
            ("输出纹波", "≤1%（RMS）"),
            ("电压调整率", "≤±1%"),
            ("工作温度", f"{tmin}～{tmax} ℃"),
            ("防护等级", cfg["ip"]),
            ("冷却方式", p["cooling"]),
            ("结构", struct),
            ("绝缘强度", "输入–输出 3 kV AC/1 min；输出–外壳 1.5 kV AC/1 min"),
            ("保护", "过压、欠压、过流、短路、过温、防反接、防雷（20 kA）"),
            ("通信", "RS485 / Modbus-RTU，可选 SNMP 与 4G 模块"),
            ("MTBF", "≥80,000 h（40 ℃ 满载）"),
            ("参考重量", f"{round(6 + p['p']*1.6 + (12 if s['code']=='SD' else 0), 1)} kg"),
        ]
        principle = [
            s["topo"],
            f"该型号输出 {p['v']} V 直流，输出电流 {_fmt_i(i)} A，对应线路侧的传输距离与线径按压降核算："
            f"允许压降取 5%–10%，则允许回路电阻 R ≤ {round(p['v']*0.07/i, 2)} Ω（按 7% 计）。"
            f"以铜芯电缆 0.0175 Ω·mm²/m 计算，2×4 mm² 电缆可支持约 "
            f"{round(p['v']*0.07/i/0.0175/2*4/1000, 1)} km，2×6 mm² 约 "
            f"{round(p['v']*0.07/i/0.0175/2*6/1000, 1)} km；实际工程再按接头与温度系数留 10% 余量。",
        ]
        design = [
            f"柜内按功能分腔：输入配电与防雷、功率变换、控制与监测三区分离，强弱电走线分槽。"
            f"{cfg['cn']}采用{cfg['coat']}处理，柜体 1.5 mm 冷轧钢板折弯，门板加装密封条，达到 {cfg['ip']}。",
            f"功率级采用模块化设计，{p['p']} kW 由 "
            f"{max(1, round(p['p']/5))} 个功率单元并联组成，任一单元故障时可降额运行并上报告警，"
            f"更换单元不需要整柜断电（需先切至检修旁路）。",
        ]
        apps = [
            f"{s['apps'][0]}：{p['p']} kW 容量可覆盖 {tier_desc}，输出 {p['v']} V 便于在既有电缆上长距离传输，"
            f"末端由远端机降到 48 V 或 24 V 供设备使用。",
            f"{s['apps'][1]}：需要多路末端时，可在输出侧加分支配电与熔断保护，单路故障不影响其它回路。",
        ]
        select = [
            f"先定功率：按末端负载总功率 ÷ 0.92（含线路与变换损耗）核算，再留 1.2 倍余量。本型号 {p['p']} kW "
            f"对应末端负载约 {round(p['p']*0.92/1.2, 1)} kW。",
            f"再定电压：{vc}。距离越远、线径越小，越应选高电压档以降低电流与压降。",
            f"最后定配置：户外或高温环境选 F/H 配置，严寒地区选 L 配置；沿海与工业区优先 F 防腐。",
            "保护与计量：局端须配进线断路器、SPD 与绝缘监测；末端配熔断器或小型断路器，按回路单独计量。",
        ]
        install = [
            "安装前核对铭牌与订单配置，测量输入/输出端子绝缘，确认接地端子与柜体等电位连接。",
            "输出电缆按峰值电流选截面，接头压接后测接触电阻（≤20 μΩ），并在电缆两端挂牌标注极性与电压等级。",
            "上电顺序：空载送电 → 核对输出电压 → 带 30% 假负载 → 带 60% → 满载，逐级记录电压、电流与温升。",
            "投运后每季度检查防雷模块状态窗、滤网积尘与端子紧固；雷雨季前测试接地电阻（≤4 Ω）。",
        ]
        faqs = [
            (f"{p['model']} 能带多远的线路？",
             f"按 7% 允许压降、2×4 mm² 铜缆估算约 {round(p['v']*0.07/i/0.0175/2*4/1000, 1)} km；"
             f"若线径提到 2×6 mm² 约 {round(p['v']*0.07/i/0.0175/2*6/1000, 1)} km。实际距离还要扣除接头与温度影响，建议留 10% 余量。"),
            (f"{p['p']} kW 的局端能带几台远端机？",
             f"按末端单台 0.3 kW 估算，理论上限约 {int(p['p']*0.92/0.3)} 台；工程上按同时使用系数 0.8 折算，"
             f"建议不超过 {int(p['p']*0.92/0.3*0.8)} 台，并保证单路熔断器与线径匹配。"),
            ("型号尾缀 S / L / F / H 有什么区别？",
             "只影响环境适应性与柜体工艺：S 标准、L 低温（-40 ℃ 启动）、F 防腐（C5-M 涂层）、H 高原（降额与抗紫外），电气参数完全一致。"),
            ("能不能直接替换原有的交流引入？",
             "可以，但需核算原有点位的负载功率与电缆条件；若原有电缆线径不足，建议提高输出电压档或加装远端升压器。"),
        ]
        key_summary = (f"{p['model']}：{p['p']} kW / {p['v']} V 直流{s['cn']}，额定电流 {_fmt_i(i)} A，"
                       f"效率 ≥94%，{p['cooling']}，{cfg['ip']}，工作温度 {tmin}～{tmax} ℃，"
                       f"支持 RS485/Modbus 监测，适用于{tier_desc}。")
    else:
        overview = [
            f"The {p['model']} is a {p['p']} kW / {p['v']} V {s['en'].lower()} rated {_fmt_i(i)} A, "
            f"fed from {ine}, built as a {struct} in {cfg['en'].lower()} configuration "
            f"({tmin} to {tmax} °C, {cfg['ip']}, {cfg['coat_en']}).",
            f"Continuous-duty design with ≥94% efficiency, ±1% line regulation and ≤1% RMS ripple. "
            f"The suffix {cfg['key']} denotes environmental and enclosure options; the electrical platform is shared within the series.",
        ]
        params = [
            ("Model", p["model"]),
            ("Product line", s["en"]),
            ("Rated power", f"{p['p']} kW"),
            ("Input", ine),
            ("Rated output", f"{p['v']} V DC"),
            ("Rated current", f"{_fmt_i(i)} A"),
            ("Output range", f"{int(p['v']*0.9)}–{int(p['v']*1.1)} V adjustable"),
            ("Efficiency", "≥94% at rated load"),
            ("Power factor", "≥0.98 with PFC"),
            ("Ripple", "≤1% RMS"),
            ("Regulation", "≤±1%"),
            ("Operating temperature", f"{tmin} to {tmax} °C"),
            ("Ingress protection", cfg["ip"]),
            ("Cooling", cool),
            ("Enclosure", struct),
            ("Dielectric strength", "3 kV AC input-output, 1.5 kV AC output-case, 1 min"),
            ("Protection", "OVP, UVP, OCP, short circuit, OTP, reverse polarity, 20 kA surge"),
            ("Monitoring", "RS485 / Modbus-RTU, optional SNMP and 4G"),
            ("MTBF", "≥80,000 h at 40 °C full load"),
        ]
        principle = [
            s["topo_en"],
            f"At {p['v']} V and {_fmt_i(i)} A the allowable loop resistance for a 7% drop is {round(p['v']*0.07/i, 2)} Ω, "
            f"which corresponds to roughly {round(p['v']*0.07/i/0.0175/2*4/1000, 1)} km on 2×4 mm² copper or "
            f"{round(p['v']*0.07/i/0.0175/2*6/1000, 1)} km on 2×6 mm².",
        ]
        design = [
            f"Three separated compartments (incomer and SPD, power stage, control and monitoring) with segregated cable routes. "
            f"1.5 mm cold-rolled steel, gasketed doors, {cfg['ip']} rated, {cfg['coat_en']} finish.",
            f"The power stage is modular: {p['p']} kW is built from {max(1, round(p['p']/5))} parallel units, so a single failure degrades output and raises an alarm instead of dropping the load.",
        ]
        apps = [
            f"{s['apps_en'][0]}: {p['p']} kW covers {tier_en(p['p'], s['code'])[1]}, with {p['v']} V DC suitable for long runs on existing cable.",
            f"{s['apps_en'][1]}: branch distribution and fusing can be added on the output side so one fault does not affect other circuits.",
        ]
        select = [
            f"Size by power first: end load ÷ 0.92 × 1.2 margin. This model supports about {round(p['p']*0.92/1.2, 1)} kW of end load.",
            f"Then by voltage: {volt_class_en(s['code'], p['v'])}. Longer runs or thinner cable call for a higher voltage class.",
            "Then by configuration: F/H for outdoor or hot sites, L for severe cold, F for coastal and industrial atmospheres.",
            "Protection and metering: incomer breaker, SPD and insulation monitoring at the local end; fuses or MCBs per branch at the far end.",
        ]
        install = [
            "Check nameplate and options, megger input and output terminals, bond the enclosure to earth.",
            "Size output cable for peak current, crimp and verify joint resistance (≤20 μΩ), label polarity and voltage at both ends.",
            "Energise in steps: no load, 30%, 60%, 100%, recording voltage, current and temperature at each step.",
            "Quarterly checks on SPD status windows, filter dust and terminal torque; measure earth resistance (≤4 Ω) before the lightning season.",
        ]
        faqs = [
            (f"How far can the {p['model']} reach?",
             f"About {round(p['v']*0.07/i/0.0175/2*4/1000, 1)} km on 2×4 mm² copper at a 7% drop, or "
             f"{round(p['v']*0.07/i/0.0175/2*6/1000, 1)} km on 2×6 mm²."),
            (f"How many remote units can one {p['p']} kW local end feed?",
             f"Up to about {int(p['p']*0.92/0.3*0.8)} units at 0.3 kW each with an 0.8 diversity factor."),
            ("What do the S / L / F / H suffixes mean?",
             "Environmental options only: standard, low temperature (-40 °C), C5-M anti-corrosion and high altitude."),
        ]
        key_summary = (f"{p['model']}: {p['p']} kW / {p['v']} V DC {s['en'].lower()}, {_fmt_i(i)} A, ≥94% efficiency, "
                       f"{cool}, {cfg['ip']}, {tmin} to {tmax} °C, RS485/Modbus monitoring.")

    return dict(overview=overview, params=params, principle=principle, design=design, apps=apps,
                select=select, install=install, faqs=faqs, tier=tier, tier_en=tier_en(p["p"], s["code"])[0],
                vc=vc, freq=("开关频率 25–65 kHz，输出纹波 ≤1%" if lang == "zh" else "25–65 kHz switching, ≤1% ripple"),
                duty=("连续 100% / 短时 110%" if lang == "zh" else "100% continuous / 110% short time"),
                key_summary=key_summary)


FAQ_POOL = {s["code"]: product_content(dict(model="X", p=s["pow"][0], v=s["volt"][0],
                                             i=current_of(s["pow"][0], s["volt"][0]),
                                             cooling="风冷", structure="机柜",
                                             series=dict(code=s["code"], cn=s["cn"], en=s["en"], volt=s["volt"], rise=s["rise"]),
                                             cfg=CONFIGS[0]), None, CO, "zh")["faqs"]
            for s in SERIES}


FAQ_POOL_EN = {s["code"]: product_content(dict(model="X", p=s["pow"][0], v=s["volt"][0],
                                                i=current_of(s["pow"][0], s["volt"][0]),
                                                cooling="风冷", structure="机柜",
                                                series=dict(code=s["code"], cn=s["cn"], en=s["en"], volt=s["volt"], rise=s["rise"]),
                                                cfg=CONFIGS[0]), None, CO, "en")["faqs"]
               for s in SERIES}
