# -*- coding: utf-8 -*-
"""
Интерьеры: радиорубка «Мыса Тихого», кают-компания, рубка заброшенной «Полыньи».
Схема: рисуем «альбедо» (собственные цвета), умножаем на карту освещения,
сверху добавляем светящиеся элементы (лампы, экраны, шкалы).
"""

import numpy as np
from artlib import *  # noqa
import art_outdoor as od

FONT_SANS_B = "/usr/share/fonts/truetype/ibm-plex/IBMPlexSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/ibm-plex/IBMPlexMono-Regular.ttf"


# ------------------------------------------------------------------ помощники

def rect(img, x0, y0, x1, y1, color, a=1.0):
    over_local(img, color, poly_local([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), a)


def poly(img, pts, color, a=1.0):
    over_local(img, color, poly_local(pts), a)


def ellipse(img, cx, cy, rx, ry, color, a=1.0, n=64):
    pts = [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    over_local(img, color, poly_local(pts), a)


def panel(img, x0, y0, x1, y1, color, bevel=3, hi=1.25, lo=0.6):
    c = rgb(color)
    rect(img, x0, y0, x1, y1, c)
    rect(img, x0, y0, x1, y0 + bevel, np.clip(c * hi, 0, 1))
    rect(img, x0, y0, x0 + bevel, y1, np.clip(c * (hi * 0.92), 0, 1))
    rect(img, x0, y1 - bevel, x1, y1, c * lo)
    rect(img, x1 - bevel, y0, x1, y1, c * (lo * 1.1))


def knob(img, cx, cy, r, color="#1b1d1f"):
    c = rgb(color)
    ellipse(img, cx, cy + r * 0.15, r * 1.05, r * 1.05, c * 0.5)
    ellipse(img, cx, cy, r, r, c)
    ellipse(img, cx - r * 0.3, cy - r * 0.35, r * 0.35, r * 0.25, np.clip(c * 2.6 + 0.08, 0, 1), 0.7)
    # риска
    poly(img, [(cx - 1.2, cy - r * 0.95), (cx + 1.2, cy - r * 0.95), (cx + 1.2, cy - r * 0.35), (cx - 1.2, cy - r * 0.35)],
         "#c9cfd6", 0.8)


def lamp_light(w, h, cx, cy, rx, ry, power=1.6):
    return radial(w, h, cx, cy, rx, ry, power)


def planks_v(w, h, x0, x1, y0, y1, step, seed, base, var=0.12):
    """Вертикальная вагонка: возвращает (цвет, маска)."""
    img = np.zeros((h, w, 3), np.float32)
    rng = np.random.default_rng(seed)
    b = rgb(base)
    x = x0
    grain = fbm(w, h, 3, 90, octaves=3, seed=seed + 1)
    while x < x1:
        k = 1 + rng.uniform(-var, var)
        img[y0:y1, int(x):int(min(x1, x + step))] = b * k
        x += step
    img *= (0.88 + 0.24 * grain)[:, :, None]
    seams = np.zeros((h, w), np.float32)
    for xx in range(int(x0), int(x1), step):
        seams[y0:y1, max(0, xx - 1):xx + 1] = 1
    img *= (1 - 0.55 * seams)[:, :, None]
    return img


# ================================================================== радиорубка

def radio_room(seed=81):
    A = np.zeros((H, W, 3), np.float32)          # альбедо
    E = np.zeros((H, W, 3), np.float32)          # излучение
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # --- стена: крашеные панели
    wall = vgrad(W, H, [(0, "#2c3a48"), (1, "#2a3644")])
    wall *= (0.92 + 0.12 * fbm(W, H, 200, 200, octaves=4, seed=seed))[:, :, None]
    A[:] = wall
    for x in range(0, W, 240):
        rect(A, x, 0, x + 3, 690, "#1d2731")
    rect(A, 0, 430, W, 436, "#1f2a35")  # молдинг
    rect(A, 0, 436, W, 690, "#33424f")  # нижняя часть стены светлее
    A[436:690] *= (0.92 + 0.1 * fbm(W, 254, 60, 200, octaves=3, seed=seed + 1))[:, :, None]

    # --- окно слева
    wx0, wy0, wx1, wy1 = 110, 120, 520, 520
    sky = od.night_sky(seed + 3, hor=900, nstars=900, milky=False)
    em = od.aurora_emission(seed + 7, base_y=330, amp=(40, 20), height=(120, 220), strength=0.6)
    win = np.clip(sky + em * 0.8, 0, 1)
    # заснеженный горизонт в окне
    win[440:520] = win[440:520] * 0.3 + rgb("#1a2a45") * 0.7
    region = (slice(wy0, wy1), slice(wx0, wx1))
    E[region] += win[region] * 0.9
    A[region] = 0.0
    # иней по краям стекла
    frost = fbm(W, H, 18, 18, octaves=4, seed=seed + 4)
    edge = np.zeros((H, W), np.float32)
    edge[region] = 1.0
    d_in = np.minimum(np.minimum(xx - wx0, wx1 - xx), np.minimum(yy - wy0, wy1 - yy))
    fm = edge * smoothstep(60, 0, d_in) * smoothstep(0.35, 0.75, frost)
    E += rgb("#9fbbe0")[None, None, :] * (fm * 0.35)[:, :, None]
    # рама и переплёт
    for (x0, y0, x1, y1) in ((wx0 - 16, wy0 - 16, wx1 + 16, wy0), (wx0 - 16, wy1, wx1 + 16, wy1 + 22),
                             (wx0 - 16, wy0, wx0, wy1), (wx1, wy0, wx1 + 16, wy1),
                             ((wx0 + wx1) / 2 - 6, wy0, (wx0 + wx1) / 2 + 6, wy1), (wx0, 300, wx1, 310)):
        rect(A, x0, y0, x1, y1, "#c9ccc4")
        rect(E, x0, y0, x1, y1, "#000000")
    rect(A, wx0 - 30, wy1 + 22, wx1 + 30, wy1 + 34, "#b9bcb4")  # подоконник

    # --- карта на стене
    mx0, my0, mx1, my1 = 600, 120, 900, 360
    rect(A, mx0, my0, mx1, my1, "#d9d2bd")
    A[my0:my1, mx0:mx1] *= (0.9 + 0.12 * fbm(W, H, 30, 30, octaves=3, seed=seed + 5)[my0:my1, mx0:mx1])[:, :, None]
    coast = [(mx0 + 10, my0 + 150), (mx0 + 60, my0 + 130), (mx0 + 90, my0 + 170), (mx0 + 150, my0 + 200),
             (mx0 + 210, my0 + 180), (mx0 + 250, my0 + 140), (mx0 + 290, my0 + 150), (mx1, my1), (mx0, my1)]
    poly(A, coast, "#b8b49a")
    for i in range(6):
        rect(A, mx0, my0 + 30 + i * 36, mx1, my0 + 31 + i * 36, "#9aa3a6", 0.5)
    ellipse(A, mx0 + 150, my0 + 120, 5, 5, "#7a2a22")
    ellipse(A, mx0 + 170, my0 + 116, 4, 4, "#7a2a22")
    ellipse(A, mx0 + 186, my0 + 122, 4, 4, "#7a2a22")
    for (cx, cy) in ((mx0 + 8, my0 + 8), (mx1 - 8, my0 + 8)):
        ellipse(A, cx, cy, 4, 4, "#a33b2e")

    # --- полки с журналами справа
    for sy in (170, 300, 420):
        rect(A, 1240, sy, 1900, sy + 12, "#3b2c22")
        rng = np.random.default_rng(seed + sy)
        x = 1252
        while x < 1880:
            bw = rng.integers(22, 46)
            bh = rng.integers(70, 112)
            col = rng.choice(["#5a3f32", "#3f4a3a", "#2f3d52", "#6b5a3a", "#4b2f33", "#55555a", "#7a6a50"])
            if rng.random() < 0.12:
                x += bw
                continue
            rect(A, x, sy - bh, x + bw - 3, sy, col)
            rect(A, x + 4, sy - bh + 14, x + bw - 7, sy - bh + 22, "#c8c2ae", 0.55)
            x += bw
    # календарь
    rect(A, 960, 150, 1110, 330, "#e9e6dc")
    rect(A, 960, 150, 1110, 196, "#8f2d2b")
    for i in range(5):
        for j in range(7):
            rect(A, 970 + j * 19, 210 + i * 22, 984 + j * 19, 222 + i * 22, "#8b8b86", 0.55)

    # --- стол
    desk_top = 690
    rect(A, 0, desk_top, W, desk_top + 26, "#6b4a33")
    rect(A, 0, desk_top + 26, W, H, "#2b2019")
    A[desk_top:desk_top + 26] *= (0.9 + 0.2 * fbm(W, 26, 220, 4, octaves=3, seed=seed + 6))[:, :, None]
    for x in (0, 640, 1280):
        rect(A, x + 20, desk_top + 60, x + 620, desk_top + 300, "#33261d")
        rect(A, x + 300, desk_top + 140, x + 340, desk_top + 152, "#8a7a62")

    # --- «Кедр-М»: старый приёмник
    kx0, ky0, kx1, ky1 = 760, 420, 1190, 690
    panel(A, kx0, ky0, kx1, ky1, "#4b5a4c", bevel=5)
    panel(A, kx0 + 18, ky0 + 18, kx1 - 18, ky1 - 18, "#3e4b40", bevel=3, hi=0.8, lo=1.2)
    # круглая шкала
    dcx, dcy, dr = 890, 545, 86
    ellipse(A, dcx, dcy, dr + 10, dr + 10, "#2a302b")
    ellipse(A, dcx, dcy, dr, dr, "#1c1a12")
    # прямоугольная шкала частот
    sx0, sy0, sx1, sy1 = 1000, 470, 1160, 520
    rect(A, sx0, sy0, sx1, sy1, "#1c1a12")
    # ручки и тумблеры
    for i, kx in enumerate((1020, 1080, 1140)):
        knob(A, kx, 600, 20 if i else 26, "#1e2120")
    for i in range(4):
        rect(A, 800 + i * 34, 640, 812 + i * 34, 664, "#a8a89c")
    plate = text_mask(W, H, "КЕДР-М", FONT_SANS_B, 16, (1080, 448), anchor="mm", ss=3)
    over(A, "#c9cbb6", plate * 0.85)
    # шкалы — излучение (тёплое янтарное свечение)
    dial = radial(W, H, dcx, dcy, dr, dr, 0.6)
    E += rgb("#ffb347")[None, None, :] * (np.clip(dial * 1.4, 0, 1) * 0.55)[:, :, None]
    ticks = []
    for i in range(36):
        a = np.pi * 0.75 + i * (np.pi * 1.5 / 35)
        r0, r1 = dr * (0.72 if i % 5 else 0.62), dr * 0.86
        ticks.append([(dcx + np.cos(a) * r0, dcy + np.sin(a) * r0), (dcx + np.cos(a) * r1, dcy + np.sin(a) * r1)])
    tm = mask_lines(W, H, ticks, width=2)
    E += rgb("#2a1a05")[None, None, :] * tm[:, :, None] * -1.0
    needle = mask_lines(W, H, [[(dcx, dcy), (dcx + np.cos(-0.6) * dr * 0.8, dcy + np.sin(-0.6) * dr * 0.8)]], width=3)
    E -= rgb("#ffb347")[None, None, :] * needle[:, :, None] * 0.5
    ellipse(A, dcx, dcy, 10, 10, "#2a2a28")
    sc = np.zeros((H, W), np.float32)
    sc[sy0:sy1, sx0:sx1] = 1
    E += rgb("#ffaa3c")[None, None, :] * (sc * 0.45)[:, :, None]
    stm = mask_lines(W, H, [[(x, sy0 + 6), (x, sy0 + (22 if (x - sx0) % 40 == 0 else 14))]
                            for x in range(sx0 + 8, sx1 - 4, 8)], width=1.6)
    E -= rgb("#ffaa3c")[None, None, :] * (stm * 0.35)[:, :, None]
    lamp_led = radial(W, H, 1150, 640, 7, 7, 1.0)
    E += rgb("#ff9b2f")[None, None, :] * lamp_led[:, :, None] * 0.6

    # --- современный трансивер
    panel(A, 1240, 560, 1540, 690, "#232628", bevel=3)
    lcd = np.zeros((H, W), np.float32)
    lcd[585:628, 1262:1420] = 1
    E += rgb("#2fd3ff")[None, None, :] * (lcd * 0.35)[:, :, None]
    dig = text_mask(W, H, "4.680", FONT_MONO, 30, (1341, 606), anchor="mm", ss=3)
    E += rgb("#bff4ff")[None, None, :] * (dig * 0.6)[:, :, None]
    for kx in (1460, 1505):
        knob(A, kx, 610, 18, "#141618")
    knob(A, 1480, 662, 12, "#141618")
    # ноутбук
    poly(A, [(1580, 690), (1600, 560), (1840, 560), (1830, 690)], "#1a1d22")
    scr = mask_poly(W, H, [[(1594, 676), (1610, 574), (1828, 574), (1818, 676)]])
    E += rgb("#2a4f7a")[None, None, :] * (scr * 0.5)[:, :, None]
    bars = np.zeros((H, W), np.float32)
    for i in range(8):
        bh = 10 + 60 * abs(np.sin(i * 1.7))
        bars[int(660 - bh):660, 1630 + i * 22:1644 + i * 22] = 1
    E += rgb("#5fe0c8")[None, None, :] * (bars * scr * 0.35)[:, :, None]
    poly(A, [(1560, 692), (1850, 692), (1880, 704), (1540, 704)], "#26292e")

    # --- настольная лампа
    lx, ly = 520, 690
    poly(A, [(lx - 50, ly), (lx + 50, ly), (lx + 40, ly - 14), (lx - 40, ly - 14)], "#1f2a22")
    arm = mask_lines(W, H, [[(lx, ly - 14), (lx + 40, ly - 170), (lx - 30, ly - 290)]], width=8)
    over(A, "#25302a", arm)
    shade = [(lx - 120, ly - 250), (lx - 30, ly - 320), (lx + 20, ly - 290), (lx - 60, ly - 220)]
    poly(A, shade, "#2f4a36")
    bulb = radial(W, H, lx - 70, ly - 238, 26, 18, 1.0)
    E += rgb("#fff0c2")[None, None, :] * (bulb * 1.2)[:, :, None]

    # --- журнал, кружка, ключ Морзе, наушники
    poly(A, [(300, 712), (470, 700), (650, 712), (620, 742), (330, 742)], "#e3dccb")
    poly(A, [(470, 700), (474, 741), (476, 741), (473, 700)], "#9c9585")
    for i in range(5):
        lm = mask_lines(W, H, [[(345 + i * 4, 716 + i * 5), (455, 708 + i * 5)], [(490, 708 + i * 5), (610, 716 + i * 5)]], width=1.4)
        over(A, "#5c5a54", lm * 0.6)
    ellipse(A, 1210, 674, 26, 8, "#5a2a26")
    rect(A, 1184, 640, 1236, 676, "#7a3a33")
    ellipse(A, 1210, 640, 26, 7, "#2b1210")
    poly(A, [(690, 704), (760, 704), (756, 690), (694, 690)], "#232323")
    rect(A, 700, 680, 750, 686, "#b9a35c")
    ellipse(A, 744, 676, 9, 6, "#1a1a1a")
    hp = mask_lines(W, H, [[(1215, 420), (1205, 392), (1240, 375), (1275, 392), (1265, 420)]], width=6)
    over(A, "#1b1b1b", hp)
    ellipse(A, 1214, 428, 12, 16, "#1b1b1b")
    ellipse(A, 1266, 428, 12, 16, "#1b1b1b")

    # ================= освещение
    L = np.zeros((H, W, 3), np.float32)
    L += rgb("#3a4c6c") * 0.42                                       # холодный рассеянный
    L += rgb("#ffc68a")[None, None, :] * (lamp_light(W, H, lx - 60, ly + 10, 620, 260, 1.4) * 1.5)[:, :, None]
    L += rgb("#ffcf9a")[None, None, :] * (lamp_light(W, H, lx - 40, ly - 120, 900, 520, 2.0) * 0.55)[:, :, None]
    L += rgb("#7fd0ff")[None, None, :] * (lamp_light(W, H, 1700, 640, 420, 260, 2.0) * 0.4)[:, :, None]
    L += rgb("#ffb05a")[None, None, :] * (lamp_light(W, H, 950, 560, 420, 300, 2.0) * 0.35)[:, :, None]
    L += rgb("#5d8ac0")[None, None, :] * (lamp_light(W, H, 315, 330, 520, 420, 2.2) * 0.35)[:, :, None]
    L *= vignette(W, H, 0.55, 2.0)[:, :, None]
    img = A * L + E
    # подсветка шкал на соседних поверхностях
    add_light(img, "#ff9a3a", lamp_light(W, H, dcx, dcy, 160, 160, 2.5) * 0.12)
    add_light(img, "#2fd3ff", lamp_light(W, H, 1341, 606, 150, 80, 2.5) * 0.06)
    return img, (dcx, dcy, dr)


def kedr_glow(dial):
    """Оверлей «приёмник ожил»: яркая шкала + зелёный индикатор."""
    dcx, dcy, dr = dial
    a = np.zeros((H, W), np.float32)
    col = np.zeros((H, W, 3), np.float32)
    g = radial(W, H, dcx, dcy, dr * 2.6, dr * 2.6, 2.2) * 0.75 + radial(W, H, dcx, dcy, dr, dr, 0.8) * 0.5
    col[:] = rgb("#ffc061")
    led = radial(W, H, 1150, 640, 26, 26, 1.6)
    a = np.clip(g + led, 0, 1)
    col = col * (1 - led[:, :, None]) + rgb("#7dff9e")[None, None, :] * led[:, :, None]
    return col, a


# ================================================================== кают-компания

def messroom(seed=91):
    A = np.zeros((H, W, 3), np.float32)
    E = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    A[:] = planks_v(W, H, 0, W, 0, H, 64, seed, "#6e4e36")
    # окно справа
    wx0, wy0, wx1, wy1 = 1380, 200, 1720, 560
    sky = od.night_sky(seed + 3, hor=1080, nstars=700, milky=False)
    win = sky.copy()
    rng = np.random.default_rng(seed)
    flakes = np.zeros((H, W), np.float32)
    for _ in range(500):
        flakes[rng.integers(wy0, wy1), rng.integers(wx0, wx1)] = rng.random()
    win += blur(flakes, 1.0)[:, :, None] * 1.4
    win[470:wy1] = win[470:wy1] * 0.3 + rgb("#2a3d60") * 0.7
    E[wy0:wy1, wx0:wx1] = win[wy0:wy1, wx0:wx1]
    A[wy0:wy1, wx0:wx1] = 0
    frost = fbm(W, H, 16, 16, octaves=4, seed=seed + 4)
    d_in = np.minimum(np.minimum(xx - wx0, wx1 - xx), np.minimum(yy - wy0, wy1 - yy))
    inwin = (xx > wx0) & (xx < wx1) & (yy > wy0) & (yy < wy1)
    fm = inwin * smoothstep(70, 0, d_in) * smoothstep(0.3, 0.75, frost)
    E += rgb("#a7c3e6")[None, None, :] * (fm * 0.4)[:, :, None]
    for (x0, y0, x1, y1) in ((wx0 - 18, wy0 - 18, wx1 + 18, wy0), (wx0 - 18, wy1, wx1 + 18, wy1 + 20),
                             (wx0 - 18, wy0, wx0, wy1), (wx1, wy0, wx1 + 18, wy1),
                             ((wx0 + wx1) / 2 - 6, wy0, (wx0 + wx1) / 2 + 6, wy1)):
        rect(A, x0, y0, x1, y1, "#e2ddd0")
        rect(E, x0, y0, x1, y1, "#000000")
    # занавески
    for (x0, x1) in ((wx0 - 70, wx0 + 40), (wx1 - 40, wx1 + 70)):
        poly(A, [(x0, wy0 - 30), (x1, wy0 - 30), (x1 - 10, wy0 + 250), (x0 + 10, wy0 + 260)], "#c9b28a")
        for k in range(4):
            fl = mask_lines(W, H, [[(x0 + 18 + k * 26, wy0 - 20), (x0 + 22 + k * 26, wy0 + 250)]], width=2)
            over(A, "#a58f6a", fl * 0.6)
        rect(E, x0, wy0 - 30, x1, wy0 + 260, "#000000")
    rect(A, wx0 - 60, wy0 - 40, wx1 + 60, wy0 - 32, "#3a2a1e")
    # календарь
    rect(A, 300, 260, 460, 470, "#eee9dd")
    rect(A, 300, 260, 460, 310, "#a3302c")
    cal = text_mask(W, H, "2026", FONT_SANS_B, 26, (380, 285), anchor="mm", ss=3)
    over(A, "#f4e7d7", cal)
    for i in range(5):
        for j in range(7):
            rect(A, 312 + j * 20, 325 + i * 26, 326 + j * 20, 339 + i * 26, "#8b8b86", 0.55)
    ellipse(A, 312 + 5 * 20 + 7, 325 + 1 * 26 + 7, 14, 12, "#c0392b", 0.0)
    ring = mask_lines(W, H, [[(312 + 4 * 20 + 7 + 14 * np.cos(t), 325 + 1 * 26 + 7 + 12 * np.sin(t))
                              for t in np.linspace(0, 6.4, 40)]], width=2.2)
    over(A, "#c0392b", ring)
    # карта
    mx0, my0, mx1, my1 = 560, 230, 900, 470
    rect(A, mx0, my0, mx1, my1, "#d9d2bd")
    coast = [(mx0 + 10, my0 + 160), (mx0 + 70, my0 + 140), (mx0 + 100, my0 + 180), (mx0 + 170, my0 + 210),
             (mx0 + 230, my0 + 190), (mx0 + 280, my0 + 150), (mx0 + 330, my0 + 160), (mx1, my1), (mx0, my1)]
    poly(A, coast, "#b8b49a")
    for (cx, cy) in ((mx0 + 175, my0 + 120), (mx0 + 192, my0 + 116), (mx0 + 207, my0 + 123)):
        ellipse(A, cx, cy, 4, 4, "#5a4a3a")
    pencil = mask_lines(W, H, [[(mx0 + 150, my0 + 95), (mx0 + 235, my0 + 95), (mx0 + 235, my0 + 145),
                                (mx0 + 150, my0 + 145), (mx0 + 150, my0 + 95)]], width=2)
    over(A, "#7a2a22", pencil * 0.8)
    # полка с банками и старым радиоприёмником
    rect(A, 80, 600, 520, 612, "#3b2a1e")
    rng = np.random.default_rng(seed + 5)
    for i, x in enumerate(range(100, 330, 56)):
        h_ = rng.integers(50, 80)
        rect(A, x, 600 - h_, x + 40, 600, rng.choice(["#a8452f", "#c58b35", "#6b8a3a", "#8a3a52"]), 0.9)
        rect(A, x - 2, 600 - h_ - 10, x + 42, 600 - h_, "#d9d0c0")
    panel(A, 350, 510, 500, 600, "#5a3b2a", bevel=3)
    rect(A, 362, 522, 440, 560, "#cbbf9f")
    knob(A, 470, 540, 12, "#1a1a1a")
    # гитара Тимура у стены
    gx, gy = 1210, 640
    ellipse(A, gx, gy + 70, 70, 80, "#8a5a2b")
    ellipse(A, gx, gy - 30, 54, 58, "#8a5a2b")
    ellipse(A, gx, gy + 20, 18, 18, "#2a1a10")
    rect(A, gx - 8, gy - 300, gx + 8, gy - 60, "#3a2414")
    rect(A, gx - 14, gy - 340, gx + 14, gy - 296, "#2a1a10")
    # подвесная лампа
    cx = 960
    rect(A, cx - 2, 0, cx + 2, 230, "#1a1a1a")
    poly(A, [(cx - 120, 300), (cx - 40, 225), (cx + 40, 225), (cx + 120, 300)], "#7a2a1f")
    bulb = radial(W, H, cx, 296, 60, 18, 1.0)
    E += rgb("#fff1c9")[None, None, :] * (bulb * 1.5)[:, :, None]
    # стол с клеёнкой в клетку
    ty = 790
    poly(A, [(160, ty), (1760, ty), (1920, H), (0, H)], "#e7ddd0")
    chk = ((np.floor((xx - 960) / (48 + (yy - ty) * 0.18) + 1000).astype(int) +
            np.floor((yy - ty) / 22).astype(int)) % 2) == 0
    tab = (yy >= ty) & ((xx - 160) >= -(yy - ty) * (160 / (H - ty))) & ((1760 - xx) >= -(yy - ty) * (160 / (H - ty)))
    over(A, "#b2443a", (chk & tab).astype(np.float32) * 0.65)
    # чайник, кружки, блины
    ellipse(A, 700, 790, 80, 16, "#4a4a4f")
    poly(A, [(630, 790), (640, 700), (760, 700), (770, 790)], "#c7c9cc")
    ellipse(A, 700, 700, 60, 12, "#d8dadc")
    poly(A, [(770, 730), (830, 700), (836, 708), (772, 744)], "#c7c9cc")
    ellipse(A, 700, 690, 12, 6, "#1a1a1a")
    for (mx, col) in ((1040, "#e0d7c7"), (1180, "#3f6f9a"), (420, "#c94f3d")):
        rect(A, mx - 26, 760, mx + 26, 810, col)
        ellipse(A, mx, 760, 26, 7, "#3a2412")
    ellipse(A, 880, 812, 110, 22, "#f2efe8")
    for i in range(7):
        ellipse(A, 880, 800 - i * 6, 88, 18, "#d8a15a")
        ellipse(A, 880, 796 - i * 6, 84, 14, "#e6b56a")
    # спинки стульев на переднем плане
    for x0 in (120, 1560):
        poly(A, [(x0, H), (x0 + 30, 880), (x0 + 240, 880), (x0 + 270, H)], "#3a271a")
        rect(A, x0 + 40, 900, x0 + 230, 920, "#2a1c12")

    L = np.zeros((H, W, 3), np.float32)
    L += rgb("#4a4f66") * 0.32
    L += rgb("#ffcf94")[None, None, :] * (lamp_light(W, H, cx, 520, 1100, 640, 1.5) * 1.35)[:, :, None]
    L += rgb("#ffd9a8")[None, None, :] * (lamp_light(W, H, cx, 330, 520, 260, 2.0) * 0.6)[:, :, None]
    L += rgb("#7da2d6")[None, None, :] * (lamp_light(W, H, 1550, 400, 420, 380, 2.0) * 0.35)[:, :, None]
    L *= vignette(W, H, 0.5, 2.0)[:, :, None]
    img = A * L + E
    return img


# ================================================================== рубка «Полыньи»

def polynya_int(seed=101):
    A = np.zeros((H, W, 3), np.float32)
    E = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    A[:] = planks_v(W, H, 0, W, 0, H, 90, seed, "#4a4640", var=0.18)
    # облезлая краска
    paint = smoothstep(0.45, 0.6, fbm(W, H, 120, 120, octaves=5, seed=seed + 1))
    over(A, "#5c6a6e", paint * (yy < 700) * 0.85)
    # иней на стенах
    frost = smoothstep(0.55, 0.85, fbm(W, H, 40, 40, octaves=5, seed=seed + 2))
    corner = np.maximum(smoothstep(500, 0, xx), smoothstep(1400, 1920, xx)) * smoothstep(600, 0, yy) + \
        smoothstep(250, 0, yy) * 0.8
    over(A, "#c9d8ea", frost * np.clip(corner, 0, 1) * 0.75)
    # пол
    floor = vgrad(W, H, [(0, "#3a3029"), (1, "#2a221c")])
    for i, y0 in enumerate(range(780, H, 46)):
        floor[y0:y0 + 2] *= 0.5
    A[780:] = floor[780:]
    A[780:] *= (0.85 + 0.3 * fbm(W, 300, 400, 8, octaves=3, seed=seed + 3))[:, :, None]
    snow = smoothstep(0.4, 0.7, fbm(W, H, 90, 30, octaves=4, seed=seed + 4)) * smoothstep(1300, 1920, xx) * (yy > 780)
    over(A, "#c8d4e4", snow * 0.7)
    # заколоченное окно
    wx0, wy0, wx1, wy1 = 1500, 190, 1800, 470
    rect(A, wx0, wy0, wx1, wy1, "#0c121c")
    for i, (a0, a1) in enumerate(((0, 40), (60, 100), (130, 165), (200, 240))):
        poly(A, [(wx0 - 20, wy0 + a0 - 10 * (i % 2)), (wx1 + 20, wy0 + a0 + 14), (wx1 + 20, wy0 + a1 + 14),
                 (wx0 - 20, wy0 + a1 - 10 * (i % 2))], "#5a4a3a")
    # лунный свет в щелях
    gaps = np.zeros((H, W), np.float32)
    for (y0, y1) in ((wy0 + 42, wy0 + 58), (wy0 + 103, wy0 + 128), (wy0 + 168, wy0 + 198)):
        gaps[y0:y1, wx0:wx1] = 1
    E += rgb("#7d97c8")[None, None, :] * (blur(gaps, 1.5) * 0.4)[:, :, None]
    beams = np.zeros((H, W), np.float32)
    for (y0, y1) in ((wy0 + 42, wy0 + 58), (wy0 + 103, wy0 + 128), (wy0 + 168, wy0 + 198)):
        t = np.clip((wx0 - xx) / 900, 0, 1)
        yc = (y0 + y1) / 2 + t * 520
        beams += np.exp(-((yy - yc) / (10 + t * 60)) ** 2) * (xx < wx0) * (1 - t)
    E += rgb("#5a72a3")[None, None, :] * (blur(beams, 3) * 0.12)[:, :, None]
    # календарь 1991
    rect(A, 1240, 220, 1380, 420, "#cfc7b0")
    rect(A, 1240, 220, 1380, 262, "#6e2a26")
    cal = text_mask(W, H, "1991", FONT_SANS_B, 24, (1310, 242), anchor="mm", ss=3)
    over(A, "#e4d8c8", cal)
    dec = text_mask(W, H, "ДЕКАБРЬ", FONT_SANS_B, 13, (1310, 280), anchor="mm", ss=3)
    over(A, "#3a3632", dec)
    for i in range(5):
        for j in range(7):
            rect(A, 1250 + j * 18, 300 + i * 22, 1262 + j * 18, 312 + i * 22, "#7b776e", 0.5)
    # буржуйка слева
    sx = 230
    panel(A, sx - 110, 620, sx + 110, 830, "#2a2624", bevel=4)
    rect(A, sx - 60, 700, sx + 60, 760, "#120c08")
    rect(A, sx - 30, 380, sx + 30, 620, "#2c2826")
    rect(A, sx - 30, 0, sx + 30, 380, "#2c2826")
    grate = np.zeros((H, W), np.float32)
    grate[704:756, sx - 56:sx + 56] = 1
    flame = fbm(W, H, 10, 10, octaves=3, seed=seed + 7)
    E += rgb("#ff7a2a")[None, None, :] * (grate * (0.6 + 0.8 * flame))[:, :, None]
    for gx in range(sx - 50, sx + 56, 16):
        rect(E, gx, 704, gx + 4, 756, "#000000")
    # койка с Фёдором
    rect(A, 380, 760, 900, 800, "#3a3a3a")
    rect(A, 390, 800, 404, 880, "#2a2a2a")
    rect(A, 876, 800, 890, 880, "#2a2a2a")
    poly(A, [(390, 762), (420, 700), (560, 680), (780, 690), (890, 720), (890, 764)], "#9a3b22")
    ellipse(A, 440, 700, 46, 30, "#2a2420")
    poly(A, [(410, 712), (470, 690), (520, 700), (480, 724)], "#c5b8a0")
    # стол с «Кедром» (близнец) справа
    rect(A, 1080, 640, 1880, 668, "#5a4434")
    rect(A, 1100, 668, 1130, 960, "#3a2c22")
    rect(A, 1830, 668, 1860, 960, "#3a2c22")
    panel(A, 1180, 420, 1600, 640, "#45534a", bevel=5)
    panel(A, 1196, 436, 1584, 624, "#3a463e", bevel=3, hi=0.8, lo=1.2)
    dcx, dcy, dr = 1300, 530, 74
    ellipse(A, dcx, dcy, dr + 9, dr + 9, "#262c27")
    ellipse(A, dcx, dcy, dr, dr, "#1c1a12")
    rect(A, 1400, 470, 1560, 510, "#1c1a12")
    for kx in (1430, 1490, 1545):
        knob(A, kx, 580, 18, "#1e2120")
    plate = text_mask(W, H, "КЕДР-М", FONT_SANS_B, 14, (1480, 446), anchor="mm", ss=3)
    over(A, "#b9bba6", plate * 0.8)
    dial = radial(W, H, dcx, dcy, dr, dr, 0.6)
    E += rgb("#ffb347")[None, None, :] * (np.clip(dial * 1.3, 0, 1) * 0.35)[:, :, None]
    # ключ Морзе и аккумулятор
    poly(A, [(1640, 650), (1720, 650), (1716, 636), (1644, 636)], "#232323")
    rect(A, 1650, 626, 1710, 632, "#b9a35c")
    panel(A, 1740, 560, 1860, 640, "#2a3a2a", bevel=3)
    # керосиновая лампа на столе
    lx, ly = 1660, 520
    ellipse(A, lx, 636, 34, 8, "#3a2a1a")
    poly(A, [(lx - 26, 636), (lx - 30, 600), (lx + 30, 600), (lx + 26, 636)], "#6a4a2a")
    ellipse(A, lx, 560, 24, 40, "#d9c7a0", 0.45)
    flame_m = radial(W, H, lx, 566, 8, 18, 1.0)
    E += rgb("#ffd27a")[None, None, :] * (flame_m * 1.4)[:, :, None]
    # отходящая половица под «Кедром»
    poly(A, [(1300, 826), (1560, 822), (1560, 836), (1300, 842)], "#4a3a2e")
    lm = mask_lines(W, H, [[(1300, 842), (1560, 836)]], width=2)
    over(A, "#120c08", lm)

    L = np.zeros((H, W, 3), np.float32)
    L += rgb("#33405c") * 0.36
    L += rgb("#ffc27a")[None, None, :] * (lamp_light(W, H, lx, 560, 900, 560, 1.6) * 1.25)[:, :, None]
    L += rgb("#ff8a3c")[None, None, :] * (lamp_light(W, H, sx, 740, 600, 380, 1.8) * 0.9)[:, :, None]
    L += rgb("#6f8cc6")[None, None, :] * (lamp_light(W, H, 1650, 330, 380, 300, 2.0) * 0.25)[:, :, None]
    L *= vignette(W, H, 0.6, 2.0)[:, :, None]
    img = A * L + E
    return img, (lx, 566)


def lamp_flicker(pos):
    lx, ly = pos
    col = np.zeros((H, W, 3), np.float32)
    col[:] = rgb("#ffb866")
    a = np.clip(radial(W, H, lx, ly, 700, 480, 2.0) * 0.28, 0, 1)
    return col, a
