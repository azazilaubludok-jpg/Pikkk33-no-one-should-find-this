# -*- coding: utf-8 -*-
"""Уличные сцены: небо, сияние, станция «Мыс Тихий», морской лёд, «Полынья», рассвет."""

import numpy as np
from artlib import *  # noqa

HOR = 690  # линия горизонта для сцены станции


# ============================================================ небо

def night_sky(seed=1, top="#02040a", mid="#071431", low="#10284d", hor=HOR, milky=True, nstars=2600):
    sky = vgrad(W, H, [(0.0, top), (0.38, "#040a1a"), (0.58, mid), (hor / H, low), (1.0, low)])
    # лёгкое неравномерное свечение неба
    n = fbm(W, H, 420, 300, octaves=4, seed=seed + 5)
    sky *= (0.92 + 0.16 * n)[:, :, None]
    if milky:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        # диагональная полоса Млечного Пути
        d = np.abs((yy - (0.62 * xx - 260)) / 1.18) / 190.0
        band = np.exp(-d * d) * smoothstep(hor, hor - 260, yy)
        tex = fbm(W, H, 60, 60, octaves=5, seed=seed + 9)
        dust = band * smoothstep(0.35, 0.85, tex) * 0.06
        add_light(sky, "#9fb6ff", dust)
        stars(sky, 1600, seed + 21, int(hor), fade=200, big=0)
        # дополнительные звёзды в полосе
        rng = np.random.default_rng(seed + 33)
        k = 0
        sf = np.zeros((H, W), np.float32)
        while k < 1400:
            x = rng.integers(0, W)
            y = rng.integers(0, hor)
            if rng.random() < band[y, x]:
                sf[y, x] += rng.random() ** 3 * 0.6
                k += 1
        add_light(sky, "#d7e2ff", blur(sf, 0.5) * 1.5)
    stars(sky, nstars, seed, int(hor), fade=240, big=55)
    return sky


def aurora_emission(seed, base_y=330, amp=(85, 45), height=(220, 430), strength=1.0,
                    low="#7bffbf", mid="#38d9c3", top="#8b5cff", xs_cell=7, width_mul=1.0):
    rng = np.random.default_rng(seed)
    x = np.arange(W, dtype=np.float32)
    ph = rng.random(4) * 6.283
    yb = (base_y + amp[0] * np.sin(x / W * 6.283 * 0.75 * width_mul + ph[0])
          + amp[1] * np.sin(x / W * 6.283 * 2.1 * width_mul + ph[1])
          + (noise1d(W, 140, seed) - 0.5) * 50)
    ch = height[0] + (height[1] - height[0]) * noise1d(W, 320, seed + 1)
    bx = smoothstep(0.22, 0.62, noise1d(W, 240, seed + 2)) * 0.9 + 0.1
    yy = np.arange(H, dtype=np.float32)[:, None]
    d = yb[None, :] - yy
    below = np.exp(-np.clip(-d, 0, None) / 9.0)
    above = np.exp(-np.clip(d, 0, None) / (ch[None, :] * 0.42))
    prof = np.where(d < 0, below, above)
    # яркая нижняя кромка
    edge = np.exp(-np.abs(d - 6) / 14.0) * 0.6
    rays = fbm(W, H, xs_cell, 260, octaves=3, seed=seed + 3)
    rays = 0.3 + 0.95 * smoothstep(0.28, 0.82, rays)
    inten = (prof + edge) * rays * bx[None, :] * strength
    t = np.clip(d / ch[None, :], 0, 1)
    c_low, c_mid, c_top = rgb(low), rgb(mid), rgb(top)
    t3 = t[:, :, None]
    col = np.where(t3 < 0.45, c_low * (1 - t3 / 0.45) + c_mid * (t3 / 0.45),
                   c_mid * (1 - (t3 - 0.45) / 0.55) + c_top * ((t3 - 0.45) / 0.55))
    em = col * inten[:, :, None]
    em = blur(em, 1.3) * 0.9 + blur(em, 14) * 0.45
    return em


def aurora_rgba(em, gain=1.0):
    em = em * gain
    a = np.clip(em.max(axis=2), 0, 1)
    c = em / np.maximum(a[:, :, None], 1e-4)
    c = np.clip(c, 0, 1)
    return c, a


# ============================================================ земля и постройки

def ground_snow(hor=HOR, near="#33496d", far="#1a2a45", seed=3):
    g = vgrad(W, H, [(0, far), (hor / H, far), (min(1, hor / H + 0.08), "#22365a"), (1.0, near)])
    yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
    # заструги — вытянутые по горизонтали
    sast = fbm(W, H, 260, 10, octaves=4, seed=seed)
    persp = smoothstep(hor, H, yy)
    g *= (0.9 + 0.2 * sast * (0.3 + 0.7 * persp))[:, :, None]
    fine = fbm(W, H, 6, 3, octaves=2, seed=seed + 1)
    g *= (0.96 + 0.08 * fine * persp)[:, :, None]
    return g


def station_scene(seed=11):
    """Возвращает (sky_rgb, fg_rgb, fg_alpha, aurora_a, aurora_b)."""
    sky = night_sky(seed)

    fg = ground_snow(seed=seed)
    alpha = np.zeros((H, W), np.float32)

    # --- дальний берег и холмы
    xs = np.arange(W, dtype=np.float32)
    hill = HOR - 8 - 46 * noise1d(W, 210, seed + 2, 5) * smoothstep(1500, 300, xs) - 6 * noise1d(W, 40, seed + 3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    hill_m = (yy >= hill[None, :]).astype(np.float32)
    hill_m = blur(hill_m, 0.7)
    alpha = np.maximum(alpha, hill_m)
    far_col = vgrad(W, H, [(0, "#16243d"), (HOR / H, "#1b2c4a"), (1, "#2c4266")])
    # снежные «шапки» холмов чуть светлее
    cap = np.clip((yy - hill[None, :]) / 10.0, 0, 1) * np.clip(1 - (yy - hill[None, :]) / 26.0, 0, 1)
    fg[:] = np.where(yy[:, :, None] < HOR + 4, far_col, fg)
    add_light(fg, "#6f8fb8", cap * 0.18 * smoothstep(1500, 300, xx))

    # отражение сияния на снегу (зелёный отсвет у горизонта)
    refl = smoothstep(H, HOR, yy) * (0.4 + 0.6 * noise(W, H, 500, 80, seed + 7))
    add_light(fg, "#3fd6a8", refl * 0.07 * (yy > hill[None, :]))

    # --- постройки
    S = []   # полигоны силуэтов
    lines = []  # тонкие линии (мачты, растяжки)
    windows = []  # (x0,y0,x1,y1, цвет)

    def house(x0, x1, yb, hgt, roof=0, win=(), wincol="#ffc477"):
        if roof:
            S.append([(x0, yb), (x0, yb - hgt), ((x0 + x1) / 2, yb - hgt - roof), (x1, yb - hgt), (x1, yb)])
        else:
            S.append([(x0, yb), (x0, yb - hgt), (x1, yb - hgt), (x1, yb)])
        for (wx, wy, ww, wh) in win:
            windows.append((x0 + wx, yb - hgt + wy, x0 + wx + ww, yb - hgt + wy + wh, wincol))

    # жилой дом (на сваях)
    house(360, 930, 772, 118, roof=46,
          win=[(52, 36, 46, 34), (150, 36, 46, 34), (300, 36, 46, 34), (470, 36, 46, 34)])
    S.append([(372, 772), (372, 790), (384, 790), (384, 772)])
    S.append([(905, 772), (905, 790), (917, 790), (917, 772)])
    # крыльцо
    S.append([(600, 772), (600, 745), (660, 745), (660, 772)])
    # труба с дымком
    S.append([(780, 648), (780, 612), (800, 612), (800, 648)])
    # радиодомик
    house(1040, 1290, 784, 92, roof=0, win=[(40, 30, 40, 30), (150, 30, 40, 30)], wincol="#9fe8ff")
    # цистерны
    for cx in (175, 268):
        S.append(path((cx - 44, 790), ((cx - 44, 752),), ((cx + 44, 752),), ((cx + 44, 790),)))
    S.append([(130, 792), (130, 786), (318, 786), (318, 792)])
    # вездеход
    # гусеницы
    S.append(path((938, 794), ((930, 794), (930, 774), (940, 772)), ((1086, 772),),
                  ((1096, 772), (1098, 794), (1088, 794))))
    # корпус и кабина со скошенным стеклом
    S.append([(940, 774), (940, 748), (1030, 748), (1036, 726), (1080, 726), (1090, 748), (1090, 774)])
    windows.append((1042, 731, 1076, 744, "#ffb766"))
    # метеоплощадка: будка на ножках
    S.append([(1590, 760), (1590, 728), (1640, 728), (1640, 760)])
    S.append([(1595, 760), (1595, 790), (1600, 790), (1600, 760)])
    S.append([(1630, 760), (1630, 790), (1635, 790), (1635, 760)])

    sil = mask_poly(W, H, S)

    # мачта антенны (решётчатая) и метеомачта
    mx, mtop, mbase = 1400, 170, 790
    left = [(mx - 14, mbase), (mx - 3, mtop)]
    right = [(mx + 14, mbase), (mx + 3, mtop)]
    lines += [left, right]
    n = 22
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        ya, yb2 = mbase + (mtop - mbase) * t0, mbase + (mtop - mbase) * t1
        wa, wb = 14 - 11 * t0, 14 - 11 * t1
        lines.append([(mx - wa, ya), (mx + wb, yb2)] if i % 2 == 0 else [(mx + wa, ya), (mx - wb, yb2)])
    # растяжки
    for (gx, gy, frac) in ((1210, 792, 0.45), (1580, 794, 0.4), (1290, 794, 0.8), (1530, 795, 0.78)):
        yy0 = mbase + (mtop - mbase) * frac
        lines.append(catenary(mx, yy0, gx, gy, 6, 30))
    # диполь от мачты к малой опоре
    lines.append([(1800, 800), (1800, 470)])
    lines.append(catenary(mx, 300, 1800, 474, 34))
    # метеомачта с анемометром
    lines.append([(1690, 794), (1690, 560)])
    lines.append([(1676, 560), (1704, 560)])
    lines.append([(1690, 548), (1690, 572)])
    # леер (верёвка вдоль тропы)
    posts = [(980 + i * 70, 800 + i * 3) for i in range(6)]
    for px, py in posts:
        lines.append([(px, py), (px, py - 22)])
    lines.append(catenary(980, 780, 1330, 795, 8))

    thin = mask_lines(W, H, lines, width=2.2)
    sil = np.maximum(sil, thin)

    # тёмные силуэты построек
    body = vgrad(W, H, [(0, "#0b1324"), (0.7, "#0c1528"), (1, "#101b31")])
    fg[:] = fg * (1 - sil[:, :, None]) + body * sil[:, :, None]
    alpha = np.maximum(alpha, sil)

    # снег на крышах (верхние кромки)
    top_edge = np.clip(sil - shift(sil, 0, 5), 0, 1)
    top_edge = np.maximum(top_edge, np.clip(sil - shift(sil, 0, 3), 0, 1))
    add_light(fg, "#9fb6d8", top_edge * 0.55 * (1 - thin))
    # контровой отсвет сияния по краям
    rim = np.clip(sil - shift(sil, 2, 2), 0, 1)
    add_light(fg, "#46e0bf", rim * 0.18)

    # сугробы у стен
    drifts = blur(mask_ellipses(W, H, [(340, 774, 960, 806), (1020, 780, 1310, 804), (120, 782, 330, 800)]), 5)
    shade = smoothstep(812, 770, yy)  # верх сугроба светлее
    drift_col = vgrad(W, H, [(0, "#26395b"), (0.70, "#2c4166"), (0.75, "#31486f"), (1, "#26395b")])
    drift_col = drift_col * (0.85 + 0.3 * shade)[:, :, None]
    over(fg, drift_col, drifts * 0.55 * (yy > 772))

    # окна и их свет
    wm_list = {}
    for (x0, y0, x1, y1, col) in windows:
        wm_list.setdefault(col, []).append((x0, y0, x1, y1))
    for col, boxes in wm_list.items():
        wm = mask_rects(W, H, boxes)
        # переплёт
        cross = mask_lines(W, H, [[((b[0] + b[2]) / 2, b[1]), ((b[0] + b[2]) / 2, b[3])] for b in boxes] +
                           [[(b[0], (b[1] + b[3]) / 2), (b[2], (b[1] + b[3]) / 2)] for b in boxes], width=2)
        wm = np.clip(wm - cross * 0.8, 0, 1)
        over(fg, col, wm)
        add_light(fg, "#fff3d6", wm * 0.35)
        g1 = blur(wm, 18) * 2.2
        add_light(fg, col, g1 * 0.55)
        # свет на снегу под окнами
        spill = np.zeros((H, W), np.float32)
        for (x0, y0, x1, y1) in boxes:
            cx = (x0 + x1) / 2
            spill += radial(W, H, cx, 812, 120, 26, power=1.6)
        add_light(fg, col, spill * 0.33)
        alpha = np.maximum(alpha, np.clip(g1, 0, 1) * (yy > 600))

    # красный огонь на мачте
    beacon = radial(W, H, mx, mtop - 4, 7, 7, 1.0)
    add_light(fg, "#ff3b3b", blur(beacon, 1.0) * 2.0)
    bglow = radial(W, H, mx, mtop - 4, 70, 70, 2.4)
    alpha = np.maximum(alpha, np.clip(bglow * 0.9, 0, 1))
    fg_glow_col = rgb("#ff4a4a")

    # сначала соберём fg поверх неба, чтобы ореолы корректно легли
    comp_rgb = sky * (1 - alpha[:, :, None]) + fg * alpha[:, :, None]
    add_light(comp_rgb, fg_glow_col, bglow * 0.45)

    # передний план: снежный вал
    bank = (H - 70 - 150 * (smoothstep(700, 0, xs) ** 1.5) - 110 * (smoothstep(1250, 1920, xs) ** 1.7)
            + 14 * (noise1d(W, 160, seed + 40) - 0.5))
    bank_m = blur((yy >= bank[None, :]).astype(np.float32), 2.5)
    depth = np.clip((yy - bank[None, :]) / 140.0, 0, 1)
    bank_col = vgrad(W, H, [(0, "#3a5379"), (1, "#22344f")])
    tex = fbm(W, H, 50, 18, octaves=4, seed=seed + 41)
    bank_col = bank_col * (0.92 + 0.14 * tex)[:, :, None] * (1.08 - 0.3 * depth)[:, :, None]
    over(comp_rgb, bank_col, bank_m)
    crest = np.clip(bank_m - shift(bank_m, 0, 10), 0, 1)
    add_light(comp_rgb, "#8fb3e0", blur(crest, 3) * 0.12)
    # искорки на снегу переднего плана
    rng = np.random.default_rng(seed + 77)
    sp = np.zeros((H, W), np.float32)
    for _ in range(900):
        x, y = rng.integers(0, W), rng.integers(HOR + 120, H)
        sp[y, x] = rng.random() ** 4
    add_light(comp_rgb, "#e8f3ff", blur(sp, 0.7) * 1.6 * smoothstep(HOR + 100, H, yy))

    alpha = np.maximum(alpha, bank_m)
    # цвет fg-слоя, который поверх неба даёт ровно comp_rgb
    a3 = np.maximum(alpha[:, :, None], 1e-3)
    fg_final = np.clip((comp_rgb - sky * (1 - alpha[:, :, None])) / a3, 0, 1)

    # сияния (два варианта для анимации)
    em_a = aurora_emission(seed + 100, base_y=290, strength=0.8) + \
        aurora_emission(seed + 140, base_y=470, amp=(40, 20), height=(120, 220), strength=0.4,
                        low="#5dffa4", mid="#2cc7b7", top="#6a4cff", width_mul=1.6)
    em_b = aurora_emission(seed + 200, base_y=310, strength=0.78) + \
        aurora_emission(seed + 240, base_y=455, amp=(46, 18), height=(140, 230), strength=0.38,
                        low="#6effb0", mid="#36cfc0", top="#7a52ff", width_mul=1.4)
    # сияние должно быть только над горизонтом
    sky_only = smoothstep(HOR + 4, HOR - 60, yy)
    em_a *= sky_only[:, :, None]
    em_b *= sky_only[:, :, None]
    return sky, fg_final, alpha, em_a, em_b


def preview(sky, fg, alpha, em):
    img = sky + em
    img = img * (1 - alpha[:, :, None]) + fg * alpha[:, :, None]
    return img


# ============================================================ общие детали

def moon(img, cx, cy, r=34, halo=260, strength=1.0, color="#f3f6ff"):
    m = radial(W, H, cx, cy, r, r, power=0.08)
    m = np.clip(m * 3, 0, 1)
    # «моря» на луне
    mar = fbm(W, H, 14, 14, octaves=3, seed=5)
    disc = m * (0.86 + 0.14 * mar)
    over(img, color, disc * strength)
    add_light(img, "#9fb7ff", radial(W, H, cx, cy, halo, halo, power=2.6) * 0.42 * strength)
    add_light(img, "#dfe8ff", radial(W, H, cx, cy, r * 2.4, r * 2.4, power=2.0) * 0.35 * strength)
    return img


def hummocks(img, alpha, y0, x0, x1, scale, seed, lit="#8ea9cf", dark="#1f2e49", light_dir=1.0,
             cap="#c6d6ee", count=None, jitter=1.0):
    """Гряда торосов: грани, освещённые с одной стороны."""
    rng = np.random.default_rng(seed)
    lit_p, dark_p, caps = [], [], []
    x = x0
    while x < x1:
        w = scale * rng.uniform(0.6, 1.6)
        h = scale * rng.uniform(0.35, 1.1)
        b = y0 + rng.uniform(-0.12, 0.12) * scale * jitter
        tx = x + w * rng.uniform(0.3, 0.7)
        ty = b - h
        lft = (x, b)
        rgt = (x + w, b)
        mid_base = (tx + rng.uniform(-0.15, 0.15) * w, b)
        face_l = [lft, (tx, ty), mid_base]
        face_r = [mid_base, (tx, ty), rgt]
        if light_dir > 0:
            dark_p.append(face_l)
            lit_p.append(face_r)
        else:
            lit_p.append(face_l)
            dark_p.append(face_r)
        caps.append([(tx - w * 0.12, ty + h * 0.14), (tx, ty), (tx + w * 0.12, ty + h * 0.16)])
        x += w * rng.uniform(0.45, 0.85)
    md = mask_poly(W, H, dark_p)
    ml = mask_poly(W, H, lit_p)
    mc = mask_poly(W, H, caps)
    tex = fbm(W, H, max(4, scale / 4), max(4, scale / 4), octaves=3, seed=seed + 1)
    over(img, rgb(dark) * (0.85 + 0.3 * tex)[:, :, None], md)
    over(img, rgb(lit) * (0.85 + 0.25 * tex)[:, :, None], ml)
    over(img, cap, mc * 0.6)
    if alpha is not None:
        alpha[:] = np.maximum(alpha, np.maximum(md, ml))
    return img


def ice_field(hor, seed, far="#16243d", near="#2b3f62", moonx=1500):
    g = vgrad(W, H, [(0, far), (hor / H, far), (hor / H + 0.01, "#1b2b46"), (1, near)])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    persp = smoothstep(hor, H, yy)
    sast = fbm(W, H, 300, 9, octaves=4, seed=seed)
    g *= (0.9 + 0.22 * sast * (0.3 + 0.7 * persp))[:, :, None]
    # лунный отсвет на снегу
    add_light(g, "#7f9cc8", radial(W, H, moonx, hor + 40, 900, 260, 2.0) * 0.12)
    return g


# ============================================================ морской лёд

def ice_scene(seed=31, brothers=True, aurora=True):
    hor = 610
    sky = night_sky(seed, hor=hor, nstars=2200, milky=False)
    if aurora:
        em = aurora_emission(seed + 3, base_y=250, amp=(60, 30), height=(160, 300), strength=0.35,
                             low="#63ffb5", mid="#2ec9b8", top="#6a4cff")
        yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
        em *= smoothstep(hor, hor - 80, yy)[:, :, None]
        sky += em
    moon(sky, 1510, 190, r=30)
    img = sky.copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    field = ice_field(hor, seed)
    over(img, field, (yy >= hor).astype(np.float32))
    # дальний берег слева
    xs = np.arange(W, dtype=np.float32)
    coast = hor - 4 - 22 * noise1d(W, 160, seed + 4) * smoothstep(800, 0, xs)
    over(img, "#121d33", blur((yy >= coast[None, :]).astype(np.float32), 0.8) * (yy < hor + 6))
    if brothers:
        # Три Брата — три скалы на горизонте
        polys = []
        for (cx, hgt, wid) in ((1190, 74, 40), (1248, 98, 46), (1300, 62, 36)):
            polys.append([(cx - wid, hor + 2), (cx - wid * 0.4, hor - hgt * 0.7), (cx - 4, hor - hgt),
                          (cx + wid * 0.3, hor - hgt * 0.8), (cx + wid, hor + 2)])
        rk = mask_poly(W, H, polys)
        over(img, "#0b1322", rk)
        add_light(img, "#8aa6d6", np.clip(rk - shift(rk, -2, 2), 0, 1) * 0.35)
        # пар над водой у скал (намёк на полынью)
        mist = radial(W, H, 1245, hor - 10, 220, 46, 1.6) * fbm(W, H, 40, 12, octaves=3, seed=seed + 8)
        add_light(img, "#5b7bb0", mist * 0.25)
    # гряды торосов от дальних к ближним
    hummocks(img, None, hor + 26, -40, 1960, 22, seed + 10)
    hummocks(img, None, hor + 70, 200, 1300, 40, seed + 11)
    hummocks(img, None, hor + 150, -60, 700, 80, seed + 12)
    hummocks(img, None, hor + 190, 1350, 1990, 95, seed + 13)
    hummocks(img, None, H + 10, -100, 360, 210, seed + 14)
    hummocks(img, None, H + 20, 1640, 2050, 230, seed + 15)
    img *= vignette(W, H, 0.45)[:, :, None]
    return img


def headlights():
    """Слой света фар (RGBA)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.zeros((H, W), np.float32)
    for cx in (800, 1120):
        # конус расширяется к горизонту
        t = np.clip((H + 40 - yy) / (H + 40 - 640), 0, 1)
        half = 60 + 520 * t
        center = cx + (960 - cx) * t * 0.55
        d = np.abs(xx - center) / half
        cone = np.clip(1 - d, 0, 1) ** 1.4 * (yy > 640)
        fall = (1 - t) ** 0.8 * 0.85 + 0.08
        a += cone * fall * smoothstep(640, 700, yy)
    tex = fbm(W, H, 120, 20, octaves=3, seed=4)
    a = blur(a * (0.85 + 0.3 * tex), 6) * 0.55
    col = np.zeros((H, W, 3), np.float32)
    col[:] = rgb("#fff1d2")
    return col, np.clip(a, 0, 1)


# ============================================================ буря

def storm_scene(seed=41, beacon=False):
    img = vgrad(W, H, [(0, "#1a2436"), (0.5, "#2a3850"), (0.62, "#33435d"), (1, "#26344c")])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # косые полосы метели
    u = (xx + yy * 0.55)
    v = (yy - xx * 0.12)
    n1 = fbm(W, H, 260, 18, octaves=4, seed=seed)
    sheared = np.zeros_like(n1)
    # имитация сдвига: несколько слоёв со смещением
    for k in range(5):
        sheared += shift(n1, int(k * 36), int(k * 20)) * (0.6 ** k)
    sheared /= sheared.max()
    add_light(img, "#9fb2cc", smoothstep(0.35, 0.95, sheared) * 0.28)
    gust = fbm(W, H, 500, 300, octaves=3, seed=seed + 1)
    add_light(img, "#b9c8dc", gust * 0.12)
    # едва видимые торосы
    alpha = np.zeros((H, W), np.float32)
    hummocks(img, None, 760, -60, 2000, 60, seed + 5, lit="#55698a", dark="#2b3a54", cap="#7d90ad")
    haze = vgrad(W, H, [(0, "#3a4b66"), (1, "#3a4b66")])
    over(img, haze, np.full((H, W), 0.35, np.float32))
    if beacon:
        b = radial(W, H, 1320, 540, 140, 140, 2.2)
        add_light(img, "#ff4747", b * 0.55)
        add_light(img, "#ffd0d0", radial(W, H, 1320, 540, 10, 10, 1.0) * 0.9)
    img *= vignette(W, H, 0.5)[:, :, None]
    return img


# ============================================================ станция «Полынья»

def polynya_ext(seed=51):
    hor = 640
    sky = night_sky(seed, hor=hor, nstars=2400, milky=True)
    em = aurora_emission(seed + 3, base_y=260, amp=(50, 30), height=(150, 260), strength=0.22,
                         low="#5effae", mid="#2cc4b6", top="#6a4cff")
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sky += em * smoothstep(hor, hor - 80, yy)[:, :, None]
    moon(sky, 420, 170, r=28, strength=0.9)
    img = sky.copy()
    field = ice_field(hor, seed, moonx=420)
    over(img, field, (yy >= hor).astype(np.float32))
    xs = np.arange(W, dtype=np.float32)
    # мыс, на котором стоит станция
    cape = hor - 60 * smoothstep(300, 900, xs) * smoothstep(1950, 1500, xs) - 10 * noise1d(W, 90, seed + 1)
    cm = blur((yy >= cape[None, :]).astype(np.float32), 1.0)
    cape_col = vgrad(W, H, [(0, "#1c2b46"), (0.6, "#22355a"), (1, "#2d4266")])
    over(img, cape_col, cm * (yy < hor + 200))

    S, lines, wins = [], [], []
    base = 700
    # барак 1 (жилой, с тусклым окном)
    S.append([(760, base), (760, base - 120), (1000, base - 168), (1240, base - 120), (1240, base)])
    wins.append((900, base - 92, 948, base - 56))
    # барак 2 (склад), полуразрушенный
    S.append([(1330, base + 6), (1330, base - 84), (1500, base - 112), (1560, base - 96), (1560, base + 6)])
    # дверь, вывеска
    S.append([(1060, base), (1060, base - 74), (1110, base - 74), (1110, base)])
    # труба
    S.append([(1150, base - 150), (1150, base - 190), (1170, base - 190), (1170, base - 140)])
    # покосившаяся мачта
    lines.append([(1640, base + 4), (1730, 250)])
    lines.append([(1660, base + 4), (1734, 252)])
    for i in range(14):
        t0, t1 = i / 14, (i + 1) / 14
        ax = 1640 + 90 * t0; ay = base + 4 + (250 - base - 4) * t0
        bx = 1660 + 74 * t1; by = base + 4 + (252 - base - 4) * t1
        lines.append([(ax, ay), (bx, by)])
    lines.append(catenary(1732, 300, 1900, 690, 20))
    # столбы старой изгороди
    for i, px in enumerate(range(560, 760, 46)):
        lines.append([(px, base + 14 + i), (px + 3, base - 18 + i)])
    # снегоход Аси
    S.append(path((600, base + 22), ((580, base + 22), (585, base + 8), (600, base + 6)),
                  ((660, base + 2),), ((676, base - 14),), ((700, base - 14),), ((712, base + 22),)))
    sil = np.maximum(mask_poly(W, H, S), mask_lines(W, H, lines, width=3))
    body = vgrad(W, H, [(0, "#0a1120"), (1, "#0e1729")])
    over(img, body, sil)
    top = np.clip(sil - shift(sil, 0, 6), 0, 1)
    add_light(img, "#a9bedf", top * 0.55)
    # высокие сугробы у стен
    dr = blur(mask_ellipses(W, H, [(700, base - 60, 1290, base + 40), (1300, base - 40, 1600, base + 40)]), 8)
    drc = vgrad(W, H, [(0, "#2a3e62"), (1, "#22355a")]) * (0.9 + 0.2 * smoothstep(base + 30, base - 60, yy))[:, :, None]
    over(img, drc, dr * 0.85 * (yy > base - 70))
    # тусклое окно (керосиновая лампа)
    wm = mask_rects(W, H, wins)
    over(img, "#ffad55", wm * 0.9)
    add_light(img, "#ff9a3c", blur(wm, 14) * 1.6)
    add_light(img, "#ffb066", radial(W, H, 924, base + 30, 150, 30, 1.6) * 0.18)
    # вывеска «ПОЛЫНЬЯ»
    plank = mask_poly(W, H, [[(1028, base - 108), (1146, base - 112), (1148, base - 88), (1030, base - 84)]])
    over(img, "#1a2233", plank)
    tm = text_mask(W, H, "ПОЛЫНЬЯ", "/usr/share/fonts/truetype/ibm-plex/IBMPlexSans-Bold.ttf", 15,
                   (1088, base - 98), anchor="mm", ss=3, rotate=1.5)
    worn = smoothstep(0.25, 0.6, fbm(W, H, 4, 4, octaves=2, seed=seed + 9))
    over(img, "#8f9cb3", tm * worn * 0.8)
    # дым из трубы
    smoke = np.zeros((H, W), np.float32)
    for i in range(18):
        cy = base - 200 - i * 22
        cx = 1160 + i * 9 + 6 * np.sin(i * 0.8)
        r = 12 + i * 4
        smoke += radial(W, H, cx, cy, r, r * 0.8, 1.4) * (1 - i / 18)
    smoke *= 0.6 + 0.6 * fbm(W, H, 22, 22, octaves=3, seed=seed + 4)
    add_light(img, "#8b98b0", np.clip(smoke, 0, 1) * 0.28)
    # передний план — торосы
    hummocks(img, None, H + 30, -100, 520, 200, seed + 14, light_dir=-1)
    hummocks(img, None, H + 40, 1500, 2050, 180, seed + 15, light_dir=-1)
    img *= vignette(W, H, 0.45)[:, :, None]
    return img


# ============================================================ открытая вода

def open_water(seed=61):
    hor = 520
    sky = night_sky(seed, hor=hor, nstars=2200, milky=False)
    moon(sky, 980, 200, r=32, strength=1.0)
    img = sky.copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    over(img, ice_field(hor, seed, moonx=980), (yy >= hor).astype(np.float32))
    # полынья — неровное пятно чёрной воды
    cx, cy = 960, 760
    ang = np.arctan2((yy - cy) * 2.4, xx - cx)
    rad = np.sqrt(((xx - cx) / 1.0) ** 2 + ((yy - cy) * 2.4) ** 2)
    edge_r = 640 + 110 * np.sin(ang * 3 + 1.2) + 60 * np.sin(ang * 7 + 0.4)
    water = blur((rad < edge_r).astype(np.float32) * (yy > hor + 30), 2.0)
    wcol = vgrad(W, H, [(0, "#05080f"), (0.6, "#070c16"), (1, "#0a1220")])
    over(img, wcol, water)
    # лунная дорожка
    path_m = np.exp(-((xx - 980) / (18 + (yy - hor) * 0.22)) ** 2) * water
    ripple = 0.5 + 0.5 * np.sin(yy * 0.55 + 6 * fbm(W, H, 80, 6, octaves=3, seed=seed + 2))
    add_light(img, "#c9d8ff", path_m * smoothstep(0.55, 1.0, ripple) * 0.75)
    # кромка льда (светлая)
    rim = np.clip(water - shift(water, 0, 4), 0, 1) + np.clip(water - shift(water, 0, -3), 0, 1)
    add_light(img, "#c7d7f2", blur(rim, 1.0) * 0.6)
    # морской «дым» (пар над водой)
    mist = fbm(W, H, 90, 40, octaves=5, seed=seed + 3)
    colm = smoothstep(0.45, 0.85, mist) * blur(water, 30) * smoothstep(hor - 40, hor + 260, yy)
    add_light(img, "#5d6f93", colm * 0.55)
    hummocks(img, None, H + 30, -100, 600, 220, seed + 14, light_dir=1)
    hummocks(img, None, H + 30, 1400, 2050, 200, seed + 15, light_dir=1)
    img *= vignette(W, H, 0.5)[:, :, None]
    return img


# ============================================================ рассвет

def sunrise(seed=71):
    hor = 640
    sky = vgrad(W, H, [(0, "#14213f"), (0.25, "#2b4372"), (0.45, "#5d6f9e"), (0.53, "#b98aa3"),
                       (0.58, "#f1a37e"), (hor / H, "#ffc98d"), (1, "#ffc98d")])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sx, sy = 1180, hor + 8
    add_light(sky, "#ffd9a1", radial(W, H, sx, sy, 700, 260, 2.0) * 0.55)
    add_light(sky, "#fff2d8", radial(W, H, sx, sy, 160, 90, 1.8) * 0.8)
    # лёгкие облака, подсвеченные снизу
    cl = fbm(W, H, 380, 50, octaves=5, seed=seed)
    cloud = smoothstep(0.55, 0.8, cl) * smoothstep(120, 300, yy) * smoothstep(hor - 60, 380, yy)
    over(sky, "#e7a18f", cloud * 0.35)
    add_light(sky, "#ffd7b0", cloud * smoothstep(250, hor, yy) * 0.2)
    stars(sky, 300, seed + 2, 260, fade=200, big=5)
    # солнце — краешек над горизонтом
    sun = np.clip((1 - np.sqrt(((xx - sx) / 64) ** 2 + ((yy - sy) / 64) ** 2)) * 8, 0, 1) * (yy < hor)
    over(sky, "#fff6e0", sun)
    img = sky.copy()
    field = vgrad(W, H, [(0, "#8a7fa6"), (hor / H, "#c39bb0"), (hor / H + 0.03, "#9d8fb6"), (1, "#5b6a9a")])
    persp = smoothstep(hor, H, yy)
    field *= (0.92 + 0.16 * fbm(W, H, 300, 10, octaves=4, seed=seed + 3) * (0.3 + persp))[:, :, None]
    over(img, field, (yy >= hor).astype(np.float32))
    # солнечная дорожка на снегу
    add_light(img, "#ffcf9a", np.exp(-((xx - sx) / (40 + (yy - hor) * 0.9)) ** 2) * (yy > hor) * 0.35)
    hummocks(img, None, hor + 30, -40, 1960, 26, seed + 10, lit="#f2b49c", dark="#5b5f8f", cap="#ffe0c8",
             light_dir=1)
    hummocks(img, None, hor + 120, 1300, 1990, 70, seed + 12, lit="#f0b39b", dark="#4d5687",
             cap="#ffe3cf", light_dir=-1)
    # станция слева — силуэт с огоньками
    S = [[(130, hor + 40), (130, hor - 30), (300, hor - 52), (470, hor - 30), (470, hor + 40)],
         [(520, hor + 40), (520, hor - 10), (640, hor - 10), (640, hor + 40)]]
    lines = [[(700, hor + 44), (712, hor - 300)], [(722, hor + 44), (712, hor - 300)]]
    sil = np.maximum(mask_poly(W, H, S), mask_lines(W, H, lines, width=3))
    over(img, "#2a2b4d", sil)
    add_light(img, "#ffb36b", blur(mask_rects(W, H, [(200, hor - 12, 222, hor + 4), (380, hor - 12, 402, hor + 4)]), 3) * 1.4)
    add_light(img, "#ff4a4a", radial(W, H, 712, hor - 304, 14, 14, 1.2) * 0.9)
    hummocks(img, None, H + 30, -100, 500, 200, seed + 14, lit="#e9a998", dark="#3f4677", cap="#ffd8c4",
             light_dir=1)
    hummocks(img, None, H + 40, 1550, 2050, 190, seed + 15, lit="#e9a998", dark="#3f4677", cap="#ffd8c4",
             light_dir=-1)
    img *= vignette(W, H, 0.35)[:, :, None]
    return img


# ============================================================ торосы v2 (нагромождение плит)

def hummocks(img, alpha, y0, x0, x1, scale, seed, lit="#7f97bd", dark="#1f2e49", light_dir=1.0,
             cap="#b9cbe6", count=None, jitter=1.0, snow=None, fade=0.0):
    """
    Гряда торосов из наклонных ледяных плит. Переопределяет старую версию.
    lit — цвет освещённой кромки, dark — тень, cap — снег у подножия.
    fade — 0..1, насколько «утонуть» в дымке (для дальних гряд).
    """
    rng = np.random.default_rng(seed)
    dark_c, lit_c = rgb(dark), rgb(lit)
    slabs = []
    x = x0
    while x < x1:
        w = scale * rng.uniform(0.7, 2.0)
        t = scale * rng.uniform(0.16, 0.32)
        sgn = 1 if rng.random() < 0.5 else -1
        ang = sgn * rng.uniform(0.25, 1.15)
        cx = x + w * 0.5
        cy = y0 - scale * rng.uniform(0.05, 0.55) * jitter
        dx, dy = np.cos(ang), np.sin(ang)
        nx, ny = -dy, dx
        c = np.array([cx, cy])
        d = np.array([dx, dy])
        n = np.array([nx, ny])
        p = [c - d * w / 2 - n * t / 2, c + d * w / 2 - n * t / 2, c + d * w / 2 + n * t / 2, c - d * w / 2 + n * t / 2]
        # верхняя длинная грань (та, что выше на экране)
        e1 = (p[0], p[1])
        e2 = (p[3], p[2])
        top = e1 if (e1[0][1] + e1[1][1]) < (e2[0][1] + e2[1][1]) else e2
        nn = n if top is e2 else -n
        edge = [top[0], top[1], top[1] - nn * t * 0.45, top[0] - nn * t * 0.45]
        # насколько плита «смотрит» на свет
        facing = 0.5 + 0.5 * np.sign(light_dir) * np.sign(-ang) * min(1.0, abs(ang))
        shade = rng.uniform(0.85, 1.2)
        slabs.append(([tuple(q) for q in p], [tuple(q) for q in edge], facing, shade))
        x += w * rng.uniform(0.3, 0.65)
    rng.shuffle(slabs)
    tex = fbm(W, H, max(4, scale / 3), max(4, scale / 3), octaves=3, seed=seed + 1)
    allm = np.zeros((H, W), np.float32)
    for poly, edge, facing, shade in slabs:
        m = mask_poly(W, H, [poly], ss=2)
        body = (dark_c * (1 - 0.35 * facing) + lit_c * 0.35 * facing) * shade
        over(img, body * (0.88 + 0.24 * tex)[:, :, None], m)
        me = mask_poly(W, H, [edge], ss=2)
        over(img, lit_c * shade, me * (0.55 + 0.45 * facing))
        allm = np.maximum(allm, m)
    # снежный надув у подножия — прячет «закопанные» части
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xs = np.arange(W, dtype=np.float32)
    top_line = y0 - scale * (0.12 + 0.18 * noise1d(W, scale * 1.6, seed + 3))
    inside = (xs >= x0 - scale) & (xs <= x1 + scale)
    m = ((yy >= top_line[None, :]) & (yy <= y0 + scale * 0.45) & inside[None, :]).astype(np.float32)
    m = blur(m, max(1.0, scale * 0.06))
    snow_c = rgb(snow) if snow else (rgb(cap) * 0.55 + dark_c * 0.45)
    shade = 0.9 + 0.2 * smoothstep(y0 + scale * 0.4, top_line[None, :], yy)
    over(img, snow_c * shade[:, :, None], m * 0.92)
    add_light(img, cap, np.clip(m - shift(m, 0, max(1, int(scale * 0.05))), 0, 1) * 0.25)
    if fade > 0:
        haze = np.maximum(allm, m)
        over(img, "#1a2a45", haze * fade)
    if alpha is not None:
        alpha[:] = np.maximum(alpha, np.maximum(allm, m))
    return img


def ice_scene(seed=31, brothers=True, aurora=True):
    hor = 610
    sky = night_sky(seed, hor=hor, nstars=2200, milky=False)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if aurora:
        em = aurora_emission(seed + 3, base_y=250, amp=(60, 30), height=(160, 300), strength=0.35,
                             low="#63ffb5", mid="#2ec9b8", top="#6a4cff")
        em *= smoothstep(hor, hor - 80, yy)[:, :, None]
        sky += em
    moon(sky, 1510, 190, r=30)
    img = sky.copy()
    field = ice_field(hor, seed)
    over(img, field, (yy >= hor).astype(np.float32))
    xs = np.arange(W, dtype=np.float32)
    coast = hor - 4 - 22 * noise1d(W, 160, seed + 4) * smoothstep(800, 0, xs)
    over(img, "#121d33", blur((yy >= coast[None, :]).astype(np.float32), 0.8) * (yy < hor + 6))
    if brothers:
        polys = []
        for (cx, hgt, wid) in ((1190, 64, 34), (1246, 88, 40), (1296, 54, 30)):
            polys.append([(cx - wid, hor + 2), (cx - wid * 0.45, hor - hgt * 0.72), (cx - 3, hor - hgt),
                          (cx + wid * 0.35, hor - hgt * 0.78), (cx + wid, hor + 2)])
        rk = mask_poly(W, H, polys)
        over(img, "#0b1322", rk)
        add_light(img, "#8aa6d6", np.clip(rk - shift(rk, -2, 2), 0, 1) * 0.35)
        mist = radial(W, H, 1245, hor - 6, 240, 40, 1.6) * fbm(W, H, 60, 10, octaves=3, seed=seed + 8)
        add_light(img, "#5b7bb0", mist * 0.28)
    hummocks(img, None, hor + 18, -40, 1960, 12, seed + 10, lit="#4f6488", dark="#1a2842", fade=0.25)
    hummocks(img, None, hor + 60, 150, 1250, 26, seed + 11, lit="#58709a", dark="#1b2a45", fade=0.15)
    hummocks(img, None, hor + 140, -80, 640, 60, seed + 12, lit="#6880aa", dark="#1c2b47")
    hummocks(img, None, hor + 175, 1380, 2000, 70, seed + 13, lit="#6880aa", dark="#1c2b47")
    hummocks(img, None, H + 20, -120, 420, 150, seed + 14, lit="#7890ba", dark="#1d2c48")
    hummocks(img, None, H + 30, 1600, 2060, 170, seed + 15, lit="#7890ba", dark="#1d2c48")
    img *= vignette(W, H, 0.45)[:, :, None]
    return img


def headlights():
    """Слой света фар (RGBA): пятно на снегу и два слабых луча в воздухе."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    spot = radial(W, H, 960, 900, 820, 230, power=1.6) * smoothstep(660, 760, yy)
    beams = np.zeros((H, W), np.float32)
    for cx in (820, 1100):
        t = np.clip((H + 60 - yy) / (H + 60 - 620), 0, 1)
        half = 40 + 380 * t
        center = cx + (960 - cx) * t * 0.35
        d = np.abs(xx - center) / half
        beams += np.clip(1 - d, 0, 1) ** 2.0 * (1 - t) ** 1.2 * (yy > 620)
    tex = fbm(W, H, 140, 24, octaves=3, seed=4)
    a = spot * (0.8 + 0.4 * tex) * 0.55 + blur(beams, 8) * 0.22
    col = np.zeros((H, W, 3), np.float32)
    col[:] = rgb("#ffefd0")
    return col, np.clip(a, 0, 1)


def storm_scene(seed=41, beacon=False):
    img = vgrad(W, H, [(0, "#1a2436"), (0.5, "#2a3850"), (0.62, "#33435d"), (1, "#26344c")])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    big = fbm(W + 400, H + 300, 260, 16, octaves=4, seed=seed)
    acc = np.zeros((H, W), np.float32)
    for k in range(6):
        acc += big[k * 30:k * 30 + H, k * 60:k * 60 + W] * (0.65 ** k)
    acc /= acc.max()
    add_light(img, "#9fb2cc", smoothstep(0.38, 0.95, acc) * 0.26)
    gust = fbm(W, H, 500, 300, octaves=3, seed=seed + 1)
    add_light(img, "#b9c8dc", gust * 0.12)
    hummocks(img, None, 770, -60, 2000, 40, seed + 5, lit="#566a8b", dark="#2c3b55", cap="#6f83a3",
             snow="#3b4c68")
    over(img, "#3a4b66", np.full((H, W), 0.4, np.float32))
    if beacon:
        add_light(img, "#ff4747", radial(W, H, 1320, 560, 150, 150, 2.2) * 0.55)
        add_light(img, "#ffd0d0", radial(W, H, 1320, 560, 9, 9, 1.0) * 0.9)
    img *= vignette(W, H, 0.5)[:, :, None]
    return img


def polynya_ext(seed=51):
    hor = 600
    sky = night_sky(seed, hor=hor, nstars=2400, milky=True)
    em = aurora_emission(seed + 3, base_y=230, amp=(50, 30), height=(150, 260), strength=0.22,
                         low="#5effae", mid="#2cc4b6", top="#6a4cff")
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sky += em * smoothstep(hor, hor - 80, yy)[:, :, None]
    moon(sky, 380, 150, r=28, strength=0.9)
    img = sky.copy()
    over(img, ice_field(hor, seed, moonx=380), (yy >= hor).astype(np.float32))
    xs = np.arange(W, dtype=np.float32)
    cape = hor - 70 * smoothstep(150, 700, xs) * smoothstep(1990, 1500, xs) - 10 * noise1d(W, 90, seed + 1)
    cm = blur((yy >= cape[None, :]).astype(np.float32), 1.0)
    cape_col = vgrad(W, H, [(0, "#1c2b46"), (0.55, "#22355a"), (1, "#2d4266")])
    cape_col *= (0.92 + 0.14 * fbm(W, H, 240, 14, octaves=4, seed=seed + 2))[:, :, None]
    over(img, cape_col, cm)

    S, lines, wins = [], [], []
    base = 760
    # барак 1 (жилой)
    S.append([(560, base), (560, base - 190), (930, base - 262), (1300, base - 190), (1300, base)])
    wins.append((760, base - 150, 832, base - 96))
    # барак 2 (склад) — провалившаяся крыша
    S.append([(1390, base + 8), (1390, base - 130), (1560, base - 170), (1600, base - 128),
              (1640, base - 150), (1700, base - 140), (1700, base + 8)])
    # дверь
    S.append([(980, base), (980, base - 120), (1056, base - 120), (1056, base)])
    # труба
    S.append([(1120, base - 236), (1120, base - 300), (1148, base - 300), (1148, base - 220)])
    # покосившаяся мачта
    lines.append([(1760, base + 4), (1850, 120)])
    lines.append([(1790, base + 4), (1856, 124)])
    for i in range(16):
        t0, t1 = i / 16, (i + 1) / 16
        ax = 1760 + 90 * t0; ay = base + 4 + (120 - base - 4) * t0
        bx = 1790 + 66 * t1; by = base + 4 + (124 - base - 4) * t1
        lines.append([(ax, ay), (bx, by)])
    lines.append(catenary(1852, 200, 1930, 700, 10))
    # изгородь
    for i, px in enumerate(range(300, 560, 52)):
        lines.append([(px, base + 30 + i * 2), (px + 4, base - 16 + i * 2)])
    lines.append(catenary(300, base - 6, 560, base + 4, 10))
    # снегоход Аси
    S.append(path((350, base + 46), ((322, base + 46), (330, base + 24), (352, base + 20)),
                  ((430, base + 14),), ((452, base - 10),), ((486, base - 10),), ((500, base + 46),)))
    sil = np.maximum(mask_poly(W, H, S), mask_lines(W, H, lines, width=4))
    body = vgrad(W, H, [(0, "#0a1120"), (1, "#0e1729")])
    over(img, body, sil)
    # доски обшивки — едва заметные
    planks = mask_lines(W, H, [[(560, y), (1300, y)] for y in range(base - 180, base, 18)], width=1.2)
    add_light(img, "#2a3a58", planks * mask_poly(W, H, S[:1]) * 0.5)
    top = np.clip(sil - shift(sil, 0, 7), 0, 1)
    add_light(img, "#a9bedf", top * 0.55)
    dr = blur(mask_ellipses(W, H, [(480, base - 90, 1380, base + 60), (1360, base - 70, 1760, base + 60),
                                   (240, base + 10, 560, base + 70)]), 10)
    drc = vgrad(W, H, [(0, "#2a3e62"), (1, "#22355a")]) * \
        (0.9 + 0.22 * smoothstep(base + 40, base - 80, yy))[:, :, None]
    over(img, drc, dr * 0.88 * (yy > base - 100))
    wm = mask_rects(W, H, wins)
    cross = mask_lines(W, H, [[(796, base - 150), (796, base - 96)], [(760, base - 123), (832, base - 123)]], width=3)
    wm = np.clip(wm - cross, 0, 1)
    over(img, "#ffad55", wm * 0.92)
    add_light(img, "#ff9a3c", blur(wm, 20) * 1.5)
    add_light(img, "#ffb066", radial(W, H, 796, base + 60, 230, 40, 1.6) * 0.18)
    plank = mask_poly(W, H, [[(940, base - 172), (1098, base - 176), (1100, base - 140), (942, base - 136)]])
    over(img, "#1b2436", plank)
    tm = text_mask(W, H, "ПОЛЫНЬЯ", "/usr/share/fonts/truetype/ibm-plex/IBMPlexSans-Bold.ttf", 24,
                   (1020, base - 156), anchor="mm", ss=3, rotate=1.2)
    worn = smoothstep(0.22, 0.6, fbm(W, H, 5, 5, octaves=2, seed=seed + 9))
    over(img, "#9aa7bd", tm * worn * 0.85)
    smoke = np.zeros((H, W), np.float32)
    for i in range(20):
        cy = base - 320 - i * 24
        cx = 1134 + i * 10 + 8 * np.sin(i * 0.8)
        r = 14 + i * 4.5
        smoke += radial(W, H, cx, cy, r, r * 0.8, 1.4) * (1 - i / 20)
    smoke *= 0.6 + 0.6 * fbm(W, H, 22, 22, octaves=3, seed=seed + 4)
    add_light(img, "#8b98b0", np.clip(smoke, 0, 1) * 0.26)
    hummocks(img, None, H + 30, -120, 330, 150, seed + 14, light_dir=-1, lit="#7890ba", dark="#1d2c48")
    hummocks(img, None, H + 40, 1660, 2060, 140, seed + 15, light_dir=-1, lit="#7890ba", dark="#1d2c48")
    img *= vignette(W, H, 0.45)[:, :, None]
    return img


def open_water(seed=61):
    hor = 520
    sky = night_sky(seed, hor=hor, nstars=2200, milky=False)
    moon(sky, 980, 190, r=30, strength=1.0)
    img = sky.copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    over(img, ice_field(hor, seed, moonx=980), (yy >= hor).astype(np.float32))
    # разводье: полоса воды, расширяющаяся к зрителю
    t = np.clip((yy - hor) / (H - hor), 0, 1)
    xsn = noise1d(H, 40, seed + 1, 4)
    left = 960 - (60 + 900 * t ** 1.3) + 140 * (xsn[:, None] - 0.5) * t + 60 * np.sin(yy * 0.012)
    right = 960 + (40 + 820 * t ** 1.3) + 160 * (noise1d(H, 50, seed + 2, 4)[:, None] - 0.5) * t
    water = ((xx > left) & (xx < right) & (yy > hor + 12)).astype(np.float32)
    water = blur(water, 1.6)
    wcol = vgrad(W, H, [(0, "#04070d"), (0.6, "#060b15"), (1, "#0a1220")])
    over(img, wcol, water)
    # толщина льда у кромки: светлая полоска + тёмная стенка
    rim = np.clip(water - shift(water, 0, 5), 0, 1)
    add_light(img, "#b8c9e6", blur(rim, 0.8) * 0.55)
    side = np.clip(shift(water, 3, 0) - water, 0, 1) + np.clip(shift(water, -3, 0) - water, 0, 1)
    add_light(img, "#9fb4d8", side * 0.35 * (yy > hor + 20))
    # лунная дорожка
    path_m = np.exp(-((xx - 980) / (16 + (yy - hor) * 0.2)) ** 2) * water
    ripple = 0.5 + 0.5 * np.sin(yy * 0.5 + 7 * fbm(W, H, 90, 6, octaves=3, seed=seed + 2))
    add_light(img, "#c9d8ff", path_m * smoothstep(0.55, 1.0, ripple) * 0.75)
    # морской «дым» — горизонтальные пряди над водой
    mist = fbm(W, H, 260, 14, octaves=5, seed=seed + 3)
    region = blur(water, 25) * smoothstep(hor - 10, hor + 200, yy)
    add_light(img, "#55688c", smoothstep(0.5, 0.9, mist) * region * 0.5)
    rise = fbm(W, H, 30, 160, octaves=4, seed=seed + 5)
    add_light(img, "#4a5d80", smoothstep(0.55, 0.9, rise) * blur(water, 40) * 0.25)
    hummocks(img, None, hor + 30, -40, 1960, 14, seed + 10, lit="#4f6488", dark="#1a2842", fade=0.2)
    hummocks(img, None, H + 30, -120, 380, 170, seed + 14, light_dir=1, lit="#7890ba", dark="#1d2c48")
    hummocks(img, None, H + 30, 1560, 2060, 160, seed + 15, light_dir=1, lit="#7890ba", dark="#1d2c48")
    img *= vignette(W, H, 0.5)[:, :, None]
    return img


def sunrise(seed=71):
    hor = 640
    sky = vgrad(W, H, [(0, "#14213f"), (0.25, "#2b4372"), (0.45, "#5d6f9e"), (0.53, "#b98aa3"),
                       (0.58, "#f1a37e"), (hor / H, "#ffc98d"), (1, "#ffc98d")])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sx, sy = 1180, hor + 8
    add_light(sky, "#ffd9a1", radial(W, H, sx, sy, 700, 260, 2.0) * 0.55)
    add_light(sky, "#fff2d8", radial(W, H, sx, sy, 160, 90, 1.8) * 0.8)
    cl = fbm(W, H, 380, 50, octaves=5, seed=seed)
    cloud = smoothstep(0.55, 0.8, cl) * smoothstep(120, 300, yy) * smoothstep(hor - 60, 380, yy)
    over(sky, "#e7a18f", cloud * 0.35)
    add_light(sky, "#ffd7b0", cloud * smoothstep(250, hor, yy) * 0.2)
    stars(sky, 300, seed + 2, 260, fade=200, big=5)
    sun = np.clip((1 - np.sqrt(((xx - sx) / 64) ** 2 + ((yy - sy) / 64) ** 2)) * 8, 0, 1) * (yy < hor)
    over(sky, "#fff6e0", sun)
    img = sky.copy()
    field = vgrad(W, H, [(0, "#8a7fa6"), (hor / H, "#c39bb0"), (hor / H + 0.03, "#9d8fb6"), (1, "#5b6a9a")])
    persp = smoothstep(hor, H, yy)
    field *= (0.92 + 0.16 * fbm(W, H, 300, 10, octaves=4, seed=seed + 3) * (0.3 + persp))[:, :, None]
    over(img, field, (yy >= hor).astype(np.float32))
    add_light(img, "#ffcf9a", np.exp(-((xx - sx) / (40 + (yy - hor) * 0.9)) ** 2) * (yy > hor) * 0.35)
    hummocks(img, None, hor + 22, -40, 1960, 14, seed + 10, lit="#f0b8a0", dark="#6d6c98",
             cap="#ffe0c8", snow="#a796b8", light_dir=1)
    hummocks(img, None, hor + 120, 1250, 1990, 48, seed + 12, lit="#f0b39b", dark="#575d8f",
             cap="#ffe3cf", snow="#9a8db5", light_dir=-1)
    S = [[(130, hor + 40), (130, hor - 30), (300, hor - 52), (470, hor - 30), (470, hor + 40)],
         [(520, hor + 40), (520, hor - 10), (640, hor - 10), (640, hor + 40)]]
    lines = [[(700, hor + 44), (712, hor - 300)], [(722, hor + 44), (712, hor - 300)]]
    sil = np.maximum(mask_poly(W, H, S), mask_lines(W, H, lines, width=3))
    over(img, "#2a2b4d", sil)
    add_light(img, "#ffb36b", blur(mask_rects(W, H, [(200, hor - 12, 222, hor + 4), (380, hor - 12, 402, hor + 4)]), 3) * 1.4)
    add_light(img, "#ff4a4a", radial(W, H, 712, hor - 304, 14, 14, 1.2) * 0.9)
    hummocks(img, None, H + 30, -120, 420, 150, seed + 14, lit="#eaa996", dark="#474c80",
             cap="#ffd8c4", snow="#8e86ad", light_dir=1)
    hummocks(img, None, H + 40, 1600, 2060, 150, seed + 15, lit="#eaa996", dark="#474c80",
             cap="#ffd8c4", snow="#8e86ad", light_dir=-1)
    img *= vignette(W, H, 0.35)[:, :, None]
    return img


# ============================================================ торосы v3 (глыбы)

def hummocks(img, alpha, y0, x0, x1, scale, seed, lit="#7f97bd", dark="#1f2e49", light_dir=1.0,
             cap="#b9cbe6", count=None, jitter=1.0, snow=None, fade=0.0):
    """Гряда торосов из угловатых глыб: тёмная грань, освещённая грань, снежная шапка."""
    rng = np.random.default_rng(seed)
    dark_c, lit_c, cap_c = rgb(dark), rgb(lit), rgb(cap)
    haze_c = rgb("#1a2a45")
    x = x0
    while x < x1:
        w = scale * rng.uniform(0.55, 1.5)
        h = scale * rng.uniform(0.35, 1.05)
        cx = x + w / 2
        base = y0 + rng.uniform(-0.08, 0.1) * scale * jitter
        k = int(rng.integers(4, 7))
        angs = np.sort(rng.uniform(np.pi * 1.08, np.pi * 1.92, k))
        pts = [(cx + np.cos(a) * w / 2 * rng.uniform(0.75, 1.0),
                base + np.sin(a) * h * rng.uniform(0.55, 1.0)) for a in angs]
        poly = [(cx - w / 2, base)] + pts + [(cx + w / 2, base)]
        ti = int(np.argmin([p[1] for p in pts]))
        apex = pts[ti]
        split = apex[0] + rng.uniform(-0.12, 0.12) * w
        if light_dir > 0:
            lit_poly = [apex] + pts[ti + 1:] + [(cx + w / 2, base), (split, base)]
        else:
            lit_poly = [(cx - w / 2, base)] + pts[:ti] + [apex, (split, base)]
        shade = rng.uniform(0.85, 1.15)
        tone = rng.uniform(0.0, 0.25)
        loc = poly_local(poly, ss=2)
        over_local(img, (dark_c * (1 - tone) + lit_c * tone) * shade * (1 - fade) + haze_c * fade, loc)
        if len(lit_poly) >= 3:
            over_local(img, lit_c * shade * (1 - fade) + haze_c * fade, poly_local(lit_poly, ss=2),
                       0.75 + 0.25 * rng.random())
        # снежная шапка у вершины
        cw = w * rng.uniform(0.12, 0.22)
        capp = [(apex[0] - cw, apex[1] + h * 0.16), apex, (apex[0] + cw * 0.9, apex[1] + h * 0.2),
                (apex[0] + cw * 0.2, apex[1] + h * 0.26)]
        over_local(img, cap_c * (1 - fade) + haze_c * fade, poly_local(capp, ss=2), 0.55)
        if alpha is not None and loc is not None:
            yy0, yy1, xx0, xx1, m = loc
            alpha[yy0:yy1, xx0:xx1] = np.maximum(alpha[yy0:yy1, xx0:xx1], m)
        x += w * rng.uniform(0.35, 0.7)
    # мягкий снежный надув у подножия
    if snow is not None or True:
        xs = np.arange(W, dtype=np.float32)
        snow_c = rgb(snow) if snow else (cap_c * 0.35 + dark_c * 0.65)
        yb0 = int(max(0, y0 - scale * 0.25))
        yb1 = int(min(H, y0 + scale * 0.35))
        if yb1 > yb0:
            yy = np.arange(yb0, yb1, dtype=np.float32)[:, None]
            top = y0 - scale * (0.05 + 0.2 * noise1d(W, max(8, scale * 1.3), seed + 3))[None, :]
            inside = ((xs >= x0) & (xs <= x1))[None, :]
            m = np.clip((yy - top) / max(2.0, scale * 0.08), 0, 1) * inside
            m *= np.clip((y0 + scale * 0.33 - yy) / (scale * 0.3), 0, 1)
            m = blur(m, max(1.0, scale * 0.05))
            reg = img[yb0:yb1]
            reg[:] = reg * (1 - m[:, :, None] * 0.85) + (snow_c * (1 - fade) + haze_c * fade) * m[:, :, None] * 0.85
    return img


def open_water(seed=61):
    hor = 520
    sky = night_sky(seed, hor=hor, nstars=2200, milky=False)
    moon(sky, 980, 190, r=30, strength=1.0)
    img = sky.copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    over(img, ice_field(hor, seed, moonx=980), (yy >= hor).astype(np.float32))
    rng = np.random.default_rng(seed)
    # угловатый контур полыньи
    pts = []
    n = 64
    for i in range(n):
        a = 2 * np.pi * i / n
        r = 1.0 + 0.06 * rng.standard_normal() + 0.08 * np.sin(a * 3 + 0.5) + 0.05 * np.sin(a * 7)
        x = 960 + np.cos(a) * 820 * r
        y = 735 + np.sin(a) * 175 * r
        pts.append((x, y))
    water = mask_poly(W, H, [pts])
    wcol = vgrad(W, H, [(0, "#04070d"), (0.6, "#060b15"), (1, "#0a1220")])
    over(img, wcol, water)
    rim_top = np.clip(water - shift(water, 0, 6), 0, 1)
    add_light(img, "#b8c9e6", rim_top * 0.5)
    rim_bot = np.clip(water - shift(water, 0, -7), 0, 1)
    add_light(img, "#8ea4cc", rim_bot * 0.45)
    path_m = np.exp(-((xx - 980) / (14.0 + np.clip(yy - hor, 0, None) * 0.22)) ** 2) * water
    ripple = 0.5 + 0.5 * np.sin(yy * 0.5 + 7 * fbm(W, H, 90, 6, octaves=3, seed=seed + 2))
    add_light(img, "#c9d8ff", path_m * smoothstep(0.55, 1.0, ripple) * 0.8)
    mist = fbm(W, H, 260, 14, octaves=5, seed=seed + 3)
    region = blur(water, 30) * smoothstep(hor - 20, hor + 180, yy)
    add_light(img, "#55688c", smoothstep(0.5, 0.9, mist) * region * 0.55)
    rise = fbm(W, H, 26, 140, octaves=4, seed=seed + 5)
    add_light(img, "#4a5d80", smoothstep(0.55, 0.9, rise) * blur(water, 50) * smoothstep(900, 500, yy) * 0.3)
    hummocks(img, None, hor + 24, -40, 1960, 14, seed + 10, lit="#4f6488", dark="#1a2842", fade=0.25)
    hummocks(img, None, H + 30, -120, 380, 150, seed + 14, light_dir=1, lit="#7890ba", dark="#1d2c48")
    hummocks(img, None, H + 30, 1560, 2060, 150, seed + 15, light_dir=1, lit="#7890ba", dark="#1d2c48")
    img *= vignette(W, H, 0.5)[:, :, None]
    return img
