## ui_screens.rpy — карточки глав, бумажные записки, журнал, концовки.

################################################################################
## Стили
################################################################################

style chap_num is default:
    font FONT_SANS_B
    size 30
    color "#4fd8c4"
    kerning 6
    xalign 0.5

style chap_title is default:
    font FONT_TITLE
    size 104
    color "#eef6ff"
    kerning 12
    xalign 0.5
    text_align 0.5

style chap_date is default:
    font FONT_MONO
    size 30
    color "#8fa6c2"
    xalign 0.5

style title_big is default:
    font FONT_TITLE
    size 160
    color "#f2fbff"
    kerning 34
    outlines [(0, "#00000000", 0, 0)]
    xalign 0.5

style title_sub is default:
    font FONT_MONO
    size 30
    color "#9fd8ff"
    kerning 8
    xalign 0.5

style hint_text is default:
    font FONT_SANS
    size 24
    color "#9fb2c8"

style paper_frame is default:
    background Frame("images/ui/paper.png", 60, 60)
    xysize (1440, 960)
    align (0.5, 0.45)
    padding (150, 56, 80, 50)

style paper_title is default:
    font FONT_SANS_B
    size 34
    color "#3a2a1a"

style paper_text is default:
    font FONT_SERIF
    size 30
    color "#2b2218"
    line_spacing 8

style paper_mono is default:
    font FONT_MONO
    size 24
    color "#2a2c40"
    line_spacing 4

style paper_diary is default:
    font FONT_SERIF_I
    size 28
    color "#1f2a52"
    line_spacing 6

style close_button is default
style close_button_text is default:
    font FONT_SANS_B
    size 30
    color "#9fd8ff"
    hover_color "#ffffff"

style journal_head is default:
    font FONT_TITLE
    size 64
    color "#eef6ff"
    kerning 6

style journal_title is default:
    font FONT_SANS_B
    size 30
    color "#3a2a1a"

style journal_text is default:
    font FONT_SERIF
    size 26
    color "#2b2218"
    line_spacing 4

style journal_vscrollbar is vscrollbar:
    unscrollable "hide"
    xsize 10
    base_bar Solid("#00000018")
    thumb Solid("#8a6a4a80")

style journal_side is side:
    spacing 16

style morse_frame is default:
    background Frame("images/ui/panel.png", 24, 24)
    padding (40, 34, 40, 34)

style morse_title is default:
    font FONT_SANS_B
    size 30
    color "#4fd8c4"

style morse_row is default:
    font FONT_MONO
    size 26
    color "#cfe6ff"

style ending_frame is default:
    background Frame("images/ui/panel.png", 24, 24)
    padding (32, 14, 32, 14)
    xfill True

style ending_title is default:
    font FONT_SANS_B
    size 30
    color "#4fd8c4"

style ending_title_locked is ending_title:
    color "#5a6a7e"

style ending_desc is default:
    font FONT_SERIF
    size 24
    color "#d3dceb"

style ending_desc_locked is ending_desc:
    font FONT_SERIF_I
    color "#7d8ea4"

style ending_big_desc is default:
    font FONT_SERIF_I
    size 34
    color "#d3dceb"
    xalign 0.5
    text_align 0.5
    xmaximum 1300

style big_button is default:
    background Frame("gui/button/choice_idle_background.png", 40, 20)
    hover_background Frame("gui/button/choice_hover_background.png", 40, 20)
    padding (60, 20, 60, 20)

style big_button_text is default:
    font FONT_SANS_B
    size 32
    color "#c9d6e6"
    hover_color "#ffffff"
    xalign 0.5

################################################################################
## Карточка главы и заставка
################################################################################

screen chapter_card(num, title, date):
    modal True
    zorder 200
    add Solid("#03060d")
    add "snow_calm"
    vbox:
        align (0.5, 0.47)
        spacing 26
        text num style "chap_num" at fade_in(0.2)
        text title style "chap_title" at fade_in(0.7)
        text date style "chap_date" at fade_in(1.4)
    timer 4.2 action Return()
    key "dismiss" action Return()

label chapter(num, title, date):
    window hide
    scene black with fade
    call screen chapter_card(num, title, date) with Dissolve(1.0)
    return

screen title_card():
    modal True
    zorder 190
    add Solid("#00000060")
    text "ПОЛЫНЬЯ" style "title_big" at fade_in(0.6) yalign 0.4
    text "визуальная новелла" style "title_sub" at fade_in(1.8) yalign 0.56
    timer 6.0 action Return()
    key "dismiss" action Return()

################################################################################
## Бумажная записка (журнал 1991 года, дневник Веры)
################################################################################

screen paper(title, body, mono=False, diary=False):
    modal True
    zorder 150
    add Solid("#000000c0")
    frame:
        style "paper_frame"
        at fade_in(0.0)
        vbox:
            spacing 24
            text title style "paper_title"
            viewport:
                mousewheel True
                draggable True
                ysize 780
                if diary:
                    text body style "paper_diary"
                elif mono:
                    text body style "paper_mono"
                else:
                    text body style "paper_text"
    textbutton "Закрыть" style "close_button" action Return() xalign 0.5 yalign 0.99
    key "K_RETURN" action Return()
    key "K_SPACE" action Return()
    key "K_KP_ENTER" action Return()
    key "game_menu" action Return()

################################################################################
## Журнал Лёвы: улики + азбука Морзе
################################################################################

screen journal():
    tag menu
    modal True
    add "gui/game_menu.jpg"
    add Solid("#02060dcc")

    text "Журнал Лёвы" style "journal_head" xpos 110 ypos 40

    frame:
        style "paper_frame"
        xanchor 0.0
        yanchor 0.0
        xpos 90
        ypos 140
        xysize (1080, 880)
        padding (140, 56, 70, 50)
        viewport:
            style_prefix "journal"
            scrollbars "vertical"
            mousewheel True
            draggable True
            vbox:
                spacing 28
                if not clues:
                    text "Пока пусто. Смотри по сторонам, слушай эфир, разговаривай с людьми." style "journal_text"
                for cid in clues:
                    vbox:
                        spacing 6
                        text CLUES[cid][0] style "journal_title"
                        text CLUES[cid][1] style "journal_text"

    frame:
        style "morse_frame"
        xpos 1220
        ypos 140
        xysize (620, 880)
        vbox:
            spacing 18
            text "Азбука Морзе" style "morse_title"
            hbox:
                spacing 46
                for col in (MORSE_ORDER[:16], MORSE_ORDER[16:]):
                    vbox:
                        spacing 6
                        for ch in col:
                            $ code = pretty(MORSE[ch])
                            text "[ch]  [code]" style "morse_row"

    textbutton "Закрыть" style "close_button" action Return() xpos 1840 ypos 60 xanchor 1.0
    key "game_menu" action Return()

################################################################################
## Галерея концовок (из главного меню)
################################################################################

screen endings_gallery():
    tag menu
    use game_menu(_("Концовки"), scroll="viewport"):
        vbox:
            spacing 12
            xsize 1300
            $ n_open = len([e for e in ENDINGS if e[0] in persistent.endings])
            text "Открыто: [n_open] из 6" style "ending_desc"
            null height 6
            for e in ENDINGS:
                frame:
                    style "ending_frame"
                    if e[0] in persistent.endings:
                        vbox:
                            spacing 4
                            text e[1] style "ending_title"
                            text e[2] style "ending_desc"
                    else:
                        vbox:
                            spacing 4
                            text "???" style "ending_title_locked"
                            text ("Подсказка: " + e[3]) style "ending_desc_locked"

################################################################################
## Финальная карточка
################################################################################

screen ending_card(eid):
    modal True
    zorder 200
    add Solid("#000000d8")
    $ info = ending_info(eid)
    $ n_open = len([e for e in ENDINGS if e[0] in persistent.endings])
    vbox:
        align (0.5, 0.42)
        spacing 26
        text "КОНЦОВКА" style "chap_num" at fade_in(0.3)
        text info[1] style "chap_title" at fade_in(0.8)
        text info[2] style "ending_big_desc" at fade_in(1.5)
        null height 10
        text "Открыто концовок: [n_open] из 6" style "chap_date" at fade_in(2.2)
    textbutton "В главное меню" style "big_button" action Return() xalign 0.5 yalign 0.84 at fade_in(2.8)

label finish(eid):
    $ persistent.endings.add(eid)
    $ renpy.save_persistent()
    window hide
    stop ambient fadeout 3.0
    stop radio fadeout 2.0
    stop engine fadeout 2.0
    pause 1.0
    call screen ending_card(eid) with Dissolve(1.5)
    stop music fadeout 2.0
    return
