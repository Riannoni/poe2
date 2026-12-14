# Ревизия 0.6 — выбор класса из семи кандидатов, 14.12.2026

## Решение

**MM-07B Stormlich, два меча — первый кандидат для реального прохождения.**
MM-03B Chronomancer, два меча — альтернатива для игрока, который ценит контроль времени и умеет использовать Temporal Rift. MM-06B — сильный запасной вариант с простым lightning DPS. MM-07A — разумный вариант с одним оружием, особенно пока нет двух хороших одноручных мечей. Shadowblade Lich не исключать: усиленные тени и Eclipse заметно сокращают разрыв в благоприятных сценариях. Phantom оставлять ради тематики и тактики, а не максимума урона. MM-03A уступает dual-версии по урону, но не требует пары оружия. Это рекомендация для проверки в клиенте, не объявление победителя по живым боссам. Утверждённый пул в active-pool.json не изменён.

## Нативный результат P3

PoB 0.26.0 commit 3d6df1a6600976d50131baa5698e606f31e51db5, тот же официальный CI Docker image и профиль P3 (90/110+8), Pinnacle level 82, дистанция 20 (2 метра). Исходные XML 0.4/0.5. Принудительные shock, blind, stealth, parry, recent kill, curse, low mana выключены, Wind Dancer 0 stages. MM-01B прежние 17219 включали активный Despair, поэтому правильное сравнение без проклятия даёт 15195. Исходные XML не перезаписывались.

| ID | Pinnacle | Uber 84 | Entry weapon | Top sustainable | EHP | Physical hit | Net mana | +Clarity I |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MM-07B |34799|10456|19568|53758|12418|4362|84.4|137.5|
| MM-06B |29034|8717|16438|32332|13765|4825|41.4|61.1|
| MM-07A |23101|6941|17391|34000|12194|4285|271.1|323.0|
| MM-03B |22443|6734|16759|32963|16829|5877|50.2|66.6|
| MM-03A |18648|5600|14840|28908|16305|5697|72.1|90.0|
| MM-01B |15195|4590|7607|26235|13433|4347|92.4|144.6|
| MM-02A |9741|2952|4699|12213|17387|5599|28.5|47.1|

Net mana = ManaRegenRecovery − ManaPerSecondCost основной атаки без leech. Clarity I на Ghost Dance совместима во всех семи профилях, использует свободные 10 Spirit; это отдельно проверенный апгрейд, а не сохранённая новая сборка. Суммарная совместимость всех альтернативных апгрейдов отдельно не доказана.

## Оружие, камни, дистанция

123 результата: оружие, асимметричная пара (одна улучшенная, другая entry), уровень 16/18/20, качество 20%, лучшие допустимые подмножества 2/3/4/5 исходных поддержек. Entry = G1 req affix level cap58, G2 cap70, top cap85 +20 quality; уровень персонажа и остальные вещи P3. Это НЕ кампания и НЕ три рыночных бюджета. Базы и группы аффиксов из pinned PoB, точные fixture в native-sweep.zip. Варианты с предупреждениями Maximum Darkness сохраняются, но не объявляются полным расчётом Darkness. Best sustainable требует valid, net mana >=20 без leech, ноль предупреждений. Это порог стенда, не закон игры; retune ограничен заменой одной поддержки на Efficiency II и необходимыми узлами атрибутов.

У MM-03B top-level 47956 при -44.9 маны/с и у MM-06B top-level 47038 при +9.2 не проходят порог; Phantom top-level 17144/+1.7 тоже. Это потенциально решаемо, а не исключённые билды. Отдельная Clarity I помогает, но совместная оптимизация этих топ-предметов с Clarity ещё не выполнена. MM-07B top-level проходит: 53758 и +231.4. Качество основной атаки 20% существенно усиливает кинжалы (MM-01B 17247, MM-02A 11889), но не обычный Charged Slash. Не выдавать стоимость синтетических вещей за актуальную цену: в 0.4 официальный trade вернул 403; в 0.6 реальные цены не получены. Один хороший 2H может быть практичнее двух дорогих 1H.

Проверено 7 × 21 независимых условий + original/base/ambush: 165 строк conditions.csv. Map, boss, uber, distance, shock15/30, blind, lowMana, recent kill, wind3, parry, heavy stun, stealth, melee/spell/DoT, 2000 raw physical, fire 2000 +25% penetration, chaos 2000. Не перемножать независимые снимки. На MM-07B forced shock15 =44891, parry =52199 (условный одиночный снимок). У MM-03B shock15=28951, parry=33664. Не считать постоянным состоянием. LowMana MM-07B=30717, MM-01B=10276. Uber — именно настройка PoB, не замер конкретного босса.

## Тени и Eclipse

Нативные значения MM-01B: normal 15195, blind 20436, ambush 20339, ambush+blind 27514. MM-02A: 9741/11206/12713/14696. Engulfed in Darkness даёт blind, но уникальный враг на High Alert не может быть ослеплён (8 секунд после входа в Stealth). В модели учтено это ограничение после Shroud; отдельный оптимистический сценарий отключает его, не претендует на boss DPS.

Оба дерева: 40 max Darkness, 5 max Shades (3 базовых +2), 9.9 сек длительность по базовой длительности и узлам, без учёта смерти от врага. 2% more за Darkness, generic shade echo 50% damage proxy, отдельный Shade Dash без inherent penalty. Не суммировать native TotalDPS подэффектов. Из 28 результатов 5-support sweep Shadow Assault/Extraction выбраны лучшие индивидуально допустимые:
- Shadow Assault (оба): Chaos Attunement + Close Combat II + Efficiency II + Heft + Rapid Attacks II. Direct 10817/8689, AverageDamage trigger 6760/5448.
- Shadow Extraction: тот же набор у лича; Supercritical вместо Heft у Phantom. Direct 8498/6251, AverageDamage trigger 4245/3040.
- Grim Bargain (60 Spirit, level20): 3 Darkness/s при недавнем crit, 22% increased counted consumption. Вариант оставляет Ghost Dance, снимает Wind Dancer и Time of Need. Cloak of Darkness — другая защитная альтернатива, Guard не постоянен и не прибавлен к EHP. Dark Torture (30 Darkness) отдельно проверен, не бесплатное постоянное Ambush.
- Eclipse: 100 Glory, 0.75с cast, 3с grace, затем 7.3 Darkness/s с удвоением каждую секунду. Атаки считают максимальную Darkness expended, длительность Shades приостановлена; прирост Darkness снижен на 80%. При 40 Darkness, без пополнения, около 5.4с окна (модель 0 quality). Качество Eclipse и Blade of Night проверено отдельно. Не обещать бессрочный Eclipse. Возможна потеря Stealth, урон/выживание теней и фактический сбор Remnants не измерены.

## Хрономант и защита

Sands of Time: 60→1% increased Skill Speed за 10с, обратно за 10с. PoB не распознаёт пассив Grants Sands of Time; отдельные custom 1% и 60% работают, 30.5% не разобран (не использовать этот результат как среднее). Интерполяция концов: Phantom 11928, Chrono 2H 21770, Chrono dual 26201 DPS proxy непрерывной атаки. На максимуме Phantom 14059/-34.8 маны; 2H 24804/+34.3; dual 29852/+10.4. Нужен запас на пик. Скорость действия не означает ускорение всех cooldown. Temporal Rift возвращает состояние примерно 4с назад, очищает очередь Phased Form, cast 0.1с, cooldown ~5.1с; требует правильного тайминга. Apex slow 20% — не гарантированная величина на конкретном Uber.

PhysicalMaximumHitTaken у Chrono учитывает немедленную фазу 30% less, но отложенный урон через 4с не следует считать исчезнувшим. При отсутствии Rift/лечения для изолированного удара дана грубая вилка .7..(.7/.91) от native max: MM-03B 4114–4521, MM-03A 3988–4382, MM-02A 3919–4307. Это sensitivity двух трактовок delayed damage, не точное правило клиента. Без правильного Rift не объявлять 5877 unconditional max hit. Ветка лича Eternal Life условна наличием ES; DoT и истощение ES требуют живой проверки. PoB EHP на DoT отсутствует (nil, не ноль); сохранены multipliers и отдельные elemental/chaos stress tests в defence.csv. Armor/ES свопы исследовались в 0.5; в 0.6 исходный armor не переоптимизирован глобально.

## Модель ротации 60 секунд

88 сценариев: 7 билдов × 2 доли движения × 4 варианта действий, плюс 32 dagger sensitivity. Действия целочисленные, время/cost от PoB, без leech/flask, фиксированные move windows (20%/40%); вспомогательные тайминги, доли попаданий, retention и проклятия не являются измеренными. Отсутствие stalls здесь не гарантирует ресурс в игре. Не credit on-kill, Shroud damage, Whispers, Inevitable Agony, Rift/guard, impale, Shock and Awe, Seething Metal в основной модели. Сценарий low/mid/high — разные action mixes, не гарантированная монотонная шкала. Sands учитывается средним коэффициентом скорости только в utility. Для dagger mid/high Grim: 1.5/3 Darkness/s, гипотеза что regen считается Glory, без стартовой Glory. По 1–2 Eclipse за 60с, не каждый бой. В high-alert sensitivity ограничено ослепление; верхние варианты без alert — не боссовый результат. Optimized secondaries используют индивидуальные проверенные пары primary/trigger; совместный XML не проверен. Модель не учитывает точную анимацию отдельных рук, потенциальный обрыв Stealth и все consumption/refresh rules, позицию теней/врагов. Grasp не взрывается от каждого удара. Sword: явная стоимость Earthrend, Sand Scour/Ready, Dash, Blade Plunge для 2H, опциональные projectile/charged blade hits, parry и shock не перемножаются. Не считать обязательными все кнопки.

| ID | Direct, 20% move | Utility-mid, 20% | Utility-mid, 40% | Grim/optimized mid, 20% | Grim/optimized high, 20% |
|---|---:|---:|---:|---:|---:|
| MM-07B |27380|23487|16158|—|—|
| MM-06B |22844|18922|13008|—|—|
| MM-03B |17897|17522|12554|—|—|
| MM-07A |18175|14559|9013|—|—|
| MM-03A |14409|13558|9460|—|—|
| MM-01B |11908|10783|7998|17889|27322|
| MM-02A |7622|9050|6802|14507|21043|

Ротация с дополнительными кнопками не всегда выгоднее удержания основной атаки. Grim/optimized mid/high соблюдают High Alert; без него high 31370/22529. Нельзя сравнивать optimistic dagger с conservative sword и делать вывод о победителе. Аналитическая точка crossover отдельно в dagger-crossover.csv, это условный порог при полном Darkness/echo, не достижимый uptime. Все 88 сценариев без stall в заданной модели.

Shock and Awe требует 50 Glory, получает 5 за shock, длится 10с; проверены gem/trigger в native-special (например AverageDamage Charged Bolts 1576 у MM-07B). Частота шоков/срабатываний не доказана. Defensive Stance совместима с Sand Scour, условный Guard 5% max life; Seething Metal вместо Time of Need даёт дополнительный тип снаряда, не гарантированное попадание. 

## Как выбирать и что проверить вручную

1. MM-07B: Charged Slash основной; Earthrend, Sand Scour, Rending Dash, Parry; опционально Shock and Awe. 4–6 активных кнопок, основной урон не требует полного цикла. Высокий потолок, хороший mana sustain, слабее запас защиты, чем у Chrono по немедленной фазе. Проверить падение ES, DoT и фактическую зачистку.
2. MM-03B: те же атаки/utility, вместо дополнительного burst — Temporal Rift. Скорость меняется по циклу, выбор момента врыва и возврата повышает требования к игроку. Для босса проверить mana при верхнем Sands и delayed hits.
3. MM-06B: проще прямой lightning вариант; реальные shock effect/uptime и Shock and Awe надо проверить отдельно.
4. MM-07A: одно оружие, Blade Plunge допустим, большой ресурс; полезно как бюджетный кандидат, но стоимость не измерена.
5. MM-01B: Blade of Night, Shroud, Shadow Extraction, Shadow Assault, Eclipse (опц. Whispers/Despair); тестировать сколько теней живёт и попадает, как накапливается Glory. Проверить loss of Wind Dancer/Time of Need при Grim. MM-02A аналогично +Rift, меньше direct. MM-03A контроль 2H.
Кнопки — предложения для теста, не уже проверенная раскладка; можно снять второстепенный навык. Для кампании сравнить одинаковые реальные редкие оружия на уровне 15/30/50/65, не экстраполировать P3 к старту. Реальный тест: одинаковая стоимость оружия; карта одного уровня/схожие моды; один и тот же босс; по 3–5 попыток; median time to kill, смерти, flask use, простои маны, фактические попадания, окна Eclipse/Glory, удобство управления. Сначала MM-07B/MM-03B/MM-01B. Не автоматизировать клиент.

## Воспроизведение и файлы

[Сравнительный планировщик](../../../planner-v0.6.html), [summary](summary.csv), [conditions](conditions.csv), [gear](gear-sensitivity.csv), [actions](action-audit.csv), [extra skills](extra-skills.csv), [special](special-summary.csv), [secondary supports](secondary-supports.csv), [rotation](rotation.csv), [crossover](dagger-crossover.csv), [defence](defence.csv). Сырые JSON и компактные диагностические логи: [audit](native-audit.zip), [sweep](native-sweep.zip), [special](native-special.zip). Повторяющиеся строки лога удалены из ZIP, полные оригинальные логи остались на стенде. 143 отдельных action rows, 38 extra skill tests, 45 special snapshots, 28 secondary combinations, 123 gear/socket/gem outcomes и 88 action-cycle scenarios. Числа не количество уникальных готовых билдов. SHA256SUMS — проверка файлов.

Использовать pinned PoB 0.26.0, Docker permissions и отдельный выходной каталог. Из корня репозитория:

    LAB_TASK=probe-v06 bash lab/run.sh /path/to/PoB out-v06 >out-v06/probe.log 2>&1
    python3 lab/gear-v06.py /path/to/PoB out-v06
    # Для каждой задачи можно указать LAB_VARIANTS=comma-separated subset; имя JSON содержит suffix.
    LAB_TASK=audit-v06 bash lab/run.sh /path/to/PoB out-v06
    LAB_TASK=sweep-v06 bash lab/run.sh /path/to/PoB out-v06
    LAB_TASK=special-v06 bash lab/run.sh /path/to/PoB out-v06
    python3 lab/model-v06.py out-v06
    python3 lab/pack-v06.py out-v06
    (cd lab/results/v0.6 && sha256sum -c SHA256SUMS)

Перед probe создать out-v06. Не смешивать all и subset JSON в одном output. Формат native допускает nil/error, не заменять их нулём. Профили, дерево, trade и реальные измерения не переутверждены. Исторический v0.5 сохранён полностью.

Источники механик: pinned PoB data; https://poe2db.tw/us/Attacks ; https://poe2db.tw/us/Blind ; https://poe2db.tw/us/Engulfed_In_Darkness ; https://poe2db.tw/us/Blade_of_Night ; https://poe2db.tw/us/Shadow_Assault ; https://poe2db.tw/us/Grim_Bargain ; https://poe2db.tw/us/Eclipse ; https://poe2db.tw/us/Sands_of_Time ; https://poe2db.tw/us/Phased_Form ; https://poe2db.tw/us/Temporal_Rift ; https://poe2db.tw/us/Shock_and_Awe ; https://www.poe-vault.com/poe2/news/path-of-exile-2-1-0-hotfix-tracker . Проверка 14.12.2026.
