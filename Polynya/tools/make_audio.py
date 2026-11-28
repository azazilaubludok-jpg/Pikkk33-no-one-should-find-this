# -*- coding: utf-8 -*-
"""
Синтез всех звуков и музыки «Полыньи» (numpy + scipy), кодирование в OGG через ffmpeg.
Запуск: python3 make_audio.py [имя ...]
"""
import os
import sys
import subprocess
import tempfile
import numpy as np
from scipy.signal import butter, sosfilt, lfilter
from scipy.io import wavfile

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.normpath(os.path.join(HERE, "..", "game", "audio"))
os.makedirs(AUD, exist_ok=True)

MORSE = {
    "А": ".-", "Б": "-...", "В": ".--", "Г": "--.", "Д": "-..", "Е": ".", "Ё": ".", "Ж": "...-",
    "З": "--..", "И": "..", "Й": ".---", "К": "-.-", "Л": ".-..", "М": "--", "Н": "-.", "О": "---",
    "П": ".--.", "Р": ".-.", "С": "...", "Т": "-", "У": "..-", "Ф": "..-.", "Х": "....", "Ц": "-.-.",
    "Ч": "---.", "Ш": "----", "Щ": "--.-", "Ъ": "--.--", "Ы": "-.--", "Ь": "-..-", "Э": "..-..",
    "Ю": "..--", "Я": ".-.-",
}


# ------------------------------------------------------------------ утилиты

def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def white(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc, SR / 2 - 100) / (SR / 2), "low", output="sos"), x)


def hp(x, fc, order=2):
    return sosfilt(butter(order, fc / (SR / 2), "high", output="sos"), x)


def bp(x, f1, f2, order=2):
    return sosfilt(butter(order, [f1 / (SR / 2), min(f2, SR / 2 - 100) / (SR / 2)], "band", output="sos"), x)


def smooth_rand(n, rate_hz, seed, lo=0.0, hi=1.0):
    """Плавная случайная огибающая (интерполяция случайных точек)."""
    rng = np.random.default_rng(seed)
    k = max(4, int(n / SR * rate_hz) + 3)
    pts = rng.uniform(lo, hi, k)
    xs = np.linspace(0, n, k)
    env = np.interp(np.arange(n), xs, pts)
    # сгладим ещё
    return lp(env, max(0.5, rate_hz * 0.8), 1) if n > SR else env


def pink(n, seed):
    rng = np.random.default_rng(seed)
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = 1
    X /= np.sqrt(f)
    y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9)


def loopify(x, xfade_sec=3.0):
    """Делает буфер бесшовным: хвост плавно перетекает в начало."""
    n = int(xfade_sec * SR)
    if x.ndim == 1:
        x = x[:, None]
    body = x[:-n].copy()
    tail = x[-n:]
    w = np.linspace(0, 1, n)[:, None]
    body[:n] = body[:n] * np.sqrt(w) + tail * np.sqrt(1 - w)
    return body


def wrap_tail(x, length):
    """Рендерили length+хвост: хвост реверберации добавляем в начало (для музыкальных петель)."""
    L = int(length * SR)
    out = x[:L].copy()
    tail = x[L:]
    out[:len(tail)] += tail
    return out


def comb(x, d, g):
    a = np.zeros(d + 1)
    a[0] = 1
    a[d] = -g
    return lfilter([1.0], a, x)


def allpass(x, d, g):
    b = np.zeros(d + 1)
    b[0] = -g
    b[d] = 1
    a = np.zeros(d + 1)
    a[0] = 1
    a[d] = -g
    return lfilter(b, a, x)


def reverb(x, size=1.0, wet=0.35, damp=5000, seed=0):
    """Простая стерео-реверберация Шрёдера. x — моно; возвращает (n,2)."""
    combs = [1557, 1617, 1491, 1422, 1277, 1356, 1188, 1116]
    out = []
    for ch, spread in ((0, 0), (1, 23)):
        acc = np.zeros_like(x)
        for d in combs:
            acc += comb(x, int((d + spread) * size), 0.86)
        acc /= len(combs)
        for d in (556, 441, 341, 225):
            acc = allpass(acc, d + spread, 0.5)
        out.append(lp(acc, damp))
    wetsig = np.stack(out, axis=1)
    dry = np.stack([x, x], axis=1)
    return dry * (1 - wet) + wetsig * wet * 2.2


def norm(x, peak=0.8):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x


def save(name, x, q=4):
    if x.ndim == 1:
        x = x[:, None]
    x = np.clip(x, -1, 1)
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "a.wav")
        wavfile.write(wav, SR, (x * 32767).astype(np.int16))
        dst = os.path.join(AUD, name + ".ogg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", str(q), dst],
                       check=True)
    print("  ->", name, "%.1fs" % (len(x) / SR), "%d KB" % (os.path.getsize(dst) // 1024))


# ------------------------------------------------------------------ окружение

def wind(sec=64, strength=1.0, seed=1, howl=1.0):
    n = int((sec + 3) * SR)
    base = pink(n, seed)
    out = np.zeros(n)
    bands = [(90, 260), (200, 480), (380, 800), (650, 1300), (1100, 2400), (2000, 5000)]
    for i, (f1, f2) in enumerate(bands):
        env = smooth_rand(n, 0.25 + 0.1 * i, seed + i, 0.0, 1.0) ** 2.2
        gain = [1.2, 1.0, 0.8, 0.5, 0.3, 0.12][i] * strength
        out += bp(base, f1, f2) * env * gain
    # завывание: резонанс с плавающей частотой
    if howl > 0:
        t = np.arange(n) / SR
        f = 420 + 160 * smooth_rand(n, 0.15, seed + 50, -1, 1)
        ph = 2 * np.pi * np.cumsum(f) / SR
        hw = np.sin(ph) * smooth_rand(n, 0.12, seed + 51, 0, 1) ** 4 * 0.12 * howl
        out += bp(white(n, seed + 52), 300, 900) * 0.05 + hw * (0.6 + 0.4 * np.sin(t * 0.3))
    l = out
    r = np.roll(out, 1200) * 0.9 + lp(white(n, seed + 9), 300) * 0.0
    st = np.stack([l, r], axis=1)
    return norm(loopify(st, 3.0), 0.55)


def job_amb_wind():
    save("amb_wind", wind(64, 0.8, 1, howl=0.6))


def job_amb_storm():
    x = wind(64, 1.6, 7, howl=1.6)
    n = len(x)
    gust = smooth_rand(n, 0.4, 77, 0.6, 1.4)[:, None]
    save("amb_storm", norm(x * gust, 0.8))


def job_amb_room():
    sec = 60
    n = int((sec + 3) * SR)
    t = np.arange(n) / SR
    hum = (np.sin(2 * np.pi * 50 * t) * 0.5 + np.sin(2 * np.pi * 100 * t) * 0.25 + np.sin(2 * np.pi * 150 * t) * 0.1) * 0.05
    muff = lp(pink(n, 3), 220) * smooth_rand(n, 0.2, 4, 0.2, 1.0) * 0.5
    # тиканье часов
    tick = np.zeros(n)
    for k in range(int(sec + 3)):
        i = int(k * SR)
        L = 400
        if i + L < n:
            tick[i:i + L] += hp(white(L, k), 2500)[:L] * np.exp(-np.arange(L) / 60) * (0.18 if k % 2 else 0.13)
    x = hum + muff + tick
    st = np.stack([x, np.roll(x, 300)], axis=1)
    save("amb_room", norm(loopify(st, 3.0), 0.35))


# ------------------------------------------------------------------ радио

def static(sec, seed=5, level=1.0, crackle=1.0):
    n = int(sec * SR)
    base = bp(white(n, seed), 300, 3200) * 0.35
    fade = smooth_rand(n, 0.6, seed + 1, 0.4, 1.0)
    x = base * fade
    rng = np.random.default_rng(seed + 2)
    for _ in range(int(sec * 18 * crackle)):
        i = rng.integers(0, n - 800)
        L = rng.integers(40, 600)
        x[i:i + L] += hp(white(L, int(rng.integers(1e6))), 1500) * np.exp(-np.arange(L) / (L / 4)) * rng.uniform(0.3, 1.2)
    # редкие свисты гетеродина
    t = np.arange(n) / SR
    for k in range(int(sec / 9)):
        c = rng.uniform(0, sec - 3)
        f0 = rng.uniform(900, 2200)
        env = np.exp(-((t - c) / 0.9) ** 2)
        f = f0 + 300 * (t - c)
        x += np.sin(2 * np.pi * np.cumsum(f) / SR) * env * 0.05
    return x * level


def job_radio_static():
    x = static(33, 5)
    save("radio_static", norm(loopify(np.stack([x, x], 1), 3.0), 0.45))


def morse_signal(text, wpm=16, f=700, seed=0, jitter=0.0, ghost=False):
    dot = 1.2 / wpm
    rng = np.random.default_rng(seed)
    events = []  # (start, dur)
    tpos = 0.4
    for ch in text:
        if ch == " ":
            tpos += dot * 4
            continue
        code = MORSE.get(ch.upper(), "")
        for sym in code:
            d = dot * (3 if sym == "-" else 1) * (1 + rng.uniform(-jitter, jitter))
            events.append((tpos, d))
            tpos += d + dot * (1 + rng.uniform(-jitter, jitter))
        tpos += dot * 2
    total = tpos + 0.6
    n = int(total * SR)
    t = np.arange(n) / SR
    env = np.zeros(n)
    for (s, d) in events:
        i0, i1 = int(s * SR), int((s + d) * SR)
        env[i0:i1] = 1
    env = lp(env, 120, 2)  # мягкие фронты без щелчков
    drift = 1 + 0.004 * np.sin(t * 1.3) if ghost else 1
    tone = np.sin(2 * np.pi * f * np.cumsum(np.ones(n) * drift) / SR) * env
    return tone, total


def job_morse():
    # ночной «призрачный» сигнал
    tone, dur = morse_signal("ПОЛЫНЬЯ ПОЛЫНЬЯ ЖИВЫ", wpm=14, f=640, seed=1, jitter=0.12, ghost=True)
    n = len(tone)
    fade = smooth_rand(n, 0.5, 3, 0.25, 1.0)
    x = tone * fade * 0.55 + static(dur, 11, 0.9)[:n]
    # «эхо»: задержка
    d = int(0.21 * SR)
    x[d:] += x[:-d] * 0.35
    save("morse_zhivy", norm(reverb(x, 1.2, 0.3), 0.6))
    # ответ на вызов (тоже призрачный)
    tone, dur = morse_signal("ИДЕМ К ВАМ ПО ЛЬДУ", wpm=13, f=630, seed=2, jitter=0.14, ghost=True)
    n = len(tone)
    fade = np.linspace(1.0, 0.25, n) * smooth_rand(n, 0.5, 4, 0.5, 1.0)
    x = tone * fade * 0.5 + static(dur, 12, 1.0)[:n]
    x[d:] += x[:-d] * 0.35
    save("morse_reply", norm(reverb(x, 1.2, 0.3), 0.6))
    # утренний SOS — чёткий, современный
    tone, dur = morse_signal("СОС СОС ПОЛЫНЬЯ ДВОЕ ОДИН РАНЕН", wpm=20, f=720, seed=3, jitter=0.03)
    x = tone * 0.6 + static(dur, 13, 0.55, 0.5)[:len(tone)]
    save("morse_sos", norm(np.stack([x, x], 1), 0.6))
    # переговоры (фон)
    tone, dur = morse_signal("ПРИНЯЛ ЖДЕМ ДИЗЕЛЬ НА СУТКИ ФЕДОР ПЛОХ НОГА ПРИЕЗЖАЙТЕ", wpm=20, f=720, seed=4, jitter=0.04)
    x = tone * 0.5 + static(dur, 14, 0.5, 0.5)[:len(tone)]
    save("morse_chat", norm(np.stack([x, x], 1), 0.55))
    # наша передача (чистый самоконтроль)
    tone, dur = morse_signal("КТО ВЫ", wpm=15, f=760, seed=5)
    save("morse_send", norm(np.stack([tone, tone], 1), 0.5))
    tone, dur = morse_signal("ЖДИТЕ ИДЕМ", wpm=16, f=760, seed=6)
    save("morse_send2", norm(np.stack([tone, tone], 1), 0.5))
    # одиночный писк для кнопок
    L = int(0.09 * SR)
    t = np.arange(L) / SR
    env = np.minimum(1, t / 0.004) * np.minimum(1, (0.09 - t) / 0.01)
    beep = np.sin(2 * np.pi * 760 * t) * env * 0.5
    save("beep", np.stack([beep, beep], 1))


# ------------------------------------------------------------------ техника и эффекты

def job_engine():
    sec = 20
    n = int((sec + 2) * SR)
    t = np.arange(n) / SR
    f0 = 38 + 2.5 * smooth_rand(n, 0.3, 1, -1, 1)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    tone = sum(np.sin(ph * k) / k ** 0.9 for k in range(1, 14))
    fire = 0.6 + 0.4 * np.sin(ph * 0.5) ** 2
    rumble = lp(tone * fire, 500) * 0.5
    clank = np.zeros(n)
    period = 0.115
    rng = np.random.default_rng(3)
    for k in range(int((sec + 2) / period)):
        i = int(k * period * SR + rng.uniform(-200, 200))
        L = 900
        if 0 <= i < n - L:
            clank[i:i + L] += bp(white(L, k), 600, 2600)[:L] * np.exp(-np.arange(L) / 160) * rng.uniform(0.2, 0.5)
    x = rumble + clank * 0.35 + lp(pink(n, 9), 400) * 0.15
    st = np.stack([x, np.roll(x, 200)], 1)
    save("engine", norm(loopify(st, 2.0), 0.55))


def job_ice_crack():
    sec = 4.0
    n = int(sec * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    rng = np.random.default_rng(5)
    for (c, g) in ((0.05, 1.0), (0.4, 0.5), (0.62, 0.7), (1.1, 0.4)):
        i = int(c * SR)
        L = int(0.25 * SR)
        x[i:i + L] += hp(white(L, int(c * 1000)), 800) * np.exp(-np.arange(L) / (0.02 * SR)) * g
    # низкий удар
    boom = np.sin(2 * np.pi * 48 * t) * np.exp(-t / 0.5) * 0.9 * (t > 0.05)
    # «поющий лёд» — дисперсионный свист сверху вниз
    for (c, g) in ((0.08, 0.35), (0.66, 0.25)):
        tt = np.clip(t - c, 0, None)
        f = 300 + 3200 * np.exp(-tt / 0.08)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x += np.sin(ph) * np.exp(-tt / 0.35) * g * (t > c)
    x = x + lp(boom, 200)
    save("ice_crack", norm(reverb(x, 1.5, 0.35), 0.9))


def job_splash():
    sec = 3.0
    n = int(sec * SR)
    t = np.arange(n) / SR
    burst = lp(white(n, 8), 2500) * np.exp(-t / 0.35)
    bubbles = np.zeros(n)
    rng = np.random.default_rng(9)
    for _ in range(60):
        c = rng.uniform(0.1, 2.2)
        f0 = rng.uniform(300, 900)
        tt = np.clip(t - c, 0, None)
        f = f0 * (1 + 2.5 * tt)
        bubbles += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.04) * (t > c) * rng.uniform(0.1, 0.3)
    x = burst + bubbles * 0.5 + np.sin(2 * np.pi * 60 * t) * np.exp(-t / 0.4) * 0.6
    save("splash", norm(reverb(lp(x, 3000), 1.3, 0.3), 0.85))


def job_ui():
    L = int(0.05 * SR)
    t = np.arange(L) / SR
    click = hp(white(L, 1), 2000) * np.exp(-t / 0.004) * 0.6 + np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.01) * 0.2
    save("click", norm(np.stack([click, click], 1), 0.5))
    # щелчок диска замка
    L = int(0.12 * SR)
    t = np.arange(L) / SR
    c = hp(white(L, 2), 3000) * np.exp(-t / 0.003)
    c += np.sin(2 * np.pi * 3100 * t) * np.exp(-t / 0.02) * 0.4
    c[int(0.04 * SR):] += (hp(white(L, 3), 3000) * np.exp(-t / 0.002))[:L - int(0.04 * SR)] * 0.5
    save("lock_turn", norm(np.stack([c, c], 1), 0.6))
    # замок открылся
    L = int(0.8 * SR)
    t = np.arange(L) / SR
    clunk = lp(white(L, 4), 900) * np.exp(-t / 0.05) + np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.12) * 0.7
    spring = np.sin(2 * np.pi * (1400 - 600 * t) * t) * np.exp(-t / 0.25) * 0.15
    x = clunk + spring
    save("lock_open", norm(reverb(x, 0.6, 0.2), 0.8))
    # ошибка
    L = int(0.25 * SR)
    t = np.arange(L) / SR
    buzz = np.sign(np.sin(2 * np.pi * 110 * t)) * np.exp(-t / 0.1) * 0.3
    save("lock_wrong", norm(np.stack([lp(buzz, 1200)] * 2, 1), 0.5))
    # страница
    L = int(0.6 * SR)
    t = np.arange(L) / SR
    env = np.exp(-((t - 0.22) / 0.12) ** 2)
    x = bp(white(L, 6), 1500, 7000) * env * (0.6 + 0.4 * np.sin(t * 90))
    save("page", norm(np.stack([x, np.roll(x, 120)], 1), 0.5))
    # порыв ветра (дверь)
    x = wind(5, 1.8, 21, howl=0.8)
    n = len(x)
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    save("gust", norm(x * e[:, None], 0.8))
    # сердцебиение
    sec = 6.0
    n = int(sec * SR)
    t = np.arange(n) / SR
    hb = np.zeros(n)
    for k in range(int(sec / 0.86)):
        for (off, g) in ((0.0, 1.0), (0.18, 0.6)):
            c = k * 0.86 + off
            tt = np.clip(t - c, 0, None)
            hb += np.sin(2 * np.pi * 52 * tt) * np.exp(-tt / 0.07) * (t > c) * g
    save("heartbeat", norm(np.stack([lp(hb, 150)] * 2, 1), 0.8))


# ------------------------------------------------------------------ музыка

NOTE = {"C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5, "F": -4, "F#": -3, "Gb": -3,
        "G": -2, "G#": -1, "Ab": -1, "A": 0, "A#": 1, "Bb": 1, "B": 2}


def hz(name):
    """'A4' -> 440"""
    if name[1] in "#b":
        n, o = name[:2], int(name[2:])
    else:
        n, o = name[0], int(name[1:])
    return 440.0 * 2 ** ((NOTE[n] + (o - 4) * 12) / 12)


def pad_note(f, dur, n_total, start, out, amp=0.12, att=2.0, rel=2.5, bright=1600, detune=0.004, seed=0):
    i0 = int(start * SR)
    L = int((dur + rel) * SR)
    L = min(L, n_total - i0)
    if L <= 0:
        return
    t = np.arange(L) / SR
    v = np.zeros(L)
    for dt in (-detune, 0, detune):
        for k in range(1, 9):
            fk = f * k * (1 + dt)
            if fk > bright * 2.5:
                break
            v += np.sin(2 * np.pi * fk * t + k * 0.7 + dt * 900) / k * (1.0 if k == 1 else 0.6)
    env = np.minimum(1, t / att) * np.where(t < dur, 1.0, np.exp(-(t - dur) / (rel / 3)))
    v = lp(v, bright) * env * amp
    out[i0:i0 + L] += v


def bell(f, start, out, amp=0.18, decay=3.5, ratio=3.5, index=2.2):
    i0 = int(start * SR)
    L = min(int((decay * 1.6) * SR), len(out) - i0)
    if L <= 0:
        return
    t = np.arange(L) / SR
    mod = np.sin(2 * np.pi * f * ratio * t) * index * np.exp(-t / (decay * 0.25))
    v = np.sin(2 * np.pi * f * t + mod) * np.exp(-t / decay) * np.minimum(1, t / 0.003)
    out[i0:i0 + L] += v * amp


def piano(f, start, out, amp=0.2, decay=2.8):
    i0 = int(start * SR)
    L = min(int(decay * 2.2 * SR), len(out) - i0)
    if L <= 0:
        return
    t = np.arange(L) / SR
    v = np.zeros(L)
    B = 0.0003
    for k in range(1, 10):
        fk = f * k * np.sqrt(1 + B * k * k)
        if fk > 9000:
            break
        v += np.sin(2 * np.pi * fk * t) * (1 / k ** 1.4) * np.exp(-t * (1.0 / decay + 0.6 * k))
    v *= np.minimum(1, t / 0.004)
    hammer = hp(white(L, int(f)), 1500) * np.exp(-t / 0.006) * 0.05
    out[i0:i0 + L] += (v + hammer) * amp


def master(mono_mix, length, size=1.3, wet=0.4, peak=0.55):
    st = reverb(mono_mix, size, wet)
    st = wrap_tail(st, length)
    return norm(st, peak)


def job_music_theme():
    # ре минор, медленно: Dm(add9) – Bbmaj7 – Gm9 – Asus4/A
    length = 64.0
    n = int((length + 8) * SR)
    pad = np.zeros(n)
    bells = np.zeros(n)
    bass = np.zeros(n)
    chords = [["D3", "A3", "E4", "F4"], ["Bb2", "F3", "A3", "D4"], ["G2", "D3", "F3", "A3", "Bb3"], ["A2", "E3", "A3", "D4"]]
    roots = ["D2", "Bb1", "G1", "A1"]
    for rep in range(2):
        for i, ch in enumerate(chords):
            st = (rep * 4 + i) * 8.0
            for j, nm in enumerate(ch):
                pad_note(hz(nm), 8.0, n, st, pad, amp=0.07, att=2.5, rel=3.0, bright=1300, seed=j)
            pad_note(hz(roots[i]), 8.0, n, st, bass, amp=0.12, att=1.5, rel=2.5, bright=300)
    rng = np.random.default_rng(11)
    scale = ["D5", "F5", "G5", "A5", "C6", "D6", "A4", "E5"]
    motif = [(0.0, "A5"), (1.5, "F5"), (3.0, "G5"), (6.0, "D5"), (16.0, "A5"), (17.5, "C6"), (19.0, "A5"),
             (22.0, "E5"), (32.0, "D6"), (33.5, "A5"), (35.0, "F5"), (38.0, "G5"), (48.0, "A5"), (49.5, "F5"),
             (51.0, "E5"), (54.0, "D5")]
    for (st, nm) in motif:
        bell(hz(nm), st + 0.5, bells, amp=0.11, decay=4.0)
    for k in range(18):
        bell(hz(rng.choice(scale)), rng.uniform(4, length - 4), bells, amp=0.035, decay=3.0)
    mix = pad + bells + bass
    save("music_theme", master(mix, length, 1.4, 0.45))


def job_music_tension():
    length = 48.0
    n = int((length + 8) * SR)
    t = np.arange(n) / SR
    drone = np.zeros(n)
    pad_note(hz("D2"), length, n, 0, drone, amp=0.12, att=4, rel=4, bright=400, detune=0.006)
    pad_note(hz("A2"), length, n, 0, drone, amp=0.08, att=6, rel=4, bright=500, detune=0.007)
    pad_note(hz("Eb3"), 20, n, 14, drone, amp=0.04, att=6, rel=6, bright=700)
    pad_note(hz("Eb3"), 14, n, 34, drone, amp=0.04, att=5, rel=5, bright=700)
    pulse = np.sin(2 * np.pi * 1.1 * t) ** 8
    ping = np.zeros(n)
    for k in range(int(length / 2.0)):
        bell(hz("A5") if k % 4 else hz("Bb5"), k * 2.0 + 0.3, ping, amp=0.03, decay=1.2, ratio=2.0, index=1.0)
    noise_sw = bp(white(n, 4), 400, 2500) * smooth_rand(n, 0.12, 5, 0, 1) ** 3 * 0.05
    sub = np.sin(2 * np.pi * 36.7 * t) * 0.08 * (0.7 + 0.3 * pulse)
    mix = drone * (0.8 + 0.2 * pulse) + ping + noise_sw + sub
    save("music_tension", master(mix, length, 1.6, 0.4, 0.5))


def job_music_warm():
    # ре мажор: D – A/C# – Bm – G, мягкие арпеджио
    length = 64.0
    n = int((length + 8) * SR)
    pad = np.zeros(n)
    keys = np.zeros(n)
    chords = [["D3", "A3", "F#4"], ["C#3", "A3", "E4"], ["B2", "F#3", "D4"], ["G2", "D3", "B3"]]
    arps = [["D4", "F#4", "A4", "D5"], ["C#4", "E4", "A4", "E5"], ["B3", "D4", "F#4", "B4"], ["G3", "B3", "D4", "G4"]]
    melody = [(0, "F#5"), (2, "E5"), (4, "D5"), (6, "A4"), (8, "E5"), (10, "C#5"), (12, "A4"),
              (16, "D5"), (18, "F#5"), (20, "B4"), (24, "D5"), (26, "B4"), (28, "G4")]
    for rep in range(2):
        for i, ch in enumerate(chords):
            st = (rep * 4 + i) * 8.0
            for nm in ch:
                pad_note(hz(nm), 8.0, n, st, pad, amp=0.06, att=2.0, rel=2.5, bright=1400)
            for b in range(8):
                piano(hz(arps[i][b % 4]), st + b * 1.0, keys, amp=0.09, decay=2.2)
        for (st, nm) in melody:
            piano(hz(nm), rep * 32 + st + 0.02, keys, amp=0.13, decay=3.2)
    mix = pad + keys
    save("music_warm", master(mix, length, 1.2, 0.35))


def job_music_sorrow():
    # ля минор, одинокое пианино
    length = 56.0
    n = int((length + 8) * SR)
    pad = np.zeros(n)
    keys = np.zeros(n)
    chords = [["A2", "E3", "C4"], ["F2", "C3", "A3"], ["C3", "G3", "E4"], ["E2", "B2", "G#3"]]
    for rep in range(2):
        for i, ch in enumerate(chords):
            st = (rep * 4 + i) * 7.0
            for nm in ch:
                pad_note(hz(nm), 7.0, n, st, pad, amp=0.05, att=2.5, rel=3.0, bright=900)
    mel = [(0, "E5"), (1.5, "C5"), (3, "B4"), (4.5, "A4"), (7, "C5"), (8.5, "A4"), (10, "F4"),
           (14, "G4"), (15.5, "E5"), (17, "D5"), (21, "B4"), (22.5, "G#4"), (24, "E4"),
           (28, "E5"), (29.5, "D5"), (31, "C5"), (35, "A4"), (36.5, "C5"), (38, "F5"),
           (42, "E5"), (43.5, "G5"), (45, "E5"), (49, "B4"), (50.5, "D5"), (52, "E5")]
    for (st, nm) in mel:
        piano(hz(nm), st + 0.3, keys, amp=0.15, decay=3.4)
    mix = pad + keys
    save("music_sorrow", master(mix, length, 1.5, 0.45))



def job_morse_extra():
    tone, dur = morse_signal("ДОШЛИ", wpm=12, f=640, seed=7, jitter=0.12, ghost=True)
    n = len(tone)
    fade = smooth_rand(n, 0.5, 8, 0.6, 1.0)
    x = tone * fade * 0.55 + static(dur, 15, 0.6)[:n]
    d = int(0.21 * SR)
    x[d:] += x[:-d] * 0.35
    save("morse_doshli", norm(reverb(x, 1.3, 0.35), 0.6))


JOBS = {k[4:]: v for k, v in globals().items() if k.startswith("job_")}

if __name__ == "__main__":
    for name in (sys.argv[1:] or list(JOBS)):
        print(name)
        JOBS[name]()
