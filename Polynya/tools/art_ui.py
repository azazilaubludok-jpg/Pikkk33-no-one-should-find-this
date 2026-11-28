# -*- coding: utf-8 -*-
"""Интерфейс: текстбокс, кнопки, рамки, карта маршрутов, кодовый замок, бумага, снежинки, иконка."""

import os
import numpy as np
from PIL import Image
from artlib import *  # noqa

FONT_SANS_B = "/usr/share/fonts/truetype/ibm-plex/IBMPlexSans-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/ibm-plex/IBMPlexSans-Regular.ttf"
FONT_MONO = "/usr/share/fonts/truetype/ibm-plex/IBMPlexMono-Regular.ttf"

TEAL = "#4fd8c4"


def rounded(w, h, r, ss=4, inset=0):
    def fn(d, s):
        d.rounded_rectangle([inset * s, inset * s, (w - inset) * s - 1, (h - inset) * s - 1], radius=r * s, fill=255)
    return mask_draw(w, h, fn, ss)


def rounded_ring(w, h, r, t, ss=4):
    outer = rounded(w, h, r, ss)
    inner = rounded(w, h, max(1, r - t), ss, inset=t)
    return np.clip(outer - inner, 0, 1)


def save_rgba(col, a, path, dither=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save_png(np.clip(col, 0, 1), path, np.clip(a, 0, 1), dither=dither)


# ------------------------------------------------------------------ текстбокс и рамки

def textbox(path, w=1920, h=278):
    yy = np.mgrid[0:h, 0:w][0].astype(np.float32)
    xx = np.mgrid[0:h, 0:w][1].astype(np.float32)
    a = smoothstep(0, 80, yy) * 0.86
    col = vgrad(w, h, [(0, "#0a1426"), (1, "#050a14")])
    # тонкая линия-сияние
    line = np.exp(-((yy - 44) / 1.2) ** 2) * np.exp(-((xx - w / 2) / (w * 0.32)) ** 2)
    col = col * (1 - line[:, :, None]) + rgb(TEAL)[None, None, :] * line[:, :, None]
    a = np.maximum(a, line * 0.65)
    save_rgba(col, a, path)


def namebox(path, w=360, h=62):
    a = rounded(w, h, 12) * 0.9
    col = np.zeros((h, w, 3), np.float32)
    col[:] = rgb("#0b1830")
    ring = rounded_ring(w, h, 12, 2)
    col = col * (1 - ring[:, :, None]) + rgb("#2e6f74")[None, None, :] * ring[:, :, None]
    bar = np.zeros((h, w), np.float32)
    bar[10:h - 10, 10:15] = 1
    col = col * (1 - bar[:, :, None]) + rgb(TEAL)[None, None, :] * bar[:, :, None]
    save_rgba(col, np.maximum(a, ring), path)


def choice_button(path, hover, w=1185, h=84):
    a = rounded(w, h, 10)
    xx = np.mgrid[0:h, 0:w][1].astype(np.float32)
    edge = np.exp(-((xx - w / 2) / (w * 0.42)) ** 4)
    if hover:
        col = hgrad(w, h, [(0, "#0d2a33"), (0.5, "#12404a"), (1, "#0d2a33")])
        ring = rounded_ring(w, h, 10, 2)
        col = col * (1 - ring[:, :, None]) + rgb(TEAL)[None, None, :] * ring[:, :, None]
        alpha = np.maximum(a * (0.55 + 0.35 * edge), ring * 0.95)
    else:
        col = hgrad(w, h, [(0, "#081222"), (0.5, "#0c1a30"), (1, "#081222")])
        ring = rounded_ring(w, h, 10, 2)
        col = col * (1 - ring[:, :, None]) + rgb("#2a4a66")[None, None, :] * ring[:, :, None]
        alpha = np.maximum(a * (0.45 + 0.35 * edge), ring * 0.6)
    save_rgba(col, alpha, path)


def frame(path, w=600, h=300, border="#2e6f74", fill="#081426", fa=0.94):
    a = rounded(w, h, 18) * fa
    col = np.zeros((h, w, 3), np.float32)
    col[:] = rgb(fill)
    ring = rounded_ring(w, h, 18, 2)
    col = col * (1 - ring[:, :, None]) + rgb(border)[None, None, :] * ring[:, :, None]
    save_rgba(col, np.maximum(a, ring), path)


def quick_button(path, hover, w=200, h=44):
    a = rounded(w, h, 8) * (0.55 if hover else 0.0)
    col = np.zeros((h, w, 3), np.float32)
    col[:] = rgb("#12404a")
    save_rgba(col, a, path)


def overlay_main(path, w=1920, h=1080):
    xx = np.mgrid[0:h, 0:w][1].astype(np.float32)
    yy = np.mgrid[0:h, 0:w][0].astype(np.float32)
    a = smoothstep(820, 0, xx) * 0.82
    a = np.maximum(a, smoothstep(760, 1080, yy) * 0.5)
    col = np.zeros((h, w, 3), np.float32)
    col[:] = rgb("#03060e")
    save_rgba(col, a, path)


def overlay_game(path, w=1920, h=1080):
    a = np.full((h, w), 0.62, np.float32)
    xx = np.mgrid[0:h, 0:w][1].astype(np.float32)
    a = np.maximum(a, smoothstep(560, 0, xx) * 0.85)
    col = np.zeros((h, w, 3), np.float32)
    col[:] = rgb("#03070f")
    save_rgba(col, a, path)


def game_menu_bg(src, path):
    img = np.asarray(Image.open(src).convert("RGB"), np.float32) / 255.0
    img = blur(img, 9) * 0.55
    save_jpg(img, path)


def window_icon(path, s=256):
    img = vgrad(s, s, [(0, "#050a18"), (1, "#0f2140")])
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    em = np.exp(-((yy - (110 - 30 * np.sin(xx / s * 3.1))) / 26) ** 2)
    rays = 0.6 + 0.4 * np.sin(xx * 0.9) ** 2
    img += rgb("#5dffb4")[None, None, :] * (em * rays * 0.9)[:, :, None]
    mast = mask_lines(s, s, [[(128, 236), (120, 70)], [(128, 236), (136, 70)]], width=5)
    img = img * (1 - mast[:, :, None]) + rgb("#0a0f18")[None, None, :] * mast[:, :, None]
    img += rgb("#ff3b3b")[None, None, :] * radial(s, s, 128, 64, 14, 14, 1.4)[:, :, None]
    ground = (yy > 220).astype(np.float32)
    img = img * (1 - ground[:, :, None]) + rgb("#22365a")[None, None, :] * ground[:, :, None]
    a = rounded(s, s, 48)
    save_rgba(img, a, path)


def flakes(dirpath):
    for name, r in (("flake_s", 3), ("flake_m", 5), ("flake_b", 8)):
        s = r * 4
        a = radial(s, s, s / 2, s / 2, r * 1.6, r * 1.6, 1.6)
        col = np.ones((s, s, 3), np.float32) * rgb("#eef5ff")
        save_rgba(col, a, os.path.join(dirpath, name + ".png"))


# ------------------------------------------------------------------ бумага

def paper(path, w=1300, h=860, lines=True, seed=3, tint="#efe6cf"):
    img = np.zeros((h, w, 3), np.float32)
    img[:] = rgb(tint)
    img *= (0.9 + 0.12 * fbm(w, h, 120, 120, octaves=5, seed=seed))[:, :, None]
    img *= (0.97 + 0.05 * fbm(w, h, 3, 3, octaves=2, seed=seed + 1))[:, :, None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if lines:
        ln = ((yy.astype(int) - 120) % 46 == 0) & (yy > 100)
        img = img * (1 - 0.35 * ln[:, :, None] * rgb("#5b7fb0")[None, None, :] * 0.0) - ln[:, :, None] * np.array([0.18, 0.1, 0.02])
        margin = (np.abs(xx - 110) < 1.2)
        img = img - margin[:, :, None] * np.array([0.02, 0.25, 0.22])
    # пятна и потёртость краёв
    stain = smoothstep(0.66, 0.85, fbm(w, h, 160, 160, octaves=4, seed=seed + 2))
    img = img * (1 - 0.06 * stain)[:, :, None] - stain[:, :, None] * np.array([0.0, 0.015, 0.04])
    edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))
    img *= (0.78 + 0.22 * smoothstep(0, 60, edge))[:, :, None]
    a = rounded(w, h, 6)
    save_rgba(np.clip(img, 0, 1), a, path, dither=True)


# ------------------------------------------------------------------ карта маршрутов

MAP_W, MAP_H = 1600, 900
P_TIKHY = (250, 600)
P_POLYNYA = (1400, 562)
P_BROTHERS = (800, 590)
P_ISLAND = (780, 300)

ROUTES = {
    "direct": [P_TIKHY, (520, 596), P_BROTHERS, (1080, 570), P_POLYNYA],
    "coast": [P_TIKHY, (330, 690), (520, 770), (800, 805), (1080, 780), (1280, 690), P_POLYNYA],
    "island": [P_TIKHY, (400, 470), (560, 368), (700, 362), (900, 372), (1100, 420), (1260, 480), P_POLYNYA],
}


def smooth_poly(pts, n=24):
    """Катмулл-Ром по точкам."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = (np.array(P[j], np.float32) for j in (i - 1, i, i + 1, i + 2))
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append((float(q[0]), float(q[1])))
    out.append(tuple(pts[-1]))
    return out


def dashed(pts, dash=18, gap=12):
    segs, cur, acc, on = [], [pts[0]], 0.0, True
    for a, b in zip(pts[:-1], pts[1:]):
        a = np.array(a); b = np.array(b)
        L = np.linalg.norm(b - a)
        pos = 0.0
        while pos < L:
            lim = dash if on else gap
            step = min(lim - acc, L - pos)
            pos += step
            acc += step
            p = a + (b - a) * (pos / max(L, 1e-6))
            if on:
                cur.append(tuple(p))
            if acc >= lim:
                if on and len(cur) > 1:
                    segs.append(cur)
                on = not on
                acc = 0.0
                cur = [tuple(p)]
    if on and len(cur) > 1:
        segs.append(cur)
    return segs


def chart(dirpath):
    w, h = MAP_W, MAP_H
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # «бумажная» морская карта: лёд — бледно-голубой, суша — песочная
    img = np.zeros((h, w, 3), np.float32)
    img[:] = rgb("#cfdbe6")
    img *= (0.94 + 0.08 * fbm(w, h, 90, 90, octaves=5, seed=11))[:, :, None]
    # суша: нижняя кромка с двумя мысами
    xs = np.arange(w, dtype=np.float32)
    shore = (h - 60 - 260 * np.exp(-np.abs((xs - 230) / 210) ** 2.6) - 290 * np.exp(-np.abs((xs - 1400) / 230) ** 2.6)
             - 34 * noise1d(w, 70, 12) - 14 * noise1d(w, 18, 14))
    shore = np.minimum(shore, h - 30)
    land = (yy > shore[None, :]).astype(np.float32)
    land = blur(land, 1.0)
    landc = np.zeros((h, w, 3), np.float32)
    landc[:] = rgb("#d9c9a3")
    landc *= (0.9 + 0.12 * fbm(w, h, 40, 40, octaves=4, seed=13))[:, :, None]
    img = img * (1 - land[:, :, None]) + landc * land[:, :, None]
    # остров Кривой
    ang = np.deg2rad(-12)
    cx, cy = P_ISLAND
    u = (xx - cx) * np.cos(ang) - (yy - cy) * np.sin(ang)
    v = (xx - cx) * np.sin(ang) + (yy - cy) * np.cos(ang)
    wob = 0.18 * (fbm(w, h, 26, 26, octaves=3, seed=17) - 0.5)
    isl = ((u / 190) ** 2 + (v / 52) ** 2 + wob < 1).astype(np.float32)
    isl = blur(isl, 1.0)
    img = img * (1 - isl[:, :, None]) + landc * isl[:, :, None]
    allland = np.clip(land + isl, 0, 1)
    # береговая линия и изобаты
    coast = np.clip(allland - shift(allland, 0, 2), 0, 1) + np.clip(allland - shift(allland, 0, -2), 0, 1) + \
        np.clip(allland - shift(allland, 2, 0), 0, 1) + np.clip(allland - shift(allland, -2, 0), 0, 1)
    coast = np.clip(coast, 0, 1)
    img = img * (1 - coast[:, :, None] * 0.8) + rgb("#5a4a32")[None, None, :] * coast[:, :, None] * 0.8
    dist = blur(allland, 22)
    for lvl in (0.08, 0.18):
        iso = np.exp(-((dist - lvl) / 0.006) ** 2) * (1 - allland)
        img = img * (1 - iso[:, :, None] * 0.5) + rgb("#6f8fb0")[None, None, :] * iso[:, :, None] * 0.5
    # сетка координат
    grid = ((xx.astype(int) % 160 == 0) | (yy.astype(int) % 160 == 0)).astype(np.float32)
    img = img * (1 - grid[:, :, None] * 0.25) + rgb("#7f96ad")[None, None, :] * grid[:, :, None] * 0.25
    # тонкий пролив у острова — штриховка «тонкий лёд»
    hatch = ((((xx + yy).astype(int)) % 14) < 2).astype(np.float32)
    strait = radial(w, h, 610, 370, 70, 36, 0.5) > 0.02
    img = img * (1 - (hatch * strait)[:, :, None] * 0.35) + rgb("#5d7fa3")[None, None, :] * (hatch * strait)[:, :, None] * 0.35
    # компас
    cxr, cyr = 1460, 150
    rose = mask_poly(w, h, [[(cxr, cyr - 70), (cxr + 12, cyr), (cxr, cyr + 70), (cxr - 12, cyr)],
                            [(cxr - 70, cyr), (cxr, cyr - 12), (cxr + 70, cyr), (cxr, cyr + 12)]])
    img = img * (1 - rose[:, :, None] * 0.7) + rgb("#3a4a5e")[None, None, :] * rose[:, :, None] * 0.7
    ntext = text_mask(w, h, "С", FONT_SANS_B, 26, (cxr, cyr - 92), anchor="mm", ss=2)
    img = img * (1 - ntext[:, :, None]) + rgb("#3a4a5e")[None, None, :] * ntext[:, :, None]
    # Три Брата — три точки-скалы
    for (dx, dy) in ((-18, 4), (0, -6), (16, 6)):
        m = radial(w, h, P_BROTHERS[0] + dx, P_BROTHERS[1] + dy, 7, 7, 0.4) > 0.05
        img = img * (1 - m[:, :, None] * 1.0) + rgb("#2f2a24")[None, None, :] * m[:, :, None]
    # станции — кружки
    for (px, py) in (P_TIKHY, P_POLYNYA):
        ring = (np.abs(np.sqrt((xx - px) ** 2 + (yy - py) ** 2) - 13) < 2.5).astype(np.float32)
        dot = (np.sqrt((xx - px) ** 2 + (yy - py) ** 2) < 6).astype(np.float32)
        img = img * (1 - np.clip(ring + dot, 0, 1)[:, :, None]) + rgb("#8f2d2b")[None, None, :] * np.clip(ring + dot, 0, 1)[:, :, None]
    # края карты потемнее
    edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))
    img *= (0.82 + 0.18 * smoothstep(0, 50, edge))[:, :, None]
    a = rounded(w, h, 10)
    save_rgba(img, a, os.path.join(dirpath, "map.png"), dither=True)

    # зона опасности (если игрок знает про течение у Трёх Братьев)
    dz = radial(w, h, P_BROTHERS[0], P_BROTHERS[1], 120, 80, 0.6)
    hatch2 = ((((xx - yy).astype(int)) % 16) < 3).astype(np.float32)
    ring = (np.abs(np.sqrt(((xx - P_BROTHERS[0]) / 120) ** 2 + ((yy - P_BROTHERS[1]) / 80) ** 2) - 1) < 0.02)
    da = np.clip((dz > 0.01) * hatch2 * 0.55 + ring * 0.9, 0, 1)
    col = np.zeros((h, w, 3), np.float32)
    col[:] = rgb("#c0392b")
    save_rgba(col, da, os.path.join(dirpath, "map_danger.png"))

    # прибрежный маршрут идёт по льду вдоль берега
    xr = np.linspace(300, 1350, 26)
    yr = np.interp(xr, xs, blur(shore, 25)) - 30
    ROUTES["coast"] = [P_TIKHY] + [(float(a), float(b)) for a, b in zip(xr, yr)] + [P_POLYNYA]
    # маршруты: обычный и выделенный
    colors = {"direct": "#c0392b", "coast": "#1f6f5f", "island": "#2f4f9f"}
    for name, pts in ROUTES.items():
        sp = smooth_poly(pts)
        for state, width, alpha in (("idle", 4, 0.55), ("hover", 8, 1.0)):
            segs = dashed(sp, 22 if state == "hover" else 16, 12)
            mm = mask_lines(w, h, segs, width=width, ss=3)
            col = np.zeros((h, w, 3), np.float32)
            col[:] = rgb(colors[name])
            a = mm * alpha
            if state == "hover":
                glow = blur(mask_lines(w, h, [sp], width=10, ss=2), 6) * 0.35
                col = col * (a[:, :, None] > 0) + rgb("#ffffff")[None, None, :] * 0
                a = np.clip(np.maximum(a, glow), 0, 1)
            save_rgba(col, a, os.path.join(dirpath, "route_%s_%s.png" % (name, state)))


# ------------------------------------------------------------------ кодовый замок

def lockbox(path, w=980, h=560):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = rounded(w, h, 26)
    img = vgrad(w, h, [(0, "#4a5058"), (1, "#2a2e33")])
    brushed = fbm(w, h, 400, 1.5, octaves=3, seed=21)
    img *= (0.9 + 0.16 * brushed)[:, :, None]
    rust = smoothstep(0.6, 0.85, fbm(w, h, 50, 50, octaves=5, seed=22))
    img = img * (1 - rust[:, :, None] * 0.6) + rgb("#6b3a1f")[None, None, :] * rust[:, :, None] * 0.6
    ring = rounded_ring(w, h, 26, 6)
    img = img * (1 - ring[:, :, None] * 0.6) + rgb("#1a1c1f")[None, None, :] * ring[:, :, None] * 0.6
    # заклёпки
    for (rx, ry) in ((40, 40), (w - 40, 40), (40, h - 40), (w - 40, h - 40)):
        r = radial(w, h, rx, ry, 14, 14, 0.4) > 0.05
        img = img * (1 - r[:, :, None]) + rgb("#7a8088")[None, None, :] * r[:, :, None]
        hl = radial(w, h, rx - 4, ry - 4, 5, 5, 1.0)
        img += rgb("#ffffff")[None, None, :] * hl[:, :, None] * 0.4
    # четыре окошка для цифр
    for i in range(4):
        x0 = 170 + i * 170
        win = np.zeros((h, w), np.float32)
        win[200:340, x0:x0 + 120] = 1
        inner = blur(win, 1.0)
        img = img * (1 - inner[:, :, None]) + rgb("#0d0f12")[None, None, :] * inner[:, :, None]
        bevel = np.clip(win - shift(win, 0, 4), 0, 1)
        img += rgb("#000000")[None, None, :] * bevel[:, :, None]
        lowlip = np.clip(win - shift(win, 0, -3), 0, 1)
        img += rgb("#8a9099")[None, None, :] * lowlip[:, :, None] * 0.5
    # нацарапанные буквы «Г.П.» под окошками
    sc = text_mask(w, h, "Г. П.", FONT_SANS, 40, (w / 2, 430), anchor="mm", ss=3, rotate=-3)
    img = img * (1 - sc[:, :, None] * 0.55) + rgb("#b9bfc8")[None, None, :] * sc[:, :, None] * 0.55
    save_rgba(np.clip(img, 0, 1), a, path, dither=True)


# ------------------------------------------------------------------ панель настройки приёмника

TUNER_W, TUNER_H = 1400, 300
TUNER_MIN, TUNER_MAX = 3.0, 6.0


def tuner(path):
    w, h = TUNER_W, TUNER_H
    a = rounded(w, h, 20)
    img = vgrad(w, h, [(0, "#3e4b40"), (1, "#2b352d")])
    img *= (0.92 + 0.1 * fbm(w, h, 200, 4, octaves=3, seed=31))[:, :, None]
    ring = rounded_ring(w, h, 20, 5)
    img = img * (1 - ring[:, :, None] * 0.6) + rgb("#141a15")[None, None, :] * ring[:, :, None] * 0.6
    # янтарная шкала
    sx0, sx1, sy0, sy1 = 80, w - 80, 60, 200
    sc = np.zeros((h, w), np.float32)
    sc[sy0:sy1, sx0:sx1] = 1
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    glow = sc * (0.75 + 0.25 * np.exp(-((yy - 130) / 60) ** 2))
    img = img * (1 - sc[:, :, None]) + (rgb("#ffb347")[None, None, :] * glow[:, :, None] * 0.85 + rgb("#3a2208")[None, None, :] * 0.15) * sc[:, :, None]
    lines = []
    labels = []
    steps = int(round((TUNER_MAX - TUNER_MIN) / 0.05))
    for i in range(steps + 1):
        f = TUNER_MIN + i * 0.05
        x = sx0 + 44 + (sx1 - sx0 - 88) * (i / steps)
        big = (i % 10 == 0)
        mid = (i % 2 == 0)
        y1 = sy0 + (60 if big else (40 if mid else 28))
        lines.append([(x, sy0 + 8), (x, y1)])
        if big:
            labels.append((x, f))
    lm = mask_lines(w, h, lines, width=2, ss=2)
    img = img * (1 - lm[:, :, None] * 0.85) + rgb("#2a1606")[None, None, :] * lm[:, :, None] * 0.85
    for (x, f) in labels:
        tm = text_mask(w, h, "%.1f" % f, FONT_MONO, 26, (x, sy0 + 92), anchor="mm", ss=2)
        img = img * (1 - tm[:, :, None] * 0.85) + rgb("#2a1606")[None, None, :] * tm[:, :, None] * 0.85
    tm = text_mask(w, h, "МГц", FONT_MONO, 22, (sx1 - 40, sy1 - 22), anchor="mm", ss=2)
    img = img * (1 - tm[:, :, None] * 0.8) + rgb("#2a1606")[None, None, :] * tm[:, :, None] * 0.8
    pl = text_mask(w, h, "КЕДР-М   ·   ПРИЁМНИК КВ", FONT_SANS_B, 20, (w / 2, 250), anchor="mm", ss=2)
    img = img * (1 - pl[:, :, None] * 0.8) + rgb("#c9cbb6")[None, None, :] * pl[:, :, None] * 0.8
    save_rgba(np.clip(img, 0, 1), a, path, dither=True)
