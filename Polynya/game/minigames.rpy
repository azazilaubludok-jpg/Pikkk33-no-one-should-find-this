## minigames.rpy — настройка приёмника, расшифровка морзянки, карта маршрутов, кодовый замок.

################################################################################
## Стили мини-игр
################################################################################

style mg_frame is default:
    background Frame("images/ui/panel.png", 24, 24)
    padding (50, 40, 50, 40)

style mg_title is default:
    font FONT_TITLE
    size 60
    color "#eef6ff"
    kerning 4

style mg_hint is default:
    font FONT_SANS
    size 27
    color "#a9bbd0"
    text_align 0.5

style mg_msg is default:
    font FONT_SERIF_I
    size 28
    color "#ffb3a8"
    text_align 0.5

style mg_value is default:
    font FONT_MONO
    size 40
    color "#ffcf7a"

style mg_button is default:
    background Frame("gui/button/choice_idle_background.png", 30, 16)
    hover_background Frame("gui/button/choice_hover_background.png", 30, 16)
    insensitive_background Frame("gui/button/choice_idle_background.png", 30, 16)
    padding (34, 14, 34, 14)

style mg_button_text is default:
    font FONT_SANS_B
    size 28
    color "#c9d6e6"
    hover_color "#ffffff"
    insensitive_color "#56667a"

style mg_big_button is mg_button:
    padding (60, 20, 60, 20)

style mg_big_button_text is mg_button_text:
    size 32
    color "#e8fffa"

style morse_code is default:
    font FONT_MONO
    size 52
    color "#7dffc0"

style slot_btn is default:
    background Frame("images/ui/panel.png", 16, 16)
    selected_background Frame("gui/button/choice_hover_background.png", 20, 16)
    hover_background Frame("gui/button/choice_hover_background.png", 20, 16)
    xysize (150, 130)

style slot_text is default:
    font FONT_MONO
    size 70
    color "#ffffff"

style key_btn is default:
    background Frame("gui/button/choice_idle_background.png", 16, 12)
    hover_background Frame("gui/button/choice_hover_background.png", 16, 12)
    xysize (120, 96)

style key_letter is default:
    font FONT_SANS_B
    size 36
    color "#eef6ff"

style key_code is default:
    font FONT_MONO
    size 19
    color "#7dffc0"

style route_btn is default:
    background Frame("images/ui/panel.png", 20, 20)
    hover_background Frame("gui/button/choice_hover_background.png", 24, 16)
    selected_background Frame("gui/button/choice_hover_background.png", 24, 16)
    padding (30, 22, 30, 22)
    xfill True

style route_name is default:
    font FONT_SANS_B
    size 32
    color "#eef6ff"

style route_meta is default:
    font FONT_MONO
    size 24
    color "#ffcf7a"

style route_note is default:
    font FONT_SERIF
    size 24
    color "#b9c8da"

style map_label is default:
    font FONT_SANS_B
    size 26
    color "#4a2420"
    outlines [(3, "#e6eef5cc", 0, 0)]

style map_small is default:
    font FONT_SANS
    size 22
    color "#3a3a3a"
    outlines [(3, "#e6eef5cc", 0, 0)]

style map_warn is default:
    font FONT_SANS_B
    size 22
    color "#b02a20"
    outlines [(3, "#f3e6e0cc", 0, 0)]

style map_note is default:
    font FONT_SERIF_I
    size 22
    color "#23407a"
    outlines [(3, "#e6eef5cc", 0, 0)]

style lock_digit is default:
    font FONT_MONO
    size 104
    color "#ffcf7a"

style lock_arrow is default:
    background Frame("images/ui/panel.png", 12, 12)
    hover_background Frame("gui/button/choice_hover_background.png", 16, 12)
    xysize (96, 56)

style lock_arrow_text is default:
    font FONT_SANS_B
    size 40
    color "#eef6ff"
    xalign 0.5
    yalign 0.5

################################################################################
## 1. Настройка «Кедра»
################################################################################

screen tuner_game():
    modal True
    zorder 120
    default khz = 3350
    $ strength = tuner_strength(khz)
    $ needle_x = int(124 + 1152 * (khz - 3000) / 3000.0)

    timer 0.1 repeat True action Function(tuner_audio, khz)

    add Solid("#000000a8")

    vbox:
        xalign 0.5
        ypos 100
        spacing 12
        text "«Кедр-М»: поймай сигнал" style "mg_title" xalign 0.5
        text "Веди ползунок по шкале и слушай. Когда морзянка станет чистой — фиксируй частоту." style "mg_hint" xalign 0.5

    fixed:
        xysize (1400, 300)
        xalign 0.5
        ypos 260
        add "images/ui/tuner.png"
        add Solid("#ff4a3a40") xysize (18, 136) xpos needle_x ypos 62 xanchor 0.5
        add Solid("#e8302a") xysize (4, 136) xpos needle_x ypos 62 xanchor 0.5

    bar:
        value ScreenVariableValue("khz", 3000, offset=3000, step=5, style="slider")
        xpos 384
        ypos 600
        xsize 1152

    hbox:
        xalign 0.5
        ypos 670
        spacing 34
        textbutton "−5" style "mg_button" action SetScreenVariable("khz", max(3000, khz - 5))
        text "[khz] кГц" style "mg_value" yalign 0.5
        textbutton "+5" style "mg_button" action SetScreenVariable("khz", min(6000, khz + 5))

    hbox:
        xalign 0.5
        ypos 770
        spacing 24
        text "Сигнал" style "mg_hint" yalign 0.5
        bar value StaticValue(strength, 1.0) xsize 620 ysize 38

    if strength >= 0.92:
        textbutton "Зафиксировать частоту" style "mg_big_button" action Return(True) xalign 0.5 ypos 860
    else:
        text "…треск, свист, обрывки…" style "mg_msg" xalign 0.5 ypos 880

label tuner_minigame:
    $ renpy.music.set_volume(0.0, delay=0, channel="signal")
    play signal "audio/morse_zhivy.ogg"
    play radio "audio/radio_static.ogg"
    if not persistent.qa_tuner:
        call screen tuner_game
    stop signal fadeout 1.5
    $ renpy.music.set_volume(1.0, delay=1.0, channel="radio")
    pause 1.0
    $ renpy.music.set_volume(1.0, delay=0, channel="signal")
    return

################################################################################
## 2. Расшифровка морзянки
################################################################################

screen morse_game(target):
    modal True
    zorder 120
    default slots = "_" * len(target)
    default cur = 0
    default errors = 0
    default msg = ""
    $ last = len(target) - 1

    add Solid("#000000b8")

    frame:
        style "mg_frame"
        xalign 0.5
        ypos 50
        xsize 1600
        ysize 980

        vbox:
            xalign 0.5
            spacing 24

            text "Расшифровка" style "mg_title" xalign 0.5
            text "Последнее слово сигнала. Выбери ячейку и нажми букву с тем же кодом." style "mg_hint" xalign 0.5

            hbox:
                xalign 0.5
                spacing 46
                for i in range(len(target)):
                    vbox:
                        spacing 12
                        text pretty(MORSE[target[i]]) style "morse_code" xalign 0.5
                        button:
                            style "slot_btn"
                            xalign 0.5
                            selected (cur == i)
                            action SetScreenVariable("cur", i)
                            text slots[i] style "slot_text" xalign 0.5 yalign 0.5

            null height 4

            vbox:
                xalign 0.5
                spacing 10
                for row in KEY_ROWS:
                    hbox:
                        xalign 0.5
                        spacing 10
                        for ch in row:
                            button:
                                style "key_btn"
                                action [SetScreenVariable("slots", slots[:cur] + ch + slots[cur + 1:]),
                                        SetScreenVariable("cur", min(cur + 1, last)),
                                        SetScreenVariable("msg", ""),
                                        Play("sound", "audio/beep.ogg")]
                                vbox:
                                    xalign 0.5
                                    yalign 0.5
                                    text ch style "key_letter" xalign 0.5
                                    text pretty(MORSE[ch]) style "key_code" xalign 0.5

            hbox:
                xalign 0.5
                spacing 30
                textbutton "Стереть" style "mg_button" action SetScreenVariable("slots", slots[:cur] + "_" + slots[cur + 1:])
                textbutton "Проверить" style "mg_big_button":
                    action If(slots == target,
                        Return(True),
                        [SetScreenVariable("errors", errors + 1),
                         SetScreenVariable("msg", "Не сходится. Сравни точки и тире ещё раз."),
                         Play("sound", "audio/lock_wrong.ogg")])
                if errors >= 2:
                    textbutton "Подсказка" style "mg_button" action [SetScreenVariable("slots", hint_fill(slots, target)), SetScreenVariable("msg", "")]

            text msg style "mg_msg" xalign 0.5

label morse_minigame:
    if not persistent.qa_morse:
        call screen morse_game("ЖИВЫ")
    return

################################################################################
## 3. Карта маршрутов
################################################################################

screen route_map():
    modal True
    zorder 120
    default sel = None
    default hov = None
    $ shown = hov or sel

    add Solid("#03070f")
    add "snow_calm"

    text "Маршрут до «Полыньи»" style "mg_title" xpos 60 ypos 28

    fixed:
        xpos 40
        ypos 120
        xysize (1280, 720)
        add Transform("images/ui/map.png", zoom=0.8)
        if has_clue("brothers"):
            add Transform("images/ui/map_danger.png", zoom=0.8)
        for r in ("direct", "coast", "island"):
            if r == shown:
                add Transform("images/ui/route_%s_hover.png" % r, zoom=0.8)
            else:
                add Transform("images/ui/route_%s_idle.png" % r, zoom=0.8)

        text "Мыс Тихий" style "map_label" xpos 200 ypos 498 xanchor 0.5
        text "«Полынья»" style "map_label" xpos 1120 ypos 470 xanchor 0.5
        text "Три Брата" style "map_small" xpos 640 ypos 500 xanchor 0.5
        text "о. Кривой" style "map_small" xpos 610 ypos 225 xanchor 0.5
        if has_clue("strait"):
            text "молодой лёд" style "map_note" xpos 500 ypos 330 xanchor 0.5
        if has_clue("brothers"):
            text "ТЕЧЕНИЕ! НЕ ХОДИТЬ" style "map_warn" xpos 640 ypos 548 xanchor 0.5

    text "Распечатка Ники: последний снимок льда до того, как лёг спутник." style "mg_hint" xpos 40 ypos 860

    vbox:
        xpos 1350
        ypos 120
        xsize 530
        spacing 16
        for r in ("direct", "coast", "island"):
            button:
                style "route_btn"
                selected (sel == r)
                hovered SetScreenVariable("hov", r)
                unhovered SetScreenVariable("hov", None)
                action SetScreenVariable("sel", r)
                vbox:
                    spacing 6
                    text ROUTE_INFO[r][0] style "route_name"
                    text ROUTE_INFO[r][1] style "route_meta"
                    text ROUTE_INFO[r][2] style "route_note"
                    $ extra = route_note(r)
                    if extra:
                        text extra style "route_note" color "#ffd28a"
        null height 10
        if sel:
            textbutton "Ехать этим путём" style "mg_big_button" action Return(sel) xalign 0.5
        else:
            text "Выбери маршрут" style "mg_hint" xalign 0.5

label route_minigame:
    $ route = renpy.call_screen("route_map")
    return

################################################################################
## 4. Кодовый замок
################################################################################

screen code_lock(code, tries, note=""):
    modal True
    zorder 120
    default digits = code
    $ tt = time_text(tries)

    add Solid("#000000cc")

    vbox:
        xalign 0.5
        ypos 46
        spacing 10
        text "Коробка с кодовым замком" style "mg_title" xalign 0.5
        text "Четыре цифры. Под окошками кто-то нацарапал: «Г. П.»  ·  До бури: [tt]" style "mg_hint" xalign 0.5

    fixed:
        xysize (980, 560)
        xalign 0.5
        ypos 200
        add "images/ui/lockbox.png"
        for i in range(4):
            textbutton "+":
                style "lock_arrow"
                xpos 230 + i * 170
                ypos 160
                xanchor 0.5
                yanchor 0.5
                action [SetScreenVariable("digits", dial(digits, i, 1)), Play("sound", "audio/lock_turn.ogg")]
            text digits[i] style "lock_digit" xpos 230 + i * 170 ypos 270 xanchor 0.5 yanchor 0.5
            textbutton "−":
                style "lock_arrow"
                xpos 230 + i * 170
                ypos 380
                xanchor 0.5
                yanchor 0.5
                action [SetScreenVariable("digits", dial(digits, i, -1)), Play("sound", "audio/lock_turn.ogg")]

    if note:
        text note style "mg_msg" xalign 0.5 ypos 790

    hbox:
        xalign 0.5
        ypos 870
        spacing 40
        textbutton "Открыть" style "mg_big_button" action Return(digits)
        textbutton "Оставить замок" style "mg_button" action Return(None)
