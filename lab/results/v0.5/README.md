# Ревизия 0.5 — Witch с мечами, 14.12.2026

По выбору пользователя основной пул: MM-02A Phantom Chronomancer, MM-01B Shadowblade Lich, MM-03B Chronomancer dual swords, MM-03A Chronomancer 2H, MM-06B Stormweaver dual swords. MM-06 (Stormweaver 2H) сохранён как архивный контроль. Новые MM-07A/B — исследовательские кандидаты, не автоматически утверждённые. [Статус](../../active-pool.json).

## Стенд
Pinned PoB v0.26.0 commit 3d6df1a6600976d50131baa5698e606f31e51db5, тот же официальный изолированный CI Docker image и профиль P3 90/110+8, Pinnacle, враг 82, дистанция 20, без forced shock/low mana/stealth/kill effects. Нативный PoB, не замер в клиенте. Публичный трекер фиксирует 1.0 Hotfix 8 (13 декабря UTC).
Источники: https://vaal.tools/patch-notes/ ; https://poexile.com/builds/witch/lich/ ; https://raiddex.com/en/path-of-exile-2/passives/necromantic-conduit ; https://poe2source.com/learn/poe2/ascendancies/blood-mage ; https://guidesofexile.com/poe2/patch-notes-1-0/witch .

PoB tree.lua содержит альтернативные варианты Lich/Abyssal Lich в одних node IDs. Проверены runtime names/stats после выбора Witch3 (обычный Lich), Witch3b (Abyssal Lich). Обычный Lich: Necromantic Conduit даёт Unholy Might вне Low Mana и теряет 5% max mana/s; Blackened Heart усиливает его по max mana. У Abyssal Lich ветка заменена умбральными душами/Offering. Не переносить эффект обычного Lich на Abyssal. Доступность замены Восхождения в живом клиенте не проверена.

## Главный результат
| ID | Оружие | Direct DPS | Mana/s net без leech | EHP (0 Wind Dancer) | Phys max hit |
|---|---|---:|---:|---:|---:|
| MM-07B Stormlich | 2 x Messer | 34799 | +84.38 | 12418 | 4362 |
| MM-07A Stormlich | Greatsword | 23101 | +271.14 | 12194 | 4285 |

Обе версии: Lich, 110 обычных + 8 paid ascendancy, 5 поддержек, 90/100 Spirit, 75/75/75/75 resist, 100% hit, без постоянного curse/shock. Два сохранённых финальных XML повторно загружены и пересчитаны, DPS совпал. PoB-коды проверены zlib/base64url roundtrip, GUI и клиент — нет.

Пул 0.4 не изменён: 29034 DPS Stormweaver dual, 22443 Chronomancer dual, 18648 Chronomancer 2H, 17219 Shadowblade Lich, 9741 Phantom. При сравнении этих итоговых билдов расход валюты не уравнен: у двух мечей два 6-affix weapons с +3 melee каждый, у 2H другой допустимый пул. Реальные цены не подтверждены (официальная торговая страница в 0.4 вернула HTTP 403). Покупок не было.

## Сопоставимый контроль Восхождений
16 профилей на тех же вещах и обычных 110 узлах Chronomancer 0.4, с проверкой/подгонкой атрибутов. Разные варианты 8 очков Восхождения; Blood Mage дополнительно free Sanguimancy. 16/16 успешно, фактическое имя Witch и Восхождение проверены.
| Вариант | Dual | 2H | Ограничение |
|---|---:|---:|---|
| Lich Conduit + Eternal Life | 24625 | 20391 | Unholy Might зависит от маны |
| Lich curse + Eternal Life | 21528 | 17915 | Не засчитаны взрывы и двойные проклятия |
| Lich Conduit + curse | 24625 | 20391 | -10.0/+6.0 mana/s, ниже порога |
| Abyssal Lich defensive | 21528 | 17915 | Миньоны/Offering не засчитывались |
| Blood Mage defence | 21594 | 18010 | -118/-112 life/s без recovery |
| Blood Mage reservoir | 21528 | 17915 | Нет доказанного life sustain |
| Infernalist defence | 22018 | 18297 | 33% life reserved |
| Infernalist spirit | 22018 | 18297 | 33% life reserved, слабее phys max hit |

Chronomancer контроль 22443/18648. Для Lich Conduit прирост около 9.7%/9.3%, EHP и phys max hit хуже. Infernalist имеет incidental 5% extra fire (не огненная концепция), Covenant не активирован; модель не прибавляет заклинания/миньонов. Blood Mage 1.0 не имеет прежнего Gore Spike. Проверены допустимые 7.4% physical attack life leech на каждом кольце и Life Leech II; Charged Slash конвертирует большую часть физики в молнию. Даже лучшие тесты дают net life (с native leech) около -102.3/-85.7 life/s; поэтому не выбран. Life Remnants, флаконы, Blood Reservoir не симулированы — это не доказательство невозможности другого Blood Mage.

## Навыки и оптимизация
- 60 skill screens (3 ascendancy profiles x 2 weapon types x 10 skills), 54 совместимых с нативным рассчитанным output. 6 ошибок без валидного DPS (Worldcutter dual и Gladiator's Prowess 2H); не считать их нулевым уроном или доказательством всех правил клиента. Остальные: Charged Slash, Cyclone, Perforate, Haemorrhage, Bloodied Blade, Blade Conduit, Skewer, Guillotine и соответствующие стат-сеты. На lightning/elemental дереве лучший прямой sustained control — Charged Slash. Не доказывает превосходство над оптимизированным физическим/bleed деревом, отдельные cooldown/channel/readied эффекты не суммировать как обычный DPS. Первоначальный probe нового gem group не обновил displaySkillList; исправлено принудительным native frame и независимыми fixture. Ошибки 6 skill screen сохранены.
- 496 оценок поддержек/атрибутов (320 dual, 176 2H), ограниченный поиск из 16 целевых 5-link наборов и последовательных generic attribute swaps. Требования, 99%+ hit, 75% всех resist, >=20 net mana/s без leech. Для Blood Mage дополнительно >=20 life/s с native leech; ни одна проверенная связка не прошла. Не глобальный optimum. Для dual tested level weapons / crit / leech, для 2H crit / leech.
- Обе финальные связки: Chaos Attunement + Close Combat II + Elemental Armament II + Lightning Mastery + Rapid Attacks II. Efficiency II не понадобилась: Soulless Form + regen gear компенсируют cost и Conduit drain. Не переносить на Chronomancer без resource retune.
- 15 обычных sword bases с одинаковым G2 набором групп аффиксов (cap 70, ilvl 85). Dual: Messer, Machete, Imperial Sword, Sabre, Kalguuran Shortsword, Vampiric Sword. 2H: Lithe Blade, Greatsword, Balanced Longsword, Holy Longsword, Khanda, Flamberge, Hungering Longsword, Tyrant Blade, Ancestral Sword. Messer лучший (34326 before tree), Greatsword 22650.48 vs Holy Longsword 22649.14 — практически ничья. 15/15 valid. Hidden/special не включены.
- 10 локальных branch variants, 547 native leaf removal evaluations. Выбрана Affliction Enforcer (gain extra physical + phys damage) в обеих версиях; сняты Crashing Wave и Mana Blessing, ровно 110 очков. Сохранены точные хеши, проверены требования. Вариант с большим физическим/хаосным деревом без lightning ещё не оптимизирован глобально.
- Контроль одинакового нового оружия: MM-03B 29601 direct DPS с +3 levels на каждом Messer, но -12.0 mana/s на атрибутах 0.4; MM-06B 29034/+41.4; MM-03A с Greatsword 19679/+98.4; архивный MM-06 с Greatsword 20005/+111.4. Не перезаписывать выбранные 0.4 XML без отдельной оптимизации. Эти контрольные профили используют тот же новый weapon fixture, но свои исходные поддержки/атрибуты; не доказательство абсолютного превосходства Восхождения.

## Защита, условия и ротация
- Conduit/Eternal Life: Soulless Form, Eternal Life, Necromantic Conduit, Blackened Heart (8 очков с small passives). Life cannot change while ES, не принимать это за бессмертие или защиту от DoT. PoB EHP и физический max hit ниже Chronomancer. В 10 armour tests переход на Armour/ES увеличил phys max hit до 4641/4563 (G3 armour only), но снизил EHP до 10647/10456; defensive XML сохранён отдельно, не выбран автоматически. Wind Dancer 3 stacks — условно EHP 13290/13050. Ghost Dance, Time of Need остаются.
- Normal direct DPS 34799/23101; Low Mana 30717/20373 отдельно; shocked15 requested 44891/29800 (не гарантированная величина shock); Despair active 36256/24067. Elemental Weakness/Enfeeble не изменили этот direct DPS в native output, не утверждать что они бесполезны. Despair (93 mana, 1.657 cast/s) выключен в финальном PoB для baseline, включён в отдельном curse-window XML. В игровом черновике указан как ручное пятое/шестое действие. Не складывать curse и shock как доказанное постоянное состояние.
- Боевое управление: Charged Slash, Sand Scour/Ready Stance, Earthrend, Rending Dash, Despair; у 2H добавлен Blade Plunge. 2H-only Blade Plunge исключён у пары. 6 расчётных сценариев 60 секунд: 20/40% движения, с/без вспомогательных умений и Despair. 0 stalls, min mana 90.34% dual / 94.11% 2H с utility. Native regen включает Conduit drain. Не учтены damage проклятия, Buried Blade, цепи, on-kill, Ready Stance, leech/flask. Primary-only contribution при 20% движения + utility: 20078/9997 DPS, не полный боевой DPS; 0.4 сравнение использовало без ручного проклятия, поэтому расписания не идентичны. Времена dash/channel — допущения.
- Профили .build конечные, 90–100, 118 уникальных stringId, exact gemId из XML, ручной выбор атрибутов. Не план прокачки. Planner 0.5 показывает только 5 выбранных и 2 исследовательских кандидата, статус и реальные XML, в старой 0.4 сохраняется архивный MM-06. Игровые файлы на ПК не менялись.

## Данные и воспроизведение
[Сравнение семи](final-summary.csv), [ascendancy](ascendancy-comparison.csv), [skill screen](skills-screen.csv), [optimization](optimization.csv), [sword bases](base-comparison.csv), [tree](tree-comparison.csv), [matched weapons](matched-weapon-controls.csv), [defence](defence.csv), [curse states](curse-states.csv), [rotation](rotation.csv), [PoB codes](pob-codes.json), [native fixtures ZIP](native-fixtures.zip) (109 файлов, включая исходные JSON, native XML, stdout, failed screen details). [Planner 0.5](../../../planner-v0.5.html) (Raw, открыть локально), [XML](../../../pob/v0.5/), [игровые черновики](../../../builds/v0.5/).

```bash
POB=/path/to/PoB
OUT=./out-v05
mkdir -p "$OUT"
python3 -m zipfile -e lab/results/v0.3/native-fixtures.zip "$OUT"
python3 -m zipfile -e lab/results/v0.4/native-fixtures.zip "$OUT"
LAB_TASK=witch-baseline-v05 bash lab/run.sh "$POB" "$OUT"
python3 lab/gear-v05.py "$POB" "$OUT"
for v in dual sword; do
  LAB_TASK=witch-skills-v05 LAB_VARIANTS="$v" bash lab/run.sh "$POB" "$OUT"
  LAB_TASK=witch-opt-v05 LAB_VARIANTS="$v" bash lab/run.sh "$POB" "$OUT"
  LAB_TASK=witch-tree-v05 LAB_VARIANTS="$v" bash lab/run.sh "$POB" "$OUT"
done
python3 lab/witch-bases-v05.py "$POB" "$OUT"
LAB_TASK=witch-bases-v05 bash lab/run.sh "$POB" "$OUT"
LAB_TASK=witch-final-v05 bash lab/run.sh "$POB" "$OUT"
python3 lab/rotation-v05.py "$OUT/witch-final-v05.json" "$OUT/rotation-v05.csv"
python3 lab/pack-v05.py "$POB" "$OUT"
```
Docker permissions (при необходимости sudo), write logs with corresponding filenames if reproducing complete ZIP. Исследование не меняло системные настройки и не автоматизировало игровой клиент. Следующее: физический/chaos tree и bleed, двойные проклятия Lich для карт, реальный budget, defense/DoT, Eclipse/тени/Ready Stance, progression P1/P2 и импорт в клиент. Варианты из выбранного пула остаются неизменными.
