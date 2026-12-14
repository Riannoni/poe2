# Ревизия 0.4 — два меча, Phantom Chronomancer и пять поддержек
14.12.2026. Сохранён pinned PoB PoE2 v0.26.0 (3d6df1a6600976d50131baa5698e606f31e51db5), официальный изолированный CI Docker image и профиль P3 (90/110+8, Pinnacle, враг 82, дистанция 20, без forced shock/stealth/low mana). Ревизия 0.3 — контроль. Игра 1.0 Hotfix 8 по публичным трекерам; Shroud по-прежнему не считать источником убийств или damaging ailments. Проверка 14.12: https://guidesofexile.com/poe2/news и https://www.poe-vault.com/poe2/news/path-of-exile-2-1-0-hotfix-tracker . Расчёты не являются игровым DPS.

## Результаты
| ID | Оружие | Direct DPS | Мана/с без leech | EHP (0 Wind Dancer) | Phys max hit |
|---|---|---:|---:|---:|---:|
| MM-01B | Два Honed Dagger, Lich | 17219 | +92.36 | 13433 | 4347 |
| MM-02A | Два Honed Dagger, Phantom Chronomancer | 9741 | +28.52 | 17387 | 5599 |
| MM-03A | Lithe Blade, Chronomancer | 18648 | +72.09 | 16305 | 5697 |
| MM-03B | Два Messer, Chronomancer | 22443 | +50.19 | 16829 | 5877 |
| MM-06 | Lithe Blade, Stormweaver | 18701 | +72.67 | 13306 | 4667 |
| MM-06B | Два Messer, Stormweaver | 29034 | +41.39 | 13765 | 4825 |

Все 6 XML повторно загружены и пересчитаны, DPS совпал. 75/75/75/75 сопротивления, 90/100 Spirit. Финальные выбранные билды — максимальный direct DPS в ограниченном наборе испытанных вариантов с резервом >=20 mana/s без leech, hit >=99%, выполненными требованиями и capped resist. Это не глобальный оптимум и не равная цена. Броня/ES и крупные физические удары остаются слабым местом. Не считать готовностью к Uber.

## Два меча: прямой контроль
40 сравнительных профилей (16 dual sword, 6 dagger bases, 18 control/armour tests), все требования выполнены, явные аффиксы разобраны. G2 сохраняет качество аффиксов 0.3 (cap required ilvl 70; actual ilvl 85). При одинаковых двух поддержках Messer x2: 12892/12615 против 10905/10671 с двуручным мечом (+18.2%). G3 Messer x2: 16204/15856 до дополнительных поддержек. Machete, Imperial Sword, Sabre уступили в этом тесте. Два Messer с G1 weapon affixes, G2 остальная экипировка дают 9500/9296 (ниже G2 двухручного). Это чувствительность к качеству оружия, не цена.
MM-03B использует тот же класс и дерево, что MM-03A, MM-06B — Stormweaver на том же обычном дереве, что MM-06. Blade Plunge удалён из dual (требуется 2H sword). Charged Slash, Earthrend, Sand Scour, Rending Dash совместимы; Ready Stance и Buried Blade не считаются постоянными бонусами.
## Phantom Chronomancer
- 2424 (0.3 G2, 2 поддержки) -> 4439 (5 поддержек) -> 8287 (новые аффиксы + 8 Dex->Int) -> 9741 (3 локальных пассивных swap), в 4.02 раза выше исходного прямого DPS. Все шесть dagger bases протестированы: Honed Dagger лучший normal direct; скрытые/условные имплиситы не гарантированно моделируются.
- Основная связка Blade of Night: Chaos Attunement + Close Combat II + Efficiency II + Pinpoint Critical + Supercritical. 5 поддержки требуют соответствующих сокетов/рангов в игре, не предполагать доступность в кампании. Shadow Assault 3865, Shadow Extraction 2589 при индивидуальной оптимизации 5 supports и исходной G2 экипировке; эти значения не складывать с основной атакой. Во финальном XML оставлены обычные вспомогательные группы.
- +3 to Level of all Melee Skills на каждом Honed Dagger (отдельный свободный суффикс), +2 на амулете, дополнительный flat physical attack damage prefix на обоих кольцах; реген маны на обоих кольцах и амулете. +уровни на оружии без доп. восстановления снижают запас маны: weapon-level -> -19.17/s; level-flat-regen-amulet -> +19.22/s до атрибутов; восемь generic Dex узлов перенесены в Int, +28.52/s после. Capped F/C за счёт допустимых верхних роллов G2 на теле.
- Сохранён тематический вариант, запрещающий снимать Shade/Darkness/Ambush/Stealth и ряд тематических notable. Три замены: Blighted Blade -> Attack Damage, Distracted Target -> Attack Damage, Critical vs Blinded -> Attack Damage (точные хеши в phantom-passives-v04.json). Альтернативный hit-only proxy снимает Dissimulation и Silent Steps, но не даёт лучшего direct DPS (9741), поэтому не выбран. Это локальная оптимизация 110 очков, не полный глобальный поиск; теневые механики не доказаны в клиенте.
- Native audit final: Normal Strikes 9741, Ambushing 12713 в отдельном stat set, не постоянный. Grasp of Darkness native AverageDamage ~2039, Backstab ~1849, Shade Dash ~3079. Не складывать tooltip TotalDPS. effect-sensitivity.csv — только условный вклад 0–3 событий native AverageDamage на 10 секунд (не подтверждённое число попаданий или полная ротация). Взрыв Grasp при потреблении/immobilise, on-kill, количество Shades, Eclipse, Sands of Time и Time Snap всё ещё требуют отдельной игровой проверки. Shroud не кредитуется уроном.
## Поддержки, аффиксы, атрибуты, защита
- 693 оценки сочетаний поддержек в 8 задачах. Ограниченный beam width 2 + ресурсная ветвь, до 5 distinct families, фактическое присутствие каждой поддержки в active effect, требования, net regen >=20/s без leech. Elemental Focus исследован, исключён из выбранных lightning вариантов, поскольку запрещает ailments.
- 38 тестов дополнительных аффиксов. Обычные аффиксы из pinned ModItem.lua, веса по базе, 3/3 и реальные диапазоны; +3 melee skill на one-hand weapon, не на 2H из этого пула. Две руки могут суммарно повышать уровень; PoB так рассчитал, acquisition/client не проверены. 316 тестов атрибутов, 762 локальные оценки пассивок Phantom (включая remove/add/swap). Критические суффиксы вместо уровней остаются полезны при дефиците маны; у MM-03B максимальная level-gear конфигурация 29601 direct DPS имеет всего +3.79 mana/s и не выбрана. MM-06B смог удержать уровневую конфигурацию с запасом.
- 48 тестов защиты/духа: Ghost Dance + Wind Dancer + Time of Need, по 30 Spirit. Подобраны уровни 10 у кинжалов, 15 у 2H, 20 у dual swords по требованиям атрибутов. Wind Dancer 0 и 3 стадии раздельно; EHP на 3 стадиях условный (например Phantom 19010 против 17387, MM-03B 18012 против 16829). Восстановление ES от Ghost Dance и лечение/очистка Time of Need не считаются постоянным лечением. Armour/ES G2/G3 на исходных билдах незначительно увеличили phys max hit (например Phantom 5599 -> 5811/5960), но снизили EHP (17210 -> 13473/13871); не выбраны автоматически. Требуется отдельная модель DoT/частоты ударов.
- 101 нативная строка навыков/подэффектов в final audit. 18 ресурсных сценариев 60 секунд без флаконов/leech, 0 stalls. Основные навыки дискретны, остальные времени/затраты согласно rotation-v04.py, 20/40% movement. Для dual исключён Blade Plunge. Primary-only вклад при 20% движения + utility: 7445/4984/9421/14433/9633/18275 (в порядке таблицы). Минимальная мана 92.14/93.02/93.78/93.20/93.78/89.55%; не полный DPS. Условные buff windows и реальные анимации не измерены.
## Торговый бюджет, клиент и ограничения
Официальная лига: [Conquerors of Wraeclast](https://www.pathofexile.com/trade2/search/poe2/Conquerors%20of%20Wraeclast). Однократный GET страницы с сервера вернул HTTP 403 (Cloudflare); обход не применён, реальные цены/равный бюджет не подтверждены. G2 и G3 обозначают качество аффиксов, не стоимость. Измерить сравнимые корзины нужно в авторизованном браузере или клиенте, не покупать автоматически.
Включены 6 конечных игровых .build, 118 уникальных stringId (110+8), точные gemId из final XML, attribute choices в примечаниях. Интервал 90–100 означает только конечный профиль, а не новый проверенный порядок прокачки. Исходные .build 0.2 сохранены. Импорт в игровой клиент, GUI PoB и реальные боевые измерения не выполнены, игровые файлы на ПК не перезаписывались. Новый offline planner содержит 6 итоговых билдов, сортировку, пассивки, камни, предметы и коды; проверка структуры/JS отдельно от реального GUI. 
## Данные
- [Сравнительный планировщик](../../../planner-v0.4.html) (Raw, открыть в браузере локально).
- [Финальные XML](../../../pob/v0.4/) / [коды PoB](pob-codes.json) / [игровые черновики](../../../builds/v0.4/).
- [final-summary.csv](final-summary.csv), [comparison.csv](comparison.csv), [support-best.csv](support-best.csv), [offence-summary.csv](offence-summary.csv), [spirit-summary.csv](spirit-summary.csv), [rotation.csv](rotation.csv), [effect-sensitivity.csv](effect-sensitivity.csv).
- [native-fixtures.zip](native-fixtures.zip): 115 файлов, исходные JSON и exact affix manifests, все промежуточные успешные XML, журналы и CSV. ZIP CRC, PoB-code roundtrip и контрольные суммы проверены. Сценарий запуска с root job первоначально столкнулся с git dubious ownership; повторён с process-scoped safe.directory, глобальные настройки Git не менялись.
## Воспроизведение
Из корня репозитория, Docker permissions (при необходимости sudo для bash lab/run.sh):
```bash
POB=/path/to/PoB
OUT=./out-v04
mkdir -p "$OUT"
python3 -m zipfile -e lab/results/v0.3/native-fixtures.zip "$OUT"
python3 lab/gear-v04.py "$POB" "$OUT"
LAB_TASK=compare-v04 bash lab/run.sh "$POB" "$OUT"
for v in MM-02A MM-01B MM-03A,MM-03B MM-06,MM-06B; do
  LAB_TASK=support-v04 LAB_VARIANTS="$v" bash lab/run.sh "$POB" "$OUT"
done
python3 lab/offence-v04.py "$POB" "$OUT"
for task in offence-v04 attributes-v04 phantom-passives-v04 spirit-v04 audit-v04; do
  LAB_TASK="$task" bash lab/run.sh "$POB" "$OUT"
done
python3 lab/rotation-v04.py "$OUT/audit-v04.json" "$OUT/rotation-v04.csv"
python3 lab/pack-v04.py "$POB" "$OUT"
```
Записывайте stdout каждого native запуска в соответствующие .log для полного архива, как в опубликованном fixture. Не использовать synthetic DPS как live performance.
## Следующее исследование
- Реальные цены и нормализованный бюджет; не считать 29k на двух дорогих 6-affix weapons равноценными 18.7k на одном.
- Time Freeze / Time Snap / Sands of Time, Eclipse, тени и Ready Stance: измерить окно, попадания и условия; затем полная ротация.
- Endgame defence: DoT, физический max hit, распределение атрибутов/защитных пассивов и реальные руны/камни; отдельно проверить MM-01A/C и MM-02B на новых вещах.
- Реальный импорт и геймпад, progression P1/P2, русские имена камней; только после проверки менять .build progression.
