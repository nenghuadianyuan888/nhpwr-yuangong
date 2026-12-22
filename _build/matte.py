# -*- coding: utf-8 -*-
"""对本项目用户提供的远供产品实拍图做抠图（去背景），输出透明 WebP 到 assets-img-cut/。
策略：先用四边中位色做 tolerance 洪泛填充得到背景掩膜，羽化后裁边缩放。
"""
import os, json
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(BASE), "assets-from-docx")
OUT = os.path.join(BASE, "assets", "img", "cut")
WORK = 420


def border_color(arr):
    b = np.concatenate([arr[0, :, :3], arr[-1, :, :3], arr[:, 0, :3], arr[:, -1, :3]])
    return np.median(b, axis=0)


def flood_bg(small, tol):
    h, w = small.shape[:2]
    bgc = border_color(small)
    d = np.sqrt(((small[:, :, :3].astype(np.float32) - bgc) ** 2).sum(axis=2))
    cand = d < tol
    mask = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if cand[y, x] and not mask[y, x]:
                mask[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if cand[y, x] and not mask[y, x]:
                mask[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and cand[ny, nx] and not mask[ny, nx]:
                mask[ny, nx] = True; q.append((ny, nx))
    return mask, bgc


def process(path, name, tol=46):
    im = Image.open(path)
    rgba = im.convert("RGBA")
    a = np.array(rgba)
    alpha = a[:, :, 3]
    small_im = im.convert("RGB")
    w, h = small_im.size
    sc = WORK / max(w, h)
    sm = np.array(small_im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS))
    mask, bgc = flood_bg(sm, tol)
    cov = mask.mean()
    if cov < 0.10 or cov > 0.96:
        return None
    m = Image.fromarray((mask * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)
    m = m.filter(ImageFilter.GaussianBlur(max(1.0, w / 400)))
    al = 1.0 - np.array(m).astype(np.float32) / 255.0
    al = np.clip((al - 0.25) / 0.5, 0, 1)
    newa = np.clip(alpha.astype(np.float32) * al, 0, 255).astype(np.uint8)
    # 去掉孤立小前景块（背景残留）
    from scipy import ndimage as ndi
    lab, n = ndi.label(newa > 40)
    if n > 1:
        sizes = ndi.sum(newa > 40, lab, range(1, n + 1))
        big = int(np.argmax(sizes)) + 1
        keep = np.isin(lab, [big] + [i + 1 for i, sz in enumerate(sizes) if sz > sizes.max() * 0.05])
        newa = np.where(keep, newa, 0).astype(np.uint8)
    fg = Image.fromarray(np.dstack([a[:, :, 0], a[:, :, 1], a[:, :, 2], newa]), "RGBA")
    bb = Image.fromarray(newa).getbbox()
    if bb:
        fg = fg.crop(bb)
    w, h = fg.size
    if max(w, h) > 900:
        s = 900 / max(w, h)
        fg = fg.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
    os.makedirs(OUT, exist_ok=True)
    fg.save(os.path.join(OUT, name + ".webp"), "WEBP", quality=88, method=6)
    return dict(name=name, src=os.path.basename(path), size=list(fg.size), cov=round(float(cov), 3))


if __name__ == "__main__":
    files = sorted([f for f in os.listdir(SRC) if f.lower().endswith((".png", ".jpg", ".jpeg"))],
                   key=lambda x: int("".join(c for c in x if c.isdigit()) or 0))
    logs = []
    for f in files:
        n = "p" + "".join(c for c in f if c.isdigit())
        try:
            r = process(os.path.join(SRC, f), n)
        except Exception as e:
            r = None
            print("ERR", f, e)
        if r:
            logs.append(r)
    json.dump(logs, open(os.path.join(OUT, "index.json"), "w"), ensure_ascii=False, indent=1)
    print("cutouts:", len(logs), "of", len(files))
    for r in logs:
        print(r["name"], r["size"], r["cov"])
