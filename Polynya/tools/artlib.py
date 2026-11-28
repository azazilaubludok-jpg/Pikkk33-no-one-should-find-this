# -*- coding: utf-8 -*-
"""
Мини-библиотека процедурной графики для «Полыньи».

Всё рисуется в numpy-массивах float (0..1), формы растеризуются через PIL
с суперсэмплингом (сглаживание), размытие — scipy.ndimage.
"""

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

W, H = 1920, 1080


# ---------------------------------------------------------------- цвета

def rgb(c):
    """'#rrggbb' -> np.array([r, g, b]) в диапазоне 0..1."""
    if isinstance(c, (tuple, list, np.ndarray)):
        return np.array(c, dtype=np.float32)
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def mix(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- холсты

def canvas(w=W, h=H, color="#000000"):
    img = np.zeros((h, w, 3), dtype=np.float32)
    img[:] = rgb(color)
    return img


def vgrad(w, h, stops):
    """Вертикальный градиент. stops: [(позиция 0..1, '#цвет'), ...]."""
    ys = np.linspace(0.0, 1.0, h)
    pos = [s[0] for s in stops]
    cols = [rgb(s[1]) for s in stops]
    out = np.zeros((h, w, 3), dtype=np.float32)
    for ch in range(3):
        col = np.interp(ys, pos, [c[ch] for c in cols]).astype(np.float32)
        out[:, :, ch] = col[:, None]
    return out


def hgrad(w, h, stops):
    ys = np.linspace(0.0, 1.0, w)
    pos = [s[0] for s in stops]
    cols = [rgb(s[1]) for s in stops]
    out = np.zeros((h, w, 3), dtype=np.float32)
    for ch in range(3):
        col = np.interp(ys, pos, [c[ch] for c in cols]).astype(np.float32)
        out[:, :, ch] = col[None, :]
    return out


def radial(w, h, cx, cy, rx, ry=None, power=2.0):
    """Радиальное затухание 1 в центре -> 0 на радиусе."""
    ry = ry or rx
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    return np.clip(1.0 - d, 0.0, 1.0) ** power


# ---------------------------------------------------------------- шум

def noise(w, h, cx, cy=None, seed=0):
    """Value noise со сглаженной интерполяцией. cx, cy — размер ячейки."""
    cy = cy or cx
    rng = np.random.default_rng(seed)
    gw, gh = int(w / cx) + 3, int(h / cy) + 3
    grid = rng.random((gh, gw)).astype(np.float32)
    xs = np.arange(w, dtype=np.float32) / cx
    ys = np.arange(h, dtype=np.float32) / cy
    x0 = xs.astype(np.int32)
    y0 = ys.astype(np.int32)
    fx = xs - x0
    fy = ys - y0
    sx = fx * fx * (3 - 2 * fx)
    sy = fy * fy * (3 - 2 * fy)
    g00 = grid[y0][:, x0]
    g01 = grid[y0][:, x0 + 1]
    g10 = grid[y0 + 1][:, x0]
    g11 = grid[y0 + 1][:, x0 + 1]
    top = g00 + (g01 - g00) * sx[None, :]
    bot = g10 + (g11 - g10) * sx[None, :]
    return top + (bot - top) * sy[:, None]


def fbm(w, h, cx, cy=None, octaves=5, seed=0, gain=0.5):
    cy = cy or cx
    total = np.zeros((h, w), dtype=np.float32)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        f = 2 ** o
        total += amp * noise(w, h, max(1.0, cx / f), max(1.0, cy / f), seed + 101 * o)
        norm += amp
        amp *= gain
    return total / norm


def noise1d(n, cell, seed=0, octaves=4):
    return fbm(n, 1, cell, 1, octaves=octaves, seed=seed)[0]


# ---------------------------------------------------------------- фильтры

def blur(a, sigma):
    if sigma <= 0:
        return a
    if a.ndim == 3:
        return np.stack([gaussian_filter(a[:, :, i], sigma) for i in range(a.shape[2])], axis=2)
    return gaussian_filter(a, sigma)


def shift(a, dx, dy):
    """Сдвиг массива без заворачивания (пустое — нули)."""
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    xs0, xs1 = max(0, dx), min(w, w + dx)
    ys0, ys1 = max(0, dy), min(h, h + dy)
    out[ys0:ys1, xs0:xs1] = a[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


# ---------------------------------------------------------------- маски

def mask_draw(w, h, fn, ss=3):
    """fn(draw, s) рисует фигуры белым на холсте, увеличенном в s раз."""
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    fn(d, ss)
    im = im.resize((w, h), Image.BOX)
    return np.asarray(im, dtype=np.float32) / 255.0


def mask_poly(w, h, polys, ss=3):
    def fn(d, s):
        for p in polys:
            d.polygon([(x * s, y * s) for x, y in p], fill=255)
    return mask_draw(w, h, fn, ss)


def mask_ellipses(w, h, boxes, ss=3):
    def fn(d, s):
        for (x0, y0, x1, y1) in boxes:
            d.ellipse([x0 * s, y0 * s, x1 * s, y1 * s], fill=255)
    return mask_draw(w, h, fn, ss)


def mask_rects(w, h, boxes, ss=3):
    def fn(d, s):
        for (x0, y0, x1, y1) in boxes:
            d.rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], fill=255)
    return mask_draw(w, h, fn, ss)


def mask_lines(w, h, lines, width=2, ss=3):
    """lines: [[(x,y),(x,y),...], ...] — ломаные."""
    def fn(d, s):
        for ln in lines:
            d.line([(x * s, y * s) for x, y in ln], fill=255, width=max(1, int(width * s)), joint="curve")
    return mask_draw(w, h, fn, ss)


# ---------------------------------------------------------------- кривые

def bezier(p0, p1, p2, p3, n=32):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = (np.array(p, dtype=np.float32) for p in (p0, p1, p2, p3))
    pts = ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * (t ** 2) * p2 + (t ** 3) * p3
    return [tuple(p) for p in pts]


def path(start, *segs, n=28):
    """
    Замкнутый контур из кубических кривых.
    start=(x,y); каждый seg — либо (c1, c2, end) для кривой, либо (end,) для отрезка.
    """
    pts = [tuple(start)]
    cur = start
    for seg in segs:
        if len(seg) == 1:
            pts.append(tuple(seg[0]))
            cur = seg[0]
        else:
            c1, c2, end = seg
            pts.extend(bezier(cur, c1, c2, end, n)[1:])
            cur = end
    return pts


def catenary(x0, y0, x1, y1, sag, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
        pts.append((x, y))
    return pts


# ---------------------------------------------------------------- композиция

def over(img, color, alpha):
    """Наложение цвета/картинки с альфой (alpha — 2D)."""
    a = alpha[:, :, None] if alpha.ndim == 2 else alpha
    c = rgb(color) if isinstance(color, str) else color
    img[:] = img * (1 - a) + c * a
    return img


def add_light(img, color, amount):
    """Аддитивный свет."""
    a = amount[:, :, None] if amount.ndim == 2 else amount
    c = rgb(color) if isinstance(color, str) else color
    img[:] = img + c * a
    return img


def screen_light(img, color, amount):
    a = amount[:, :, None] if amount.ndim == 2 else amount
    c = rgb(color) if isinstance(color, str) else color
    img[:] = 1 - (1 - img) * (1 - c * a)
    return img


def multiply(img, factor):
    f = factor[:, :, None] if getattr(factor, "ndim", 0) == 2 else factor
    img[:] = img * f
    return img


def vignette(w, h, strength=0.5, power=2.2, cx=0.5, cy=0.5):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx / w - cx) * 1.0
    dy = (yy / h - cy) * (h / w) * 1.6
    d = np.sqrt(dx * dx + dy * dy) / 0.62
    return 1.0 - strength * np.clip(d, 0, 1) ** power


# ---------------------------------------------------------------- звёзды

def stars(img, n, seed, ymax, ymin=0, fade=220, big=40, tint=True):
    h, w = img.shape[:2]
    rng = np.random.default_rng(seed)
    field = np.zeros((h, w), dtype=np.float32)
    colfield = np.zeros((h, w, 3), dtype=np.float32)
    xs = rng.integers(0, w, n)
    ys = rng.integers(ymin, ymax, n)
    br = rng.random(n) ** 5.0 * 0.9 + 0.05
    for x, y, b in zip(xs, ys, br):
        f = smoothstep(ymax, ymax - fade, y)
        field[y, x] += b * f
        if tint:
            t = rng.random()
            c = mix("#b9cfff", "#fff1d6", t)
        else:
            c = rgb("#ffffff")
        colfield[y, x] = c
    # мягкий ореол у ярких
    glow = np.zeros((h, w), dtype=np.float32)
    idx = np.argsort(-br)[:big]
    for i in idx:
        glow[ys[i], xs[i]] += br[i] * 6.0 * smoothstep(ymax, ymax - fade, ys[i])
    glow = blur(glow, 2.2)
    core = blur(field, 0.6) * 2.2 + field * 0.6
    col = np.where(colfield.sum(axis=2, keepdims=True) > 0, colfield, rgb("#dfe8ff"))
    col = blur(col, 0.6)
    col = col / np.maximum(col.max(axis=2, keepdims=True), 1e-4)
    img += (core[:, :, None] * col) + glow[:, :, None] * rgb("#cfe0ff")
    return img


# ---------------------------------------------------------------- сохранение

def _to8(img, dither=True, seed=7):
    a = np.clip(img, 0, 1) * 255.0
    if dither:
        rng = np.random.default_rng(seed)
        a = a + (rng.random(a.shape, dtype=np.float32) - rng.random(a.shape, dtype=np.float32)) * 0.9
    return np.clip(np.round(a), 0, 255).astype(np.uint8)


def save_jpg(img, path, q=92):
    Image.fromarray(_to8(img)).save(path, quality=q, subsampling=0, optimize=True)


def save_png(img, path, alpha=None, dither=True):
    rgb8 = _to8(img, dither=dither)
    if alpha is None:
        Image.fromarray(rgb8).save(path, optimize=True)
    else:
        a8 = _to8(np.repeat(alpha[:, :, None], 1, axis=2), dither=False)[:, :, 0]
        # цвет полностью прозрачных пикселей не важен — обнуляем, чтобы PNG хорошо сжимался
        rgb8[a8 == 0] = 0
        im = Image.fromarray(np.dstack([rgb8, a8]), "RGBA")
        im.save(path, optimize=True)


def load_font(name, size):
    return ImageFont.truetype(name, size)


def text_mask(w, h, text, font_path, size, xy, anchor="la", ss=2, spacing=0, rotate=0):
    """Маска текста (для надписей прямо в сцене)."""
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(font_path, size * ss)
    if spacing:
        x, y = xy[0] * ss, xy[1] * ss
        for ch in text:
            d.text((x, y), ch, font=f, fill=255, anchor=anchor)
            x += d.textlength(ch, font=f) + spacing * ss
    else:
        d.text((xy[0] * ss, xy[1] * ss), text, font=f, fill=255, anchor=anchor)
    if rotate:
        im = im.rotate(rotate, resample=Image.BICUBIC, center=(xy[0] * ss, xy[1] * ss))
    im = im.resize((w, h), Image.BOX)
    return np.asarray(im, dtype=np.float32) / 255.0


# ---------------------------------------------------------------- локальная растеризация (быстро)

def poly_local(poly, ss=3, w=W, h=H):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x0 = int(max(0, math.floor(min(xs)) - 2))
    x1 = int(min(w, math.ceil(max(xs)) + 2))
    y0 = int(max(0, math.floor(min(ys)) - 2))
    y1 = int(min(h, math.ceil(max(ys)) + 2))
    if x1 <= x0 or y1 <= y0:
        return None
    bw, bh = x1 - x0, y1 - y0
    im = Image.new("L", (bw * ss, bh * ss), 0)
    d = ImageDraw.Draw(im)
    d.polygon([((x - x0) * ss, (y - y0) * ss) for x, y in poly], fill=255)
    m = np.asarray(im.resize((bw, bh), Image.BOX), np.float32) / 255.0
    return (y0, y1, x0, x1, m)


def over_local(img, color, loc, mul=1.0):
    if loc is None:
        return
    y0, y1, x0, x1, m = loc
    a = (m * mul)[:, :, None]
    if isinstance(color, np.ndarray) and color.ndim == 3:
        c = color[y0:y1, x0:x1]
    else:
        c = rgb(color) if isinstance(color, str) else color
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + c * a
