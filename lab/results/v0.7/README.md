# Ревизия 0.7 — кампания и карты: семь основных билдов (14.12.2026)

Пользователь подтвердил все семь ранее исследованных билдов как основу, поэтому active-pool.json содержит все семь. MM-06 Stormweaver с двуручным мечом оставлен в историческом архиве. Это исследование не исключает автоматически ни один кандидат.

## Что именно рассчитано

Pinned PoB PoE2 v0.26.0 commit 3d6df1a6600976d50131baa5698e606f31e51db5, тот же изолированный официальный CI Docker image и финальные деревья 0.4/0.5. 8 новых контрольных точек × 7 билдов × 2 качества оружия = 112 нативных профилей. Для уровня 90 используется сохранённый аудит 0.6 (без ручного curse, forced shock, parry и blind). Основной DPS и защита в native output; отдельные оценки удобства/сложности — модель выбора, не результат реального прохождения.

| Точка | Уровень | Обычные очки | Восхождение | Gem level | Support tier max | Сокетов поддержек (допущение) | Affix cap |
|---|---:|---:|---:|---:|---:|---:|---:|
| start |5|4|0|2|1|2|5|
| A1 |15|18|0|5|1|2|12|
| A2 |31|38|2|8|2|2|27|
| A3 |45|56|4|11|3|3|41|
| A4 |53|68|4|13|4|3|48|
| A5 |60|79|4|14|5|3|55|
| A6 |65|86|4|15|5|3|60|
| M75 |75|96|6|17|5|4|70|
| P90 |90|110|8|20|5|5|исходный G2|

Кампания 1.0 состоит из 6 актов, уровень зоны в конце около 64, первый эндгейм ~65. 22 weapon set passive points и 4 ascendancy points за первые два испытания. Уровни, обычные очки и третье испытание — целевые контрольные профили после соответствующих наград, не обещание, что все награды будут взяты на таком уровне. Третья поддержка на A3 и четвёртая на M75 предполагают найденные/купленные Jeweller's Orbs. Начало с lvl5 предполагает, что подходящее оружие уже получено; lvl1 и фактические стартовые предметы не моделируются.

Источники 1.0: https://pathofexile.gg/campaign/ (12.12.2026), https://poe2forge.com/guides/path-of-exile-2-campaign-walkthrough/ (14.12.2026), https://vtomes.com/poe2/guides/leveling-guide/, https://raiddex.com/en/path-of-exile-2/guides/skill-gems, https://www.poe2wiki.net/wiki/Uncut_Support_Gem, https://poe2db.tw/us/Charged_Slash, https://poe2db.tw/us/Shroud, pinned Data/Gems.lua / QuestRewards.lua / ModItem.lua / Bases.

## Методика native

- Из 110 финальных ordinary nodes берётся последовательность одноузловых связных добавлений по приоритету исходного дерева. Никаких невыделенных обязательных переходов. Проверено ровно stage ordinary/asc points, доступность main skill/supports, PoB атрибуты, level и Spirit. При необходимости переключаем только generic attributes. Это связная консервативная дорога к существующему билду, не глобально оптимизированное дерево speedrun.
- Lich: первые 2 очка Soulless Form, следующие 2 Necromantic Conduit; Eternal Life + Blackened Heart приходят позже. Chronomancer: Quicksand Hourglass, Phased Form, Temporal Rift позже; Stormweaver исходная ветка 0.4. На старте восхождения нет.
- Dagger старт Viper Strike + Shroud; Blade of Night с Tier 3; Shadow Assault tier5, Shadow Extraction tier7, Eclipse tier13. Sword Charged Slash + Sand Scour с Tier1, Earthrend tier3, Rending Dash tier5, Blade Plunge только 2H и позже по выбранной ротации. Стартовый Poison DoT, условные тени, on-kill, readiness, forced shock и временная скорость не включены в базовую оценку. Поэтому это сравнение устойчивой основы, а не потолок каждой комбы.
- Main skills по уровням uncut; только support gem tiers <= stage cap и >=1, исключены tier0/специальные камни на кампании. Ограниченный поиск нескольких наборов из доступных support families, выбор по ресурсному 60с DPS. Не исчерпывающий поиск всех поддержек. Auxiliary gems могут быть низкого ранга ради требований. С A1 Wind Dancer, A3 Ghost Dance, A5 Time of Need + Clarity I. Quest rewards включены по акту; pinned таблица ещё содержит Interludes, поэтому перенесены только подтверждённые +40 Spirit/+5% life в A5. Неподтверждённые interlude options выключены. Полный набор наград live 1.0 не валидировался.
- Одни и те же обычные группы аффиксов оружия для каждого этапа: entry (3), improved (4–5, позже 6). Cap ограничен уровнем и выбранным stage tier; базы не выше уровня. Реальные spawn weights и диапазоны из gear-v03, без специальных рунических баз. Сопоставимые armour/ring/amulet/belt с life, mana, res, attributes. У двух оружий два предмета, не равная цена одному 2H. Доступность этих гипотетических вещей к соответствующему акту не гарантирована.
- Boss=Boss stage area level, map/zone=None, дистанция 2м, без принудительных состояний. Native TotalDPS основной атаки. Resource-adjusted effective DPS = DPS × min(0.8,(mana pool/60 + regen)/mana cost per second), clamp 0..0.8; 20% движения, старт полная мана, без flask/leech. Это непрерывная аппроксимация за 60с (у P90 integer direct20 из 0.6). Не полная игровая ротация, не TTK конкретного босса. Урон Viper Strike poison/impale и бонусы от вторичных целей не кредитуются.

## Методика баллов

Все баллы 1..10. Выше — быстрее/лучше для clear, boss, survival, dynamic, comfort; выше — сложнее/дороже для complexity, difficulty, cost. Внутри одного checkpoint boss=10×effective DPS/best same level. Clear proxy: время = .4×best move/current move + .6×(best map DPS/current map DPS)^.65. Нормировать скорость к самому быстрому в точке. Числа .4/.6 и .65 — явные допущения (переходы, overkill и неполное масштабирование зачистки с DPS), не live данные. Для проверки отдельно посчитан вариант с +20% условным coverage каждой оружейной группы. Native AoE/kill mechanics не дают проверенного количества поражённых мобов, поэтому не выставлены как измеренный эффект.
Survival=.45 physical max hit + .25 minimum elemental max hit + .30 EHP (относительно лучшей native метрики данного уровня). Для Chronomancer с Phased Form консервативно умножены метрики на .7 — sensitivity без Rift, не новый нативный EHP. Отдельно native survival сохраняет преимущество немедленной фазы. Chaos max hit, resists, ES, mana и life в stage-native.csv.
Complexity — явная шкала количества активных действий, зависимости от теней/Glory, stance, parry, Rift. Dynamic — attack speed/movement + рубрика мобильных активных действий, не предпочтения всех игроков. Cost — индекс нагрузки: число оружий, зависимость DPS от улучшения, сокеты, число аффиксов и специальная поддержка Phantom в P90, без перевода в валюту. Comfort = .65×(11−complexity)+.35×mana_comfort (доля устойчивой regen к расходу при 80% uptime). Общая сложность = .30×complexity+.25×(11−survival)+.20×(11−boss)+.15×cost+.10×(11−mana_comfort).
Stage итог = .20 clear+.25 boss+.25 survival+.15 comfort+.10 affordability+.05 dynamic. Phase average: early (start 1/12, A1 1/4, A2/A3 по 1/3); middle A4/A5/A6 по 1/3; endgame M75 40% и P90 60%. DPS среднего этапа — арифметическое взвешенное контрольных DPS, не среднее по времени игры. Итоговое сравнение balanced: ранняя кампания 25%, поздняя 25%, карты 50%. Альтернативные веса campaign/maps/controller/dynamic в ranking.csv и comparison-data.json. Никаких автоматических изменений списка кандидатов.
 
## Результаты и файлы

[Сортируемый планировщик 0.7](../../../planner-v0.7.html) (Raw, открыть локально). [Нативные 112 профилей](stage-native.csv), [63 checkpoint ratings](stage-ratings.csv), [21 phase ratings](phase-summary.csv), [5 вариантов общего рейтинга](ranking.csv), [данные и веса](comparison-data.json). Архив каждого билда содержит 16 native XML, native report и PoB codes (zlib/base64url roundtrip; GUI не проверен), [точные fixtures и логи](progression-fixtures.zip).

## Воспроизвести

    mkdir -p out-v07
    python3 lab/progression-v07.py /path/to/PoB out-v07
    LAB_TASK=progression-v07 bash lab/run.sh /path/to/PoB out-v07
    python3 lab/compare-progression-v07.py out-v07
    python3 lab/pack-progression-v07.py out-v07
    (cd lab/results/v0.7 && sha256sum -c SHA256SUMS)

Docker permissions (при необходимости sudo). Можно разбить native run через LAB_VARIANTS, а stage subset через третий аргумент (start,A1,...). Не смешивать overlapping subset outputs. Нативные JSON и XML из завершённого прогона; полный output сохраняется на стенде. Сырые PoB-архивы содержат расчёты и не требуют придумывать новые данные.

## Ограничения

Не получены реальные цены; прежний trade запрос получил 403. Нет игрового теста (акты, карты, боссы, геймпад, поведение AI теней), нет измеренного полного DPS при фактической ротации в кампании. Нативные и сценарные данные 0.6 остаются отдельным дополнением для эндгейма. Нельзя экстраполировать 60-секундный ресурсный цикл к реальному прохождению и называть минуты или валюту. Условные проценты оценки, стоимость и gameplay complexity не факты игры. Не применять модификации к клиенту, файлы на ПК не менялись.

## Итоговый рейтинг

112/112 native profiles успешно, 63 stage ratings, 21 phase ratings, 35 строк альтернативных рейтингов. Нормализация относительно семи кандидатов, а не мировой меты.

| Билд | Акты 1–3 | Акты 4–6 | Карты | Общий балл |
|---|---:|---:|---:|---:|
| Stormlich dual | 8.83 | 8.23 | 8.19 | 8.36 |
| Stormlich 2H | 8.91 | 8.23 | 7.55 | 8.06 |
| Stormweaver dual | 8.64 | 7.83 | 7.83 | 8.03 |
| Chronomancer dual | 8.71 | 7.91 | 7.30 | 7.80 |
| Chronomancer 2H | 8.80 | 7.93 | 7.05 | 7.70 |
| Shadowblade Lich | 7.04 | 5.68 | 6.03 | 6.20 |
| Phantom Chronomancer | 6.91 | 5.41 | 5.27 | 5.72 |

Старт: Stormlich 2H и Chronomancer 2H позволяют вложиться в одно оружие. Середина: Stormlich 2H/dual почти равны по составному индексу. На картах Stormlich dual выигрывает в каждом проверенном варианте весов; Stormweaver dual ближе всего по урону. У Chronomancer возможна более высокая живучесть при грамотном Temporal Rift, но рейтинги не засчитывают отмену всей задержки автоматически. Shadowblade и Phantom остаются полноценными кандидатами; ранние цифры исключают Poison DoT, on-kill, тени и Eclipse. Endgame conditional сценарии см. v0.6.

Практическая поправка: в исходном одинаковом бюджетном наборе A6/M75 cold resist у MM-01B 46%, fire 112% и lightning 120% до капа. Замена одного +33% fire на +33% cold на перчатках или ботинках даёт 79% fire/cold, без нового суффикса. Это арифметическая корректировка, отдельного повторного нативного прогона не было. Перед картами проверить на каждом персонаже 75/75/75, chaos, требования и реальное восстановление.
