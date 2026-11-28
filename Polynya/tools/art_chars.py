# -*- coding: utf-8 -*-
"""
Персонажи — силуэты в контровом свете (полярная ночь: лица в тени, видны контуры).
Каждый спрайт 900x1080 RGBA.
"""

import numpy as np
from artlib import *  # noqa

CW, CH = 900, 1080


def fuzzy(pts, amp, freq, seed):
    """Неровный «меховой» контур: смещаем точки вдоль нормали шумом."""
    rng = np.random.default_rng(seed)
    p = np.array(pts, dtype=np.float32)
    n = len(p)
    out = []
    for i in range(n):
        a, b = p[i - 1], p[(i + 1) % n]
        t = b - a
        nrm = np.array([t[1], -t[0]])
        nrm /= (np.linalg.norm(nrm) + 1e-6)
        k = amp * (0.5 * np.sin(i * freq) + rng.uniform(-0.5, 1.0))
        out.append(tuple(p[i] + nrm * k))
    return out


def m(poly, ss=3):
    return mask_poly(CW, CH, [poly], ss=ss)


def ell(cx, cy, rx, ry, n=90):
    return [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]


class Figure:
    def __init__(self):
        self.col = np.zeros((CH, CW, 3), np.float32)
        self.alpha = np.zeros((CH, CW), np.float32)

    def part(self, mask, color, tex=None):
        c = rgb(color)
        if tex is not None:
            c = c[None, None, :] * tex[:, :, None]
        a = mask[:, :, None]
        self.col = self.col * (1 - a) + c * a
        self.alpha = np.maximum(self.alpha, mask)

    def light(self, left="#5fd6c8", right="#ffb35c", lk=1.0, rk=0.6, width=7, top=0.5):
        M = self.alpha
        yy = np.mgrid[0:CH, 0:CW][0].astype(np.float32)
        rimL = np.clip(M - shift(M, width, int(width * 0.4)), 0, 1)
        rimR = np.clip(M - shift(M, -width, int(width * 0.4)), 0, 1)
        rimT = np.clip(M - shift(M, 0, width), 0, 1)
        rimL = blur(rimL, 1.4) * M
        rimR = blur(rimR, 1.4) * M
        rimT = blur(rimT, 1.4) * M
        fade = smoothstep(1080, 380, yy)  # контур гаснет книзу
        self.col += rgb(left)[None, None, :] * (rimL * lk * fade)[:, :, None]
        self.col += rgb(right)[None, None, :] * (rimR * rk * fade)[:, :, None]
        self.col += (rgb(left) * 0.5 + rgb(right) * 0.5)[None, None, :] * (rimT * top * 0.6 * fade)[:, :, None]
        # мягкое свечение вокруг (атмосфера)
        halo = blur(M, 10) * (1 - M)
        self.halo = halo

    def finish(self, glow_col="#4fd8c4", glow=0.0):
        yy = np.mgrid[0:CH, 0:CW][0].astype(np.float32)
        # книзу фигура уходит в темноту (под текстбоксом)
        dark = 1 - 0.45 * smoothstep(650, 1080, yy)
        col = self.col * dark[:, :, None]
        a = self.alpha
        if glow > 0:
            h = blur(a, 14) * (1 - a) * glow
            col = col * a[:, :, None] + rgb(glow_col)[None, None, :] * h[:, :, None]
            a2 = np.clip(a + h, 0, 1)
            col = col / np.maximum(a2[:, :, None], 1e-4)
            a = a2
        return np.clip(col, 0, 1), np.clip(a, 0, 1)


def body_path(cx, neck_y, sh_y, sh_half, bottom_half, slope=50, neck_half=42):
    return path((cx - neck_half, neck_y),
                ((cx - neck_half, sh_y - slope * 0.6), (cx - sh_half * 0.55, sh_y - slope * 0.35), (cx - sh_half * 0.82, sh_y - 6)),
                ((cx - sh_half * 1.02, sh_y + 10), (cx - sh_half * 1.05, sh_y + 60), (cx - sh_half * 1.04, sh_y + 140)),
                ((cx - bottom_half, CH + 20),),
                ((cx + bottom_half, CH + 20),),
                ((cx + sh_half * 1.04, sh_y + 140),),
                ((cx + sh_half * 1.05, sh_y + 60), (cx + sh_half * 1.02, sh_y + 10), (cx + sh_half * 0.82, sh_y - 6)),
                ((cx + sh_half * 0.55, sh_y - slope * 0.35), (cx + neck_half, sh_y - slope * 0.6), (cx + neck_half, neck_y)))


def head_path(cx, top, chin, half_w, jaw=0.78):
    mid = (top + chin) / 2
    return path((cx, top),
                ((cx + half_w * 0.62, top), (cx + half_w, top + (mid - top) * 0.45), (cx + half_w, mid)),
                ((cx + half_w, mid + (chin - mid) * 0.5), (cx + half_w * jaw, chin - 18), (cx, chin)),
                ((cx - half_w * jaw, chin - 18), (cx - half_w, mid + (chin - mid) * 0.5), (cx - half_w, mid)),
                ((cx - half_w, top + (mid - top) * 0.45), (cx - half_w * 0.62, top), (cx, top)))


def texture(seed, cx=60, cy=60):
    return 0.85 + 0.3 * fbm(CW, CH, cx, cy, octaves=4, seed=seed)


# ====================================================================== Палыч

def palych():
    f = Figure()
    cx = 450
    # тулуп
    f.part(m(body_path(cx, 430, 560, 300, 360, slope=40, neck_half=70)), "#231f1c", texture(1, 80, 80))
    # меховой воротник
    collar = path((cx - 190, 470), ((cx - 230, 520), (cx - 200, 600), (cx - 120, 640)),
                  ((cx - 40, 600),), ((cx, 640),), ((cx + 40, 600),),
                  ((cx + 120, 640),), ((cx + 200, 600), (cx + 230, 520), (cx + 190, 470)),
                  ((cx + 120, 440), (cx - 120, 440), (cx - 190, 470)))
    f.part(m(fuzzy(collar, 7, 1.7, 2)), "#3a332c", texture(2, 12, 12))
    # голова
    f.part(m(head_path(cx, 245, 440, 92)), "#1d1916")
    # борода
    beard = path((cx - 86, 360), ((cx - 96, 420), (cx - 70, 500), (cx, 520)),
                 ((cx + 70, 500), (cx + 96, 420), (cx + 86, 360)),
                 ((cx + 50, 400), (cx - 50, 400), (cx - 86, 360)))
    f.part(m(fuzzy(beard, 5, 2.3, 3)), "#2b2723", texture(3, 8, 20))
    # ушанка с опущенными «ушами»
    hat = path((cx - 120, 300), ((cx - 140, 200), (cx - 90, 150), (cx, 145)),
               ((cx + 90, 150), (cx + 140, 200), (cx + 120, 300)),
               ((cx + 128, 330), (cx + 122, 372), (cx + 108, 392)),
               ((cx + 92, 330),), ((cx + 70, 290),), ((cx - 70, 290),), ((cx - 92, 330),),
               ((cx - 108, 392), (cx - 122, 372), (cx - 128, 330)), ((cx - 120, 300),))
    f.part(m(fuzzy(hat, 6, 2.1, 4)), "#2e2924", texture(4, 10, 10))
    # отворот ушанки (полоса меха надо лбом)
    band = path((cx - 112, 285), ((cx - 60, 255), (cx + 60, 255), (cx + 112, 285)),
                ((cx + 112, 312),), ((cx + 60, 290), (cx - 60, 290), (cx - 112, 312)))
    f.part(m(fuzzy(band, 4, 2.7, 5)), "#3b342d", texture(5, 8, 8))
    # пуговицы-тени и запах тулупа
    f.part(mask_lines(CW, CH, [[(cx + 10, 640), (cx + 30, CH)]], width=3), "#16130f")
    f.light(left="#63cbe0", right="#ffb35c", lk=0.75, rk=1.15, width=8)
    return f.finish("#ffb35c", 0.18)


# ====================================================================== Ника

def nika():
    f = Figure()
    cx = 450
    # парка
    f.part(m(body_path(cx, 440, 575, 225, 270, slope=55, neck_half=40)), "#1c2733", texture(11, 70, 70))
    # шея
    f.part(m([(cx - 34, 400), (cx + 34, 400), (cx + 40, 480), (cx - 40, 480)]), "#16141a")
    # голова
    f.part(m(head_path(cx, 250, 432, 78, jaw=0.7)), "#18151b")
    # волосы: каре с пучком
    hair = path((cx - 92, 380), ((cx - 104, 300), (cx - 96, 236), (cx - 40, 222)),
                ((cx + 10, 212), (cx + 80, 222), (cx + 96, 280)),
                ((cx + 104, 330), (cx + 98, 380), (cx + 88, 410)),
                ((cx + 70, 380),), ((cx + 78, 300), (cx + 40, 262), (cx - 10, 268)),
                ((cx - 60, 274), (cx - 76, 320), (cx - 72, 410)), ((cx - 92, 380),))
    f.part(m(fuzzy(hair, 3, 2.9, 12)), "#1b1620", texture(12, 6, 30))
    bun = ell(cx + 22, 206, 40, 34)
    f.part(m(fuzzy(bun, 4, 3.1, 13)), "#1b1620")
    # красный шарф — намотан и свисает
    scarf = path((cx - 92, 470), ((cx - 100, 420), (cx + 100, 420), (cx + 92, 470)),
                 ((cx + 104, 512), (cx + 70, 548), (cx, 552)),
                 ((cx - 70, 548), (cx - 104, 512), (cx - 92, 470)))
    f.part(m(scarf), "#6e1424", texture(14, 14, 6))
    tail = path((cx + 20, 530), ((cx + 70, 540),), ((cx + 82, 700),), ((cx + 86, 760),),
                ((cx + 30, 764),), ((cx + 30, 700),), ((cx + 20, 530),))
    f.part(m(tail), "#5f1120", texture(15, 10, 6))
    # складки шарфа
    f.part(mask_lines(CW, CH, [[(cx - 80, 470), (cx + 80, 470)], [(cx - 70, 500), (cx + 70, 505)],
                                [(cx + 40, 600), (cx + 76, 598)], [(cx + 38, 680), (cx + 82, 676)]], width=3), "#3d0a14")
    f.light(left="#59e6cf", right="#ff8f8f", lk=1.15, rk=0.45, width=7)
    # шарф получает собственный тёплый блик
    sc = m(scarf) + m(tail)
    sc = np.clip(sc, 0, 1)
    rimR = blur(np.clip(sc - shift(sc, -6, 3), 0, 1), 1.2) * sc
    f.col += rgb("#ff4f6a")[None, None, :] * (rimR * 0.7)[:, :, None]
    return f.finish("#59e6cf", 0.16)


# ====================================================================== Тимур

def timur():
    f = Figure()
    cx = 450
    # свитер
    f.part(m(body_path(cx, 455, 590, 300, 350, slope=70, neck_half=62)), "#252019", texture(21, 20, 20))
    # горло свитера
    neck = path((cx - 78, 440), ((cx - 80, 470), (cx - 70, 510), (cx, 515)),
                ((cx + 70, 510), (cx + 80, 470), (cx + 78, 440)), ((cx - 78, 440),))
    f.part(m(neck), "#2c261e", texture(22, 6, 18))
    # голова — круглая
    f.part(m(head_path(cx, 262, 452, 98, jaw=0.86)), "#1c1814")
    # шапка
    hat = path((cx - 104, 330), ((cx - 112, 250), (cx - 70, 196), (cx, 192)),
               ((cx + 70, 196), (cx + 112, 250), (cx + 104, 330)), ((cx - 104, 330),))
    f.part(m(hat), "#1e3324", texture(23, 4, 24))
    cuff = path((cx - 108, 300), ((cx - 50, 286), (cx + 50, 286), (cx + 108, 300)),
                ((cx + 108, 338),), ((cx + 50, 324), (cx - 50, 324), (cx - 108, 338)))
    f.part(m(cuff), "#24402c", texture(24, 3, 12))
    pom = ell(cx, 178, 36, 32)
    f.part(m(fuzzy(pom, 6, 2.6, 25)), "#2a4a33", texture(25, 6, 6))
    # полотенце через плечо
    towel = path((cx + 150, 520), ((cx + 230, 530),), ((cx + 250, 600),), ((cx + 240, 820),),
                 ((cx + 180, 830),), ((cx + 178, 610),), ((cx + 150, 520),))
    f.part(m(towel), "#4b4234", texture(26, 30, 8))
    f.part(mask_lines(CW, CH, [[(cx + 180, 700), (cx + 244, 698)], [(cx + 180, 716), (cx + 244, 714)]], width=4), "#7a2f28")
    f.light(left="#7bd389", right="#ffb35c", lk=0.95, rk=0.8, width=8)
    return f.finish("#7bd389", 0.12)


# ====================================================================== Ася

def asya():
    f = Figure()
    cx = 450
    yy = np.mgrid[0:CH, 0:CW][0].astype(np.float32)
    # опущенный капюшон: меховое кольцо за шеей
    ring = fuzzy(path((cx - 170, 520), ((cx - 190, 470), (cx - 120, 430), (cx, 428)),
                      ((cx + 120, 430), (cx + 190, 470), (cx + 170, 520)),
                      ((cx + 150, 560), (cx - 150, 560), (cx - 170, 520))), 8, 2.2, 33)
    f.part(m(ring), "#3a322a", texture(33, 6, 6))
    # оранжевая пуховка (стёганые сегменты)
    body = body_path(cx, 480, 600, 230, 280, slope=60, neck_half=60)
    quilt = 0.82 + 0.18 * np.abs(np.sin((yy - 600) / 70 * np.pi))
    f.part(m(body), "#7a3510", texture(31, 40, 40) * quilt)
    f.part(mask_lines(CW, CH, [[(cx - 225, y), (cx + 225, y + 6)] for y in range(680, 1080, 70)], width=2), "#3e1a08")
    f.part(mask_lines(CW, CH, [[(cx - 4, 540), (cx + 8, CH)]], width=4), "#2e1406")
    # воротник-стойка
    collar = path((cx - 70, 470), ((cx - 72, 500), (cx - 60, 540), (cx, 546)),
                  ((cx + 60, 540), (cx + 72, 500), (cx + 70, 470)), ((cx - 70, 470),))
    f.part(m(collar), "#6a2e0d", texture(35, 10, 10))
    # лямка рюкзака
    f.part(m([(cx - 196, 580), (cx - 158, 576), (cx - 118, CH), (cx - 168, CH)]), "#1d1a16")
    # волосы сзади (до плеч)
    back_hair = path((cx - 96, 330), ((cx - 110, 260), (cx - 70, 214), (cx, 210)),
                     ((cx + 70, 214), (cx + 110, 260), (cx + 96, 330)),
                     ((cx + 104, 420), (cx + 118, 480), (cx + 96, 520)),
                     ((cx + 70, 500),), ((cx + 40, 460),), ((cx - 40, 460),), ((cx - 70, 500),),
                     ((cx - 96, 520), (cx - 118, 480), (cx - 104, 420)), ((cx - 96, 330),))
    f.part(m(fuzzy(back_hair, 3, 3.1, 36)), "#20170f", texture(36, 6, 40))
    # голова
    f.part(m(head_path(cx, 232, 420, 76, jaw=0.72)), "#17120f")
    # чёлка
    bangs = path((cx - 80, 300), ((cx - 74, 250), (cx - 30, 232), (cx + 10, 234)),
                 ((cx + 60, 236), (cx + 84, 270), (cx + 80, 318)),
                 ((cx + 50, 286), (cx + 10, 276), (cx - 20, 290)),
                 ((cx - 44, 300), (cx - 64, 300), (cx - 80, 300)))
    f.part(m(fuzzy(bangs, 2.5, 3.7, 37)), "#20170f")
    # вязаная повязка
    band = path((cx - 82, 268), ((cx - 50, 238), (cx + 50, 238), (cx + 82, 268)),
                ((cx + 80, 296),), ((cx + 50, 268), (cx - 50, 268), (cx - 80, 296)))
    f.part(m(band), "#2c3a4a", texture(38, 3, 10))
    f.light(left="#6fd6ff", right="#ffa04a", lk=0.75, rk=1.15, width=8)
    jacket = np.clip(m(body) + m(collar), 0, 1)
    rimR = blur(np.clip(jacket - shift(jacket, -10, 4), 0, 1), 2.0) * jacket
    f.col += rgb("#ff8a2a")[None, None, :] * (rimR * 0.6)[:, :, None]
    return f.finish("#ffa04a", 0.16)


# ====================================================================== фото Веры (сепия)

def vera_photo():
    PW, PH = 820, 620
    img = np.zeros((PH, PW, 3), np.float32)
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
    # фон: окно с ярким светом
    img[:] = rgb("#3b2f24")
    win = ((xx > 420) & (xx < 760) & (yy > 70) & (yy < 420)).astype(np.float32)
    img += rgb("#d9c39b")[None, None, :] * blur(win, 6)[:, :, None] * 0.9
    img += rgb("#e8d6b0")[None, None, :] * radial(PW, PH, 590, 240, 420, 320, 2.0)[:, :, None] * 0.35
    for x in (588,):
        img[70:420, x - 5:x + 5] *= 0.3
    img[240:250, 420:760] *= 0.3

    def pm(poly):
        return mask_poly(PW, PH, [poly], ss=3)

    def put(mask, col):
        nonlocal img
        img = img * (1 - mask[:, :, None]) + rgb(col)[None, None, :] * mask[:, :, None]

    # стол и аппаратура
    put(pm([(0, 470), (PW, 450), (PW, PH), (0, PH)]), "#2a2018")
    put(pm([(80, 300), (330, 300), (330, 460), (80, 470)]), "#3a3026")
    put(pm([(150, 330), (220, 330), (220, 400), (150, 400)]), "#5a4a38")
    # профиль девушки (смотрит влево, на аппаратуру)
    prof = path((565, 158),
                ((540, 158), (512, 176), (500, 205)),        # лоб
                ((492, 225), (486, 238), (480, 250)),        # надбровье
                ((476, 262), (466, 274), (462, 284)),        # спинка носа
                ((462, 290), (470, 292), (476, 294)),        # кончик носа
                ((472, 300), (468, 304), (471, 309)),        # верхняя губа
                ((468, 314), (470, 320), (476, 322)),        # нижняя губа
                ((474, 332), (476, 340), (486, 344)),        # подбородок
                ((506, 352), (530, 352), (542, 366)),        # под челюстью
                ((548, 392), (548, 420), (540, 438)),        # шея спереди
                ((480, 470), (420, 510), (380, 560)),        # плечо
                ((360, PH + 20),), ((790, PH + 20),),
                ((770, 520), (700, 470), (626, 440)),        # спина
                ((612, 410), (608, 380), (614, 352)),        # шея сзади
                ((640, 326), (656, 280), (650, 236)),        # затылок
                ((640, 186), (606, 158), (565, 158)))
    put(pm(prof), "#1e1712")
    # хвост волос
    put(pm(path((640, 220), ((690, 214), (712, 270), (700, 330)),
                ((690, 380), (676, 420), (664, 440)),
                ((662, 380), (660, 300), (632, 250)))), "#1e1712")
    # наушники: оголовье по макушке и чашка на ухе
    band = mask_lines(PW, PH, [bezier((588, 262), (584, 200), (580, 160), (590, 148), 30)], width=11)
    put(band, "#120d0a")
    put(pm(ell_pts(590, 270, 30, 38)), "#120d0a")
    cord = mask_lines(PW, PH, [bezier((586, 306), (560, 380), (470, 420), (330, 460), 40)], width=3)
    put(cord, "#120d0a")
    # контровой свет от окна
    M = np.clip(pm(prof), 0, 1)
    rim = blur(np.clip(M - shift(M, -5, 0), 0, 1), 1.2) * M
    img += rgb("#e9d7b2")[None, None, :] * (rim * 0.7)[:, :, None]
    # сепия, зерно, виньетка, царапины
    lum = img.mean(axis=2, keepdims=True)
    sep = lum * rgb("#ffe2b0")[None, None, :] * 1.05 + rgb("#2a1a0c")[None, None, :] * 0.25
    rng = np.random.default_rng(7)
    sep *= (0.92 + 0.12 * rng.random((PH, PW, 1)))
    vig = vignette(PW, PH, 0.7, 2.0)
    sep *= vig[:, :, None]
    for _ in range(14):
        x = rng.integers(0, PW)
        sep[:, max(0, x):x + 1] *= rng.uniform(1.05, 1.25)
    # белая рамка с потёртостями
    out = np.zeros((PH + 60, PW + 60, 3), np.float32)
    out[:] = rgb("#e8e1cf")
    out *= (0.9 + 0.1 * fbm(PW + 60, PH + 60, 30, 30, octaves=3, seed=9))[:, :, None]
    out[30:30 + PH, 30:30 + PW] = np.clip(sep, 0, 1)
    return out


def ell_pts(cx, cy, rx, ry, n=48):
    return [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
