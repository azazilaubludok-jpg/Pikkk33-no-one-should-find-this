## system.rpy — персонажи, изображения, звуковые каналы, журнал улик, концовки.
##
## Однобуквенные имена персонажей не используются специально: так их нельзя
## случайно затереть переменной цикла в python-блоке.

################################################################################
## Звук
################################################################################

init -5 python:
    renpy.music.register_channel("ambient", mixer="sfx", loop=True, tight=True)
    renpy.music.register_channel("radio", mixer="sfx", loop=True, tight=True)
    renpy.music.register_channel("signal", mixer="sfx", loop=True, tight=True)
    renpy.music.register_channel("engine", mixer="sfx", loop=True, tight=True)

define config.main_menu_music = "audio/music_theme.ogg"

################################################################################
## Шрифты
################################################################################

define FONT_MONO = "fonts/IBMPlexMono-Regular.ttf"
define FONT_SERIF = "fonts/IBMPlexSerif-Regular.ttf"
define FONT_SERIF_I = "fonts/IBMPlexSerif-Italic.ttf"
define FONT_SANS = "fonts/IBMPlexSans-Regular.ttf"
define FONT_SANS_B = "fonts/IBMPlexSans-SemiBold.ttf"
define FONT_TITLE = "fonts/IBMPlexSans-ExtraLight.ttf"

################################################################################
## Персонажи
################################################################################

define narrator = Character(None, what_color="#d3dceb")

define lv = Character("Лёва", color="#9fd8ff")
define pa = Character("Палыч", color="#f2c14e")
define ni = Character("Ника", color="#ff7b8f")
define ti = Character("Тимур", color="#7bd389")
define ay = Character("Ася", color="#ffa04a")
define ve = Character("Вера", color="#e9d7b2", what_font=FONT_SERIF_I, what_color="#f4e6c8")

## Голос Палыча из рации
define pr = Character("Палыч · рация", color="#f2c14e", what_font=FONT_SERIF_I, what_color="#f3e2c0")

## Морзянка в эфире
define ra = Character("Эфир", color="#7dffc0", what_font=FONT_MONO, what_color="#c8ffe6", what_size=30)

## Строки радиожурнала посреди чёрного экрана
define lg = Character(None, kind=centered, what_font=FONT_MONO, what_size=30, what_color="#bcd2e8",
    what_text_align=0.0, what_xmaximum=1400)

################################################################################
## Изображения
################################################################################

image aurora_live:
    contains:
        "images/fx/aurora_a.png"
        block:
            linear 8.0 alpha 0.35
            linear 8.0 alpha 1.0
            repeat
    contains:
        "images/fx/aurora_b.png"
        alpha 0.0
        block:
            linear 8.0 alpha 0.85
            linear 8.0 alpha 0.0
            repeat

image bg station = Fixed("images/bg/station_sky.jpg", "aurora_live", "images/bg/station_fg.png", fit_first=True)
image bg radio = "images/bg/radio_room.jpg"
image bg mess = "images/bg/messroom.jpg"
image bg ice = "images/bg/ice.jpg"
image bg storm = "images/bg/storm.jpg"
image bg storm_beacon = "images/bg/storm_beacon.jpg"
image bg polynya = "images/bg/polynya_ext.jpg"
image bg polynya_in = "images/bg/polynya_int.jpg"
image bg water = "images/bg/open_water.jpg"
image bg sunrise = "images/bg/sunrise.jpg"

image main_menu_bg = Fixed("bg station", "snow_calm", fit_first=True)

## Снег: спокойный и метель
image snow_calm = Fixed(
    SnowBlossom("images/fx/flake_s.png", count=70, xspeed=(-20, 30), yspeed=(30, 70), fast=True),
    SnowBlossom("images/fx/flake_m.png", count=24, xspeed=(-30, 40), yspeed=(60, 110), fast=True),
    )

image snow_storm = Fixed(
    SnowBlossom("images/fx/flake_s.png", count=200, xspeed=(-600, -380), yspeed=(140, 300), fast=True),
    SnowBlossom("images/fx/flake_m.png", count=120, xspeed=(-900, -600), yspeed=(220, 420), fast=True, horizontal=True),
    SnowBlossom("images/fx/flake_b.png", count=45, xspeed=(-1300, -900), yspeed=(260, 520), fast=True, horizontal=True),
    )

## «Кедр» оживает
image kedr_on:
    "images/fx/kedr_glow.png"
    alpha 0.0
    linear 1.5 alpha 1.0
    block:
        linear 1.3 alpha 0.6
        linear 1.3 alpha 1.0
        repeat

## Керосиновая лампа на «Полынье»
image lamp_flicker:
    "images/fx/lamp_flicker.png"
    block:
        choice:
            linear 0.25 alpha 0.75
        choice:
            linear 0.18 alpha 1.0
        choice:
            linear 0.4 alpha 0.85
        repeat

## Свет фар вездехода
image headlights:
    "images/fx/headlights.png"
    block:
        linear 0.12 alpha 0.9
        linear 0.12 alpha 1.0
        repeat

################################################################################
## Трансформации и переходы
################################################################################

transform breathe:
    block:
        ease 3.2 zoom 1.006
        ease 3.2 zoom 1.0
        repeat

transform pos_l:
    xcenter 0.24 yalign 1.0
    breathe

transform pos_c:
    xcenter 0.5 yalign 1.0
    breathe

transform pos_r:
    xcenter 0.76 yalign 1.0
    breathe

transform photo_pos:
    xalign 0.5 yalign 0.38 zoom 0.9

transform bump:
    block:
        ease 0.10 yoffset 3
        ease 0.14 yoffset -2
        ease 0.18 yoffset 0
        pause 0.35
        repeat

transform sepia_vision:
    matrixcolor SepiaMatrix("#ffe2b0") * BrightnessMatrix(0.05)
    blur 2

transform fade_in(d=0.0):
    alpha 0.0
    pause d
    linear 1.2 alpha 1.0

define flash = Fade(0.08, 0.0, 0.7, color="#ffffff")
define slow = Dissolve(1.5)

################################################################################
## Состояние игры
################################################################################

default clues = []

default trust_nika = 0
default trust_timur = 0
default trust_palych = 0

default morning_with = None
default asked_palych = False
default seen_look = set()

default night_actions = 0
default read_log = False
default heard_air = False
default wrote_letter = False
default met_timur_night = False
default answered_echo = False
default told_palych = False
default woke_nika = False

default decision = None
default palych_on_air = False
default went_secretly = False
default companion = None
default route = None
default island_ok = False
default time_left = 0

default searched = set()
default asked_palych_radio = False
default asked_bday = False
default diary_found = False
default diary_opened = False
default asked_time = False
default lock_code = "0000"
default lock_note = ""
default final_ending = "dawn"
default can_nika = False
default can_timur = False
default wait_caption = ""
default tt = ""
default lock_res = None

## Для автотестов (persistent.qa_tuner / qa_morse / qa_lock): пропуск мини-игр.

default persistent.endings = set()

################################################################################
## Журнал улик, азбука Морзе, концовки
################################################################################

init python:

    CLUES = {
        "magstorm": ("Магнитная буря",
            "Ника: Kp-индекс семь. Спутник лёг, интернета не будет дня три. Коротковолновый эфир «пьяный» — "
            "старые радисты говорили, что в такие ночи можно услышать голоса, которые давно замолчали."),
        "strait": ("Пролив у острова Кривого",
            "Ника: по последнему спутниковому снимку лёд в проливе молодой, ему два дня. "
            "Держит, если идти на скорости и не останавливаться."),
        "brothers": ("Три Брата",
            "Скалы посреди залива. Там течение: лёд тонкий даже в январе, часто открыта вода. "
            "На старой карте рукой Палыча: «НЕ ХОДИТЬ. ТЕЧЕНИЕ»."),
        "birthday": ("Седьмое марта",
            "На календаре в кают-компании, почерком Тимура: «7 марта — ПАЛЫЧУ 61!!! НЕ ЗАБЫТЬ ТОРТ!»"),
        "palych_past": ("Палыч и «Полынья»",
            "В 1991 году Палыч был радистом здесь, на «Мысе Тихом». Он последним слышал «Полынью»."),
        "log1991": ("Журнал 1991 года",
            "14.12.1991, 03:41: «Идём к вам по льду на тягаче. Трое. Все живы». 03:52 — связь прервана. "
            "Радистка «Полыньи» подписывалась «В. Лапина»."),
        "kedr": ("«Кедр» на сундуке",
            "Пометка на полях журнала 1991 года: «В. смеётся: у них „Кедр“ стоит на её секретах, как на сундуке»."),
        "photo": ("Фотография",
            "Девушка в наушниках у окна. На обороте: «Грише — чтобы не скучал на своём Тихом. В. 7.III.1991»."),
        "signal": ("Сигнал в 03:40",
            "Частота «Полыньи», 4680 кГц. Медленная, неровная морзянка: «ПОЛЫНЬЯ… ПОЛЫНЬЯ… ЖИВЫ»."),
        "echo": ("Ответ",
            "На мой вызов пришло: «ИДЁМ К ВАМ ПО ЛЬДУ». И лампа «Кедра» погасла."),
        "asya": ("Утренний SOS",
            "06:10. «Полынья»: двое, проводник Фёдор с переломом ноги. Дизеля на сутки. "
            "Радистку зовут Ася Лапина."),
        "asya_time": ("06:00",
            "Ася впервые вышла в эфир в шесть утра. В 03:40 она спала."),
    }

    def add_clue(cid):
        if cid not in store.clues:
            store.clues.append(cid)
            renpy.notify("В журнал: " + CLUES[cid][0])

    def has_clue(cid):
        return cid in store.clues

    MORSE = {
        "А": ".-", "Б": "-...", "В": ".--", "Г": "--.", "Д": "-..", "Е": ".", "Ж": "...-",
        "З": "--..", "И": "..", "Й": ".---", "К": "-.-", "Л": ".-..", "М": "--", "Н": "-.", "О": "---",
        "П": ".--.", "Р": ".-.", "С": "...", "Т": "-", "У": "..-", "Ф": "..-.", "Х": "....", "Ц": "-.-.",
        "Ч": "---.", "Ш": "----", "Щ": "--.-", "Ъ": "--.--", "Ы": "-.--", "Ь": "-..-", "Э": "..-..",
        "Ю": "..--", "Я": ".-.-",
    }
    MORSE_ORDER = "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    KEY_ROWS = ["АБВГДЕЖЗИЙК", "ЛМНОПРСТУФХ", "ЦЧШЩЪЫЬЭЮЯ"]

    def pretty(code):
        return code.replace(".", "·").replace("-", "−")

    def morse_word(word):
        return "   ".join(pretty(MORSE[c]) for c in word)

    ## (id, название, описание, подсказка)
    ENDINGS = [
        ("dawn", "Рассвет", "Дневник Веры нашёл адресата, а солнце вернулось над льдом.",
            "Доберись до «Полыньи» и открой то, что спрятано."),
        ("echo", "Эхо", "В 03:40 «Полынья» вышла в эфир в последний раз.",
            "Ответь на ночной вызов, прочти старый журнал и задай Асе правильный вопрос."),
        ("light", "Свет в окне", "Все живы. Но кое-что осталось подо льдом.",
            "Спаси всех — и не трать время зря."),
        ("rules", "По инструкции", "Ты ждал, как велит инструкция. Ждать пришлось долго.",
            "Послушайся приказа."),
        ("polynya", "Полынья", "Короткий путь оказался самым длинным.",
            "Срежь путь через залив — но не в одиночку."),
        ("ice", "Лёд", "Ты пошёл туда, куда нельзя, — один.",
            "Срежь путь через залив в одиночку."),
    ]

    def ending_info(eid):
        for e in ENDINGS:
            if e[0] == eid:
                return e
        return (eid, eid, "", "")

    def time_text(tl):
        return {3: "около часа", 2: "минут сорок", 1: "минут двадцать"}.get(tl, "ни минуты, последняя попытка")

    def dial(digits, i, delta):
        d = (int(digits[i]) + delta) % 10
        return digits[:i] + str(d) + digits[i + 1:]

    def hint_fill(slots, target):
        for i in range(len(target)):
            if slots[i] != target[i]:
                return slots[:i] + target[i] + slots[i + 1:]
        return slots

    ## Настройка «Кедра»
    TUNE_TARGET = 4680

    def tuner_strength(khz):
        return max(0.0, 1.0 - abs(khz - TUNE_TARGET) / 220.0)

    def tuner_audio(khz):
        s = tuner_strength(khz)
        renpy.music.set_volume(0.25 + 0.75 * (1.0 - s), delay=0.1, channel="radio")
        renpy.music.set_volume(s ** 1.5, delay=0.1, channel="signal")

    ROUTE_INFO = {
        "direct": ("Напрямик через залив", "~30 км · около 1,5 часа",
            "Самый короткий путь — мимо скал Трёх Братьев."),
        "coast": ("Вдоль берега", "~48 км · около 3 часов",
            "Старый толстый лёд у самого берега, но много торосов. Медленно."),
        "island": ("Через пролив у Кривого", "~36 км · около 2 часов",
            "Обход залива с севера. В проливе — свежий лёд."),
    }

    def route_note(r):
        if r == "direct" and has_clue("brothers"):
            return "Внимание: у Трёх Братьев течение. Лёд там не держит."
        if r == "island" and has_clue("strait"):
            return "Ника: молодой лёд держит, если не останавливаться."
        if r == "coast":
            return "Надёжно, но долго: до бури останется мало времени."
        return ""

    LOG_1991 = (
        "13.12.1991\n"
        "21:00 — «Полынья»: генератор неисправен, работают на аккумуляторах. В помещении +4.\n"
        "21:05 — Передал: экономьте топливо, утром — связь со штабом.\n"
        "23:30 — «Полынья»: без изменений. В. просит передать: «всё хорошо, не волнуйся».\n"
        "\n"
        "14.12.1991\n"
        "03:40 — «Полынья» вызывает «Тихий». Слышимость — три балла.\n"
        "03:41 — «Полынья»: генератор встал, на станции −20. Идём к вам по льду на тягаче. Трое. Все живы.\n"
        "03:43 — Передал: идти запрещаю. Ждите, вышлем вездеход. Обходите Трёх Бра…\n"
        "03:52 — Связь прервана.\n"
        "04:00 — Вызываю «Полынью». Ответа нет.\n"
        "04:30 — Вызываю «Полынью». Ответа нет.\n"
        "05:00 — Вызываю «Полынью». Ответа нет.\n"
        "\n"
        "Радист — Г. Ермаков"
    )

    _GAP = "\n{size=14} {/size}\n"
    VERA_LAST = _GAP.join([
        "Генератор совсем плох. Сомов говорит: если к утру не починим — пойдём к Тихому по льду, "
        "на тягаче. Коля кивает. Коля всегда кивает.",
        "Гриша по связи ругался. Говорил: ждите, у Трёх Братьев открылась вода, пришлём вездеход. "
        "Сомов не слушает. Он никогда никого не слушает.",
        "Я пойду с ними. Одних не отпущу — пропадут.",
        "Если что-то случится — Гриша не виноват. Пусть он это знает. Он нас предупреждал, я сама слышала.",
        "И ещё. Гриша, ты спрашивал меня в ноябре, а я не ответила. Потому что дура и потому что боялась.",
        "Так вот: да.",
        "Никто не должен найти этот дневник. Кроме тебя.",
        "В.",
    ])
