# -*- coding: utf-8 -*-
"""站点配置：nhpwr.com 十站群之一 —— yuangong（远距离供电 / 直流远供）。"""

COMPANY = {
    "name": "济南能华机电设备有限公司",
    "short": "能华机电",
    "en": "Jinan Nenghua Electromechanical Equipment Co., Ltd.",
    "addr": "济南市高新区联合财富广场1号楼1506",
    "tel": "0531-68684888",
    "mobile": "18766446695",
    "whatsapp": "+8618766446695",
    "email": "18766446695@163.com",
    "wechat": "18766446695",
    "postcode": "250101",
    "lat": 36.6786,
    "lng": 117.1298,
    "hours": "周一至周六 08:30–18:00",
    "addr_en": "Room 1506, Building 1, Lianhe Caifu Plaza, High-tech Zone, Jinan, Shandong, China",
    "hours_en": "Mon–Sat 08:30–18:00 (CST)",
}

SITES = [
    {
        "sub": "yuangong",
        "cn_name": "远距离供电系统",
        "head": "远距离供电系统",
        "title_kw": ["远距离供电系统", "直流远供", "远供电源", "局端电源", "远端降压电源",
                     "隧道远供", "基站远供", "直流远距离供电设备"],
        "en_head": "Long-Distance DC Remote Power Supply",
        "accent": "#17b8c8",
        "accent2": "#0e8aa0",
        "hero_style": "grid",
        "card": "spec",
        "intro": "局端升压、电缆传输、远端降压的直流远供系统：280–800 V 链路、0.3–30 kW 容量，覆盖公路与铁路隧道、5G 基站拉远、高速监控、综合管廊、矿山与海岛站点。",
        "intro_en": "Local-end step-up, cable transmission and remote step-down: 280–800 V links from 0.3 to 30 kW for road and rail tunnels, 5G remote sites, highway CCTV, utility tunnels, mines and island sites.",
    },
]


def get_site(sub):
    for s in SITES:
        if s["sub"] == sub:
            return s
    raise KeyError(sub)
