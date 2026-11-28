# -*- coding: utf-8 -*-
"""Генерация всей графики игры. Запуск: python3 make_art.py [имя ...]"""
import os, sys, time
import numpy as np
from artlib import *
import art_outdoor as od

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.normpath(os.path.join(HERE, "..", "game"))
BG = os.path.join(GAME, "images", "bg")
FX = os.path.join(GAME, "images", "fx")
PREV = os.environ.get("ART_PREVIEW", os.path.join(HERE, "_preview"))
for d in (BG, FX, PREV):
    os.makedirs(d, exist_ok=True)


def job_station():
    sky, fg, alpha, em_a, em_b = od.station_scene()
    save_jpg(sky, os.path.join(BG, "station_sky.jpg"))
    save_png(fg, os.path.join(BG, "station_fg.png"), alpha)
    for name, em in (("aurora_a", em_a), ("aurora_b", em_b)):
        c, a = od.aurora_rgba(em)
        save_png(c, os.path.join(FX, name + ".png"), a, dither=False)
    save_jpg(od.preview(sky, fg, alpha, em_a), os.path.join(PREV, "station.jpg"), q=88)


def job_ice():
    img = od.ice_scene()
    save_jpg(img, os.path.join(BG, "ice.jpg"))
    c, a = od.headlights()
    save_png(c, os.path.join(FX, "headlights.png"), a, dither=False)
    prev = img * (1 - a[:, :, None]) + c * a[:, :, None]
    save_jpg(prev, os.path.join(PREV, "ice.jpg"), q=88)


def job_storm():
    save_jpg(od.storm_scene(), os.path.join(BG, "storm.jpg"))
    img = od.storm_scene(beacon=True)
    save_jpg(img, os.path.join(BG, "storm_beacon.jpg"))
    save_jpg(img, os.path.join(PREV, "storm_beacon.jpg"), q=85)


def job_polynya_ext():
    img = od.polynya_ext()
    save_jpg(img, os.path.join(BG, "polynya_ext.jpg"))
    save_jpg(img, os.path.join(PREV, "polynya_ext.jpg"), q=88)


def job_open_water():
    img = od.open_water()
    save_jpg(img, os.path.join(BG, "open_water.jpg"))
    save_jpg(img, os.path.join(PREV, "open_water.jpg"), q=88)


def job_sunrise():
    img = od.sunrise()
    save_jpg(img, os.path.join(BG, "sunrise.jpg"))
    save_jpg(img, os.path.join(PREV, "sunrise.jpg"), q=88)


def job_radio_room():
    import art_indoor as ind
    img, dial = ind.radio_room()
    save_jpg(img, os.path.join(BG, "radio_room.jpg"))
    c, a = ind.kedr_glow(dial)
    save_png(c, os.path.join(FX, "kedr_glow.png"), a, dither=False)
    save_jpg(img * (1 - a[:, :, None]) + c * a[:, :, None], os.path.join(PREV, "radio_room.jpg"), q=88)


def job_messroom():
    import art_indoor as ind
    img = ind.messroom()
    save_jpg(img, os.path.join(BG, "messroom.jpg"))
    save_jpg(img, os.path.join(PREV, "messroom.jpg"), q=88)


def job_polynya_int():
    import art_indoor as ind
    img, pos = ind.polynya_int()
    save_jpg(img, os.path.join(BG, "polynya_int.jpg"))
    c, a = ind.lamp_flicker(pos)
    save_png(c, os.path.join(FX, "lamp_flicker.png"), a, dither=False)
    save_jpg(img, os.path.join(PREV, "polynya_int.jpg"), q=88)



def job_chars():
    import art_chars as ch
    out = os.path.join(GAME, "images", "chars")
    os.makedirs(out, exist_ok=True)
    from PIL import Image as _I
    bg = np.asarray(_I.open(os.path.join(BG, "messroom.jpg")), np.float32) / 255.0
    sheet = bg.copy()
    for i, name in enumerate(("palych", "nika", "timur", "asya")):
        c, a = getattr(ch, name)()
        save_png(c, os.path.join(out, name + ".png"), a)
        x0 = 20 + i * 470
        reg = sheet[0:1080, x0:x0 + 900]
        w = min(900, 1920 - x0)
        reg[:, :w] = reg[:, :w] * (1 - a[:, :w, None]) + c[:, :w] * a[:, :w, None]
    save_jpg(sheet, os.path.join(PREV, "chars.jpg"), q=88)


def job_photo():
    import art_chars as ch
    out = os.path.join(GAME, "images", "cg")
    os.makedirs(out, exist_ok=True)
    img = ch.vera_photo()
    save_png(img, os.path.join(out, "vera_photo.png"))
    save_jpg(img, os.path.join(PREV, "vera_photo.jpg"), q=88)



def job_ui():
    import art_ui as ui
    gui = os.path.join(GAME, "gui")
    uid = os.path.join(GAME, "images", "ui")
    os.makedirs(uid, exist_ok=True)
    ui.textbox(os.path.join(gui, "textbox.png"))
    ui.namebox(os.path.join(gui, "namebox.png"))
    ui.choice_button(os.path.join(gui, "button", "choice_idle_background.png"), False)
    ui.choice_button(os.path.join(gui, "button", "choice_hover_background.png"), True)
    ui.quick_button(os.path.join(gui, "button", "quick_idle_background.png"), False)
    ui.quick_button(os.path.join(gui, "button", "quick_hover_background.png"), True)
    ui.frame(os.path.join(gui, "frame.png"))
    ui.frame(os.path.join(gui, "notify.png"), 420, 64)
    ui.frame(os.path.join(gui, "skip.png"), 420, 64)
    ui.frame(os.path.join(uid, "panel.png"), 600, 300, border="#2e6f74", fill="#061021", fa=0.92)
    ui.overlay_main(os.path.join(gui, "overlay", "main_menu.png"))
    ui.overlay_game(os.path.join(gui, "overlay", "game_menu.png"))
    ui.overlay_game(os.path.join(gui, "overlay", "confirm.png"))
    prev = os.path.join(PREV, "station.jpg")
    ui.game_menu_bg(prev, os.path.join(gui, "game_menu.jpg"))
    ui.window_icon(os.path.join(gui, "window_icon.png"))
    ui.flakes(FX)
    ui.paper(os.path.join(uid, "paper.png"))
    ui.chart(uid)
    ui.lockbox(os.path.join(uid, "lockbox.png"))
    ui.tuner(os.path.join(uid, "tuner.png"))


JOBS = {k[4:]: v for k, v in globals().items() if k.startswith("job_")}

if __name__ == "__main__":
    names = sys.argv[1:] or list(JOBS)
    for n in names:
        t = time.time()
        JOBS[n]()
        print("%-14s %.1fs" % (n, time.time() - t))
