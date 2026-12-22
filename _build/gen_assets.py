# -*- coding: utf-8 -*-
"""用用户提供的远供产品实拍抠图自动生成站点配图：
- p/<sid>.webp   900x675 浅色产品卡图（列表/首页卡片、og）
- b/<sid>.webp   900x675 深蓝工业风 banner 图（产品页/栏目页）
- hero-hall.webp 1600x1200 首页 Hero：深蓝工业风 + 远供整柜产品组合
- hall-line.webp 1600x1200 资讯/关于页用图（机架式与远端机组合）
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(BASE, "assets", "img")
CUT = os.path.join(IMG, "cut")
OUTP, OUTB = os.path.join(IMG, "p"), os.path.join(IMG, "b")
for d in (OUTP, OUTB):
    os.makedirs(d, exist_ok=True)

W, H = 900, 675


def cut(name):
    return Image.open(os.path.join(CUT, name + ".webp")).convert("RGBA")


def vgrad(size, top, bottom):
    w, h = size
    t = np.linspace(0, 1, h)[:, None]
    arr = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        arr[:, :, i] = top[i] + (bottom[i] - top[i]) * t
    return Image.fromarray(arr.astype(np.uint8))


def radial(size, center, radius, color, strength=1.0):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** 2 * strength
    layer = np.zeros((h, w, 4), np.uint8)
    layer[:, :, 0], layer[:, :, 1], layer[:, :, 2] = color
    layer[:, :, 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(layer, "RGBA")


def grid_overlay(size, color, step=45):
    g = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    w, h = size
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=color)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=color)
    return g


def fit(im, bw, bh):
    s = min(bw / im.width, bh / im.height)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def soft_shadow(size, box, blur=26, alpha=120, color=(2, 8, 16)):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse(box, fill=alpha)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    sh = Image.new("RGBA", size, color + (0,))
    sh.putalpha(m)
    return sh


def compose(sid, cutname, dark=True):
    if dark:
        bg = vgrad((W, H), (8, 22, 40), (18, 46, 78)).convert("RGBA")
        bg = Image.alpha_composite(bg, radial((W, H), (W * .72, H * .44), W * .60, (22, 160, 200), .45))
        bg = Image.alpha_composite(bg, grid_overlay((W, H), (120, 205, 230, 26)))
    else:
        bg = vgrad((W, H), (246, 249, 253), (219, 229, 241)).convert("RGBA")
        bg = Image.alpha_composite(bg, radial((W, H), (W * .5, H * .42), W * .62, (255, 255, 255), .95))
        bg = Image.alpha_composite(bg, grid_overlay((W, H), (110, 140, 175, 22)))
    prod = fit(cut(cutname), int(W * .78), int(H * .78))
    px, py = (W - prod.width) // 2, int(H * .93 - prod.height)
    if dark:
        bg = Image.alpha_composite(bg, radial((W, H), (px + prod.width // 2, py + prod.height // 2),
                                             prod.width * .62, (80, 210, 235), .32))
        bg = Image.alpha_composite(bg, soft_shadow((W, H), (px + prod.width * .10, py + prod.height * .93,
                                                             px + prod.width * .90, py + prod.height * 1.02),
                                                   blur=26, alpha=175))
    else:
        bg = Image.alpha_composite(bg, soft_shadow((W, H), (px + prod.width * .12, py + prod.height * .93,
                                                             px + prod.width * .88, py + prod.height * 1.02),
                                                   blur=22, alpha=95, color=(60, 80, 105)))
    bg.paste(prod, (px, py), prod)
    out = OUTB if dark else OUTP
    bg.convert("RGB").save(os.path.join(out, sid + ".webp"), "WEBP", quality=86, method=6)


# series -> 功率档 -> 实拍图（p 编号对应文档内图片序号）
POOL = {
    "JG": {  # 局端电源发生器：整柜
        "small": ["p5", "p7", "p12"],
        "mid":   ["p7", "p8", "p5"],
        "high":  ["p5", "p8", "p12"],
        "max":   ["p8", "p5", "p12"],
    },
    "YD": {  # 远端降压电源：户外柜 / 机箱
        "small": ["p2", "p10", "p14"],
        "mid":   ["p2", "p9", "p14"],
        "high":  ["p9", "p14", "p2"],
        "max":   ["p16", "p15", "p14"],
    },
    "YS": {  # 远端升压器：散热器机箱
        "small": ["p4", "p6", "p11"],
        "mid":   ["p6", "p4", "p11"],
        "high":  ["p6", "p4", "p16"],
        "max":   ["p15", "p16", "p6"],
    },
    "SD": {  # 隧道远供成套：柜内成套 / 组合柜
        "small": ["p16", "p15", "p13"],
        "mid":   ["p15", "p16", "p13"],
        "high":  ["p13", "p8", "p16"],
        "max":   ["p13", "p8", "p5"],
    },
    "JZ": {  # 基站远供：机架式 / 小型柜
        "small": ["p11", "p3", "p10"],
        "mid":   ["p3", "p11", "p2"],
        "high":  ["p5", "p7", "p2"],
        "max":   ["p8", "p5", "p7"],
    },
    "JK": {  # 监控远供：户外小柜
        "small": ["p10", "p14", "p2"],
        "mid":   ["p14", "p9", "p10"],
        "high":  ["p9", "p15", "p14"],
        "max":   ["p16", "p15", "p13"],
    },
    "FL": {  # 防雷与监测单元：机架/柜内
        "small": ["p11", "p16", "p13"],
        "mid":   ["p16", "p11", "p13"],
        "high":  ["p13", "p15", "p16"],
        "max":   ["p13", "p15", "p8"],
    },
}


def build_pool():
    made = 0
    for series, tiers in POOL.items():
        for tier, cuts in tiers.items():
            for i, c in enumerate(cuts):
                if not os.path.exists(os.path.join(CUT, c + ".webp")):
                    print("skip missing", c)
                    continue
                sid = f"{series.lower()}-{tier}-{i+1}"
                compose(sid, c, dark=False)
                compose(sid, c, dark=True)
                made += 2
    print("composed", made)


def paste_product(canvas, cname, bw, bh, pos, glow=True):
    p = fit(cut(cname), bw, bh)
    x, y = pos
    if glow:
        canvas = Image.alpha_composite(canvas, radial(canvas.size, (x + p.width // 2, y + p.height // 2),
                                                      p.width * .9, (40, 170, 205), .30))
    canvas = Image.alpha_composite(canvas, soft_shadow(canvas.size,
                                                       (x + p.width * .10, y + p.height * .94,
                                                        x + p.width * .90, y + p.height * 1.03),
                                                       blur=30, alpha=185))
    canvas.paste(p, (x, y), p)
    return canvas


def hero():
    W2, H2 = 1600, 1200
    BASE_Y = 1090
    canvas = vgrad((W2, H2), (6, 18, 34), (13, 38, 66)).convert("RGBA")
    canvas = Image.alpha_composite(canvas, radial((W2, H2), (1150, 520), 920, (16, 90, 130), .60))
    canvas = Image.alpha_composite(canvas, grid_overlay((W2, H2), (110, 195, 220, 24), 56))
    # 地面反光
    floor = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    d = ImageDraw.Draw(floor)
    d.rectangle([0, BASE_Y, W2, BASE_Y + 6], fill=(70, 190, 220, 40))
    canvas = Image.alpha_composite(canvas, floor.filter(ImageFilter.GaussianBlur(3)))

    def place(name, height, x, glow=True, maxw=560):
        nonlocal canvas
        p = fit(cut(name), maxw, height)
        x = int(x - p.width / 2)
        y = BASE_Y - p.height
        canvas = Image.alpha_composite(canvas, soft_shadow(
            (W2, H2), (x + p.width * .06, y + p.height * .96, x + p.width * .94, y + p.height * 1.02),
            blur=26, alpha=190))
        if glow:
            canvas = Image.alpha_composite(canvas, radial(
                (W2, H2), (x + p.width // 2, y + p.height // 2), p.width * .85, (40, 175, 210), .26))
        canvas.paste(p, (x, y), p)

    place("p2", 470, 330, maxw=430)    # 远端户外柜
    place("p7", 760, 780, maxw=470)    # 局端整柜（主）
    place("p8", 860, 1200, maxw=520)   # 局端大功率柜
    place("p3", 230, 1480, maxw=380)   # 机架式

    dark = Image.new("RGBA", (W2, H2), (3, 10, 20, 0))
    yy, xx = np.mgrid[0:H2, 0:W2]
    a = np.clip(0.06 + 0.30 * (xx / W2) ** 1.8, 0, 0.40)
    dark.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    canvas = Image.alpha_composite(canvas, dark)
    canvas.convert("RGB").save(os.path.join(IMG, "hero-hall.webp"), "WEBP", quality=88, method=6)

    canvas = vgrad((W2, H2), (12, 26, 44), (24, 52, 84)).convert("RGBA")
    canvas = Image.alpha_composite(canvas, radial((W2, H2), (760, 620), 1000, (18, 100, 140), .45))
    canvas = Image.alpha_composite(canvas, grid_overlay((W2, H2), (110, 195, 220, 20), 56))
    BASE_Y = 1010
    place("p3", 260, 420, maxw=520)
    place("p6", 300, 880, maxw=460)
    place("p9", 360, 1280, maxw=420)
    canvas.convert("RGB").save(os.path.join(IMG, "hall-line.webp"), "WEBP", quality=86, method=6)
    print("hero + hall done")


if __name__ == "__main__":
    build_pool()
    hero()
