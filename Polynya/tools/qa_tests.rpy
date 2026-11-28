## qa_tests.rpy — автотесты: каждый проходит игру до одной из концовок.
##
## Это НЕ часть игры: файл лежит в tools/. Чтобы прогнать тесты, скопируйте его
## в game/ и запустите из папки Ren'Py SDK:
##     renpy.sh <путь к Polynya> test qa_dawn
## (или qa_echo, qa_light, qa_rules, qa_polynya, qa_ice, qa_detour).

## Обход бага тестового модуля Ren'Py 8.1 на Python 3.12: random.randrange()
## больше не принимает float-координаты.
init python:
    import random as _qa_random
    import renpy.test.testfocus as _qa_testfocus

    class _QARandom(object):
        def __getattr__(self, name):
            return getattr(_qa_random, name)

        def randrange(self, a, b=None, *args):
            if b is None:
                return _qa_random.randrange(int(a))
            return _qa_random.randrange(int(a), int(b), *args)

    _qa_testfocus.random = _QARandom()

testcase qa_dawn:
    $ _preferences.transitions = 0
    $ _preferences.text_cps = 0
    $ persistent.qa_tuner = True
    $ persistent.qa_morse = True
    $ persistent.qa_lock = True
    "Начать"
    click until "Тимуру — к антенной мачте"
    click until "Расспросить про дочку"
    click until "Промолчать и передать"
    click until "Календарь на стене"
    click until "Пора на вахту"
    click until "Пообещать, что запишет"
    click until "Полистать старые журналы"
    click until "Закрыть"
    click until "Сходить на кухню"
    click until "Разбудить Палыча"
    click until "Показать фотографию"
    click until "Надо ехать"
    click until "Тимура — он знает"
    click until "Через пролив у Кривого"
    "Ехать этим путём"
    click until "Поискать дневник"
    click until "Под «Кедром»"
    click until "Попробовать код"
    click until "Закрыть"
    click until "В главное меню"
    assert "dawn" in persistent.endings
    $ print("QA PASSED: dawn")
    $ renpy.quit()


testcase qa_echo:
    $ _preferences.transitions = 0
    $ _preferences.text_cps = 0
    $ persistent.qa_tuner = True
    $ persistent.qa_morse = False
    $ persistent.qa_lock = True
    "Начать"
    click until "Нике — на метеоплощадку"
    click until "Сказать правду"
    click until "Спросить Палыча, что случилось"
    click until "Старая карта залива"
    click until "Пора на вахту"
    click until "Спросить, что там может быть"
    click until "Полистать старые журналы"
    click until "Закрыть"
    click until "Послушать эфир"
    ## расшифровка морзянки вручную: ЖИВЫ
    click until "Ж: ···−"
    "И: ··"
    "В: ·−−"
    "Ы: −·−−"
    "Проверить"
    click until "Ответить ключом"
    click until "«КТО ВЫ?»"
    click until "Разбудить Палыча"
    click until "Не трогать его сейчас"
    click until "Надо ехать"
    click until "Нику — она знает"
    click until "Вдоль берега"
    "Ехать этим путём"
    click until "Взять её за руку"
    click until "Спросить, когда она впервые"
    click until "Поискать дневник"
    click until "Спросить Палыча по рации"
    click until "Под «Кедром»"
    click until "когда у него день рождения"
    click until "Попробовать код"
    click until "Закрыть"
    click until "В главное меню"
    assert "echo" in persistent.endings
    $ print("QA PASSED: echo")
    $ renpy.quit()


testcase qa_light:
    $ _preferences.transitions = 0
    $ _preferences.text_cps = 0
    $ persistent.qa_tuner = True
    $ persistent.qa_morse = True
    $ persistent.qa_lock = False
    "Начать"
    click until "Нике — на метеоплощадку"
    click until "Отшутиться"
    click until "Промолчать и передать"
    click until "Пора на вахту"
    click until "Пообещать, что запишет"
    click until "Подремать до сводки"
    click until "Разбудить Нику"
    click until "это просто помехи"
    click until "Надо ехать"
    click until "Тимура — он знает"
    click until "Вдоль берега"
    "Ехать этим путём"
    click until "Поискать дневник"
    click until "Под «Кедром»"
    click until "Попробовать код"
    ## экран замка: неверный код, затем уходим
    "Открыть"
    click until "Попробовать код"
    "Оставить замок"
    click until "В главное меню"
    assert "light" in persistent.endings
    $ print("QA PASSED: light")
    $ renpy.quit()


testcase qa_rules:
    $ _preferences.transitions = 0
    $ _preferences.text_cps = 0
    $ persistent.qa_tuner = True
    $ persistent.qa_morse = True
    "Начать"
    click until "Тимуру — к антенной мачте"
    click until "Позвать работать"
    click until "Спросить Палыча, что случилось"
    click until "Пора на вахту"
    click until "Спросить, что там может быть"
    click until "Написать письмо маме"
    click until "Подремать до сводки"
    click until "Разбудить Нику"
    click until "Признаться, что тоже страшно"
    click until "Палыч прав"
    click until "В главное меню"
    assert "rules" in persistent.endings
    $ print("QA PASSED: rules")
    $ renpy.quit()


testcase qa_polynya:
    $ _preferences.transitions = 0
    $ _preferences.text_cps = 0
    $ persistent.qa_tuner = True
    $ persistent.qa_morse = True
    "Начать"
    click until "Тимуру — к антенной мачте"
    click until "Расспросить про дочку"
    click until "Спросить Палыча, что случилось"
    click until "Пора на вахту"
    click until "Спросить, что там может быть"
    click until "Сходить на кухню"
    click until "Послушать эфир"
    click until "Разбудить Нику"
    click until "Признаться, что тоже страшно"
    click until "Надо ехать"
    click until "Ехать без разрешения"
    click until "Тимура"
    click until "Напрямик через залив"
    "Ехать этим путём"
    click until "В главное меню"
    assert "polynya" in persistent.endings
    $ print("QA PASSED: polynya")
    $ renpy.quit()


testcase qa_ice:
    $ _preferences.transitions = 0
    $ _preferences.text_cps = 0
    $ persistent.qa_tuner = True
    $ persistent.qa_morse = True
    "Начать"
    click until "Нике — на метеоплощадку"
    click until "Отшутиться"
    click until "Спросить Палыча, что случилось"
    click until "Пора на вахту"
    click until "Спросить, что там может быть"
    click until "Подремать до сводки"
    click until "Ответить ключом"
    click until "ТИХИЙ НА СВЯЗИ"
    click until "Никому не говорить"
    click until "Надо ехать"
    click until "Ехать без разрешения"
    click until "Напрямик через залив"
    "Ехать этим путём"
    click until "В главное меню"
    assert "ice" in persistent.endings
    $ print("QA PASSED: ice")
    $ renpy.quit()


testcase qa_detour:
    ## Напрямик, но Палыч на связи и разворачивает к берегу
    $ _preferences.transitions = 0
    $ _preferences.text_cps = 0
    $ persistent.qa_tuner = True
    $ persistent.qa_morse = True
    $ persistent.qa_lock = True
    "Начать"
    click until "Нике — на метеоплощадку"
    click until "Отшутиться"
    click until "Промолчать и передать"
    click until "Пора на вахту"
    click until "Пообещать, что запишет"
    click until "Подремать до сводки"
    click until "Разбудить Палыча"
    click until "Надо ехать"
    click until "Нику — она знает"
    click until "Напрямик через залив"
    "Ехать этим путём"
    click until "Отвлечь разговором"
    click until "Послушать Палыча"
    click until "Поискать дневник"
    click until "Под «Кедром»"
    click until "Попробовать код"
    click until "Закрыть"
    click until "В главное меню"
    assert "dawn" in persistent.endings
    $ print("QA PASSED: dawn")
    $ renpy.quit()
