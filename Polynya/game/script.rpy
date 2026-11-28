## script.rpy — точка входа и пролог.
##
## Структура:
##   script.rpy   — пролог
##   ch1.rpy      — Глава 1. Мыс Тихий
##   ch2.rpy      — Глава 2. Сигнал
##   ch3.rpy      — Глава 3. Буря идёт
##   ch4.rpy      — Глава 4. Лёд
##   ch5.rpy      — Глава 5. Полынья
##   endings.rpy  — шесть концовок

label start:
    $ quick_menu = False
    scene black
    stop music fadeout 1.0
    play ambient "audio/amb_wind.ogg" fadein 4.0 volume 0.45
    play radio "audio/radio_static.ogg" fadein 3.0 volume 0.35
    pause 2.0

    lg "{cps=26}ЖУРНАЛ РАДИОСВЯЗИ\nСТАНЦИЯ «МЫС ТИХИЙ»\n\n14 декабря 1991 года{/cps}"
    lg "{cps=30}03:40 — «Полынья» вызывает «Тихий». Слышимость — три балла.{/cps}"
    lg "{cps=30}03:41 — «Полынья»: генератор встал, на станции минус двадцать.\nИдём к вам по льду на тягаче. Трое. Все живы.{/cps}"
    lg "{cps=30}03:43 — Передал: идти запрещаю. Ждите, вышлем вездеход.\nОбходите Трёх Бра…{/cps}"
    lg "{cps=18}03:52 — Связь прервана.{/cps}"
    lg "{cps=30}04:00 — Вызываю «Полынью». Ответа нет.\n04:30 — Вызываю «Полынью». Ответа нет.\n05:00 — Вызываю «Полынью». Ответа нет.{/cps}"
    lg "{cps=22}Радист — Г. Ермаков.{/cps}"

    stop radio fadeout 2.0
    scene bg station with Dissolve(3.0)
    show snow_calm
    play music "audio/music_theme.ogg" fadein 3.0
    call screen title_card with Dissolve(1.5)
    jump ch1
