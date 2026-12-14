# Ревизия 1.0 — пять основных мили-магов, совместная оптимизация

14.12.2026. Сохранены MM-07B Stormlich dual, MM-01B Shadowblade Lich, MM-03B Chronomancer dual, MM-02A Phantom Chronomancer, MM-06B Stormweaver dual. MM-03A и MM-07A перенесены в архив, MM-06 уже был архивным. Исторические результаты не удалены. Ревизии 0.7–0.9 опубликованы в main единым снимком 0a4ac00509734b0b6732ad9f0e0973dbc9e2c9e9, точное дерево 48e78181f29d865c5bfd99bcb85175bf304815c4; новый active-pool в d119e31e2013c216f25212b48aa326e25b5855b7.

## Нативный результат

| Билд | G2 DPS | G3 DPS | Uber G3 | Мана/с G3 boss | ES | Phys max hit | EHP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stormlich dual |44958|76902|23098|223.6|3193|6572|14247|
| Stormweaver dual |39064|66376|19928|74.9|3193|6834|14834|
| Chronomancer dual |30227|64319|19311|25.3|3193|8723|18835|
| Shadowblade Lich |24170|47359|14277|371.3|3309|6634|14385|
| Phantom Chronomancer |19703|39278|11859|39.8|3309|8543|18433|

PoB 0.26.0 commit 3d6df1a6600976d50131baa5698e606f31e51db5, Pinnacle82, distance20, 90 lvl, 110 ordinary + 8 paid asc. Отключены принудительные условные флаги, ручные проклятия и временные состояния. G2 — прежнее оружие плюс совместно проверенные ES/аксессуары cap70; G3 — cap85/quality20 на оружии и броне. G2 контрольные XML еще с прежними защитными аурами; G3 финальные два варианта. Не равная цена, а диапазоны обычных аффиксов из pinned data; синтетическое снаряжение не получено в игре.

60 совместных gear trials, 4 G2 resistance repairs, 6 явных gem-level repair attempts, 10/10 финальных XML reopened с совпадением DPS, regen/cost, EHP, phys hit, Spirit; 86 condition rows, 144 native action rows, 28 сценариев боя. Порог приемки: требования, 99%+ hit, 75% всех resist, >=20 net mana/s без leech. 10 финальных профилей не требуют искусственных конфигов. G3 ES и hybrid сравнивались на тех же комплектах; отдельные условные результаты не прибавлять к base.

## Что реально изменилось

- Объединили G3 оружие, чистый ES на 4 предметах, новые кольца, амулет +3 melee/+48 Spirit, более высокие ordinary mana/res rolls. На мечах flat lightning на кольцах лучше flat physical на проверенном дереве; на кинжалах физический урон лучше в выбранной G3 конфигурации.
- Все 5 G3 взяли +4 melee на каждом из двух оружий. Для MM-03B исходный уровень20 с Clarity II дал 67671 DPS, но лишь +9.3 mana/s; level19 дает 64319/+25.3. Level18 61366/+37.3. MM-02A G3 level20 прошел с +26.9/с Clarity I и +39.8 с Clarity II. G2 dagger resistance 74/74 исправлен +34 вместо +33 fire/cold на нагруднике в том же диапазоне 31–35, повторный native pass.
- У чистого ES почти нет уклонения (native EvadeChance 0), поэтому заменили Ghost Dance и Wind Dancer в G3 на Convalescence + атакующие/тематические ауры. Time of Need сохранен; Clarity I/II на нем. На мечах в standard Herald of Thunder, boss War Banner, Vitality I когда помещается. У dagger Grim Bargain (60 Spirit), Time of Need и Convalescence. 148 total Spirit; свободно 8–28. Не считать Convalescence постоянной регенерацией: cooldown30, окно около3.46–4.16с. Без ES Lich уязвим; нужен практический стресс-тест последовательных ударов. У Chrono max hit — непосредственная фаза; без Rift консервативная чувствительность ~6106/5980 (0.7 от native), не пересчитанный точный max hit.
- Blade of Night для карт, Viper Strike для одиночных целей. G3 normal Blade of Night 32682/23047 (Lich/Phantom), Ambush snapshot 44442/31085. Viper основной direct 47359/39278, poison отдельно, не прибавлен. Shadow Assault с Rage II для накопления ярости; Shroud и Eclipse сохраняются. Hotfix4 по-прежнему не позволяет Shroud убивать попаданием или накладывать damaging ailments, не засчитываем урон Shroud. Для мечей Sand Scour с Rage II, Blade Conduit с Persistent Ground II, boss Intimidate/War Banner. Не засчитывать постоянный Shock, Rage, Banner, Eclipse или бесплатные дополнительные атаки.
- Рекомендуемые привязки (предложение, не проверены в клиенте): standard мечи Charged Slash/Earthrend/Sand Scour/Rending Dash/Blade Conduit/Convalescence либо Rift; boss Charged Slash/Sand Scour/Blade Conduit/Intimidate/War Banner/Convalescence либо Rift. У dagger Blade of Night/Viper Strike/Shroud/Shadow Assault/Eclipse/Convalescence либо Rift. Остальные активные доступные навыки не обязательны на панели; Parry и доп. защита по ситуации.

## Условные состояния

| Билд | База | Mid | Peak |
|---|---:|---:|---:|
| Stormlich dual |76902|123218|175666|
| Stormweaver dual |66376|100149|142530|
| Chronomancer dual |64319|102979|146541|
| Shadowblade Lich |47359|73268|83337|
| Phantom Chronomancer |39278|52283|59628|

Mid мечей = 15 Rage, принудительный Shock15, Intimidate; peak = 30 Rage, Shock15, Intimidate, planted War Banner (native config). У dagger mid = 15 Rage + blind, peak = 30 Rage + blind + stealth. Это отдельные совместные снимки, не средний DPS. Glory для знамени и Eclipse, устойчивый Shock/Blind, реальная длительность и позиция не измерены. High Alert уникального врага может исключить blind; peak dagger не считается постоянным. PoB не полностью моделирует Sands of Time; отдельные custom 1/60% increased Skill Speed только для sensitivity, удаляются из сохраненного XML. Chrono dual peak Sands 85554/-40.6 mana/s, Phantom 54482/-34.0. Сочетание всех усилений одновременно не засчитывается в DPS среднего боя.

## 60-секундные сценарии (no leech/flasks)

| Билд | Только primary, 20% движения | Utility, 20% | Utility, 40% | Min mana % (Utility20) |
|---|---:|---:|---:|---:|
| Stormlich dual |60885|44603|24011|91.42|
| Stormweaver dual |52552|38085|20487|90.73|
| Chronomancer dual |59616|43532|24369|87.88|
| Shadowblade Lich |36745|33519|19896|92.75|
| Phantom Chronomancer |37111|33257|19961|91.11|

28 scenarios, 0 simulated stalls. Integer uses, native direct damage per use = TotalDPS/Speed, ManaPerSecondCost/Speed. 6 contact windows, fixed movement fraction, utility cast durations chosen explicitly. Dagger: 3 Shadow Assault strikes per chain (cost x3), one credited Rage hit/chain, Shroud action with zero damage, no Shade Dash/Grasp/Eclipse/poison. Sword: Sand Scour, Blade Conduit (0.8s), Intimidate (0.8s), conservative actual direct hit only; no Shock/Intimidate/Banner bonus, no projectiles/readied spin, no on-kill. Rage decays after 4s without generation, +5 on one assumed landed generator hit, apply only native snapshots at 15/30. Reserve Rift or Convalescence action, no Rift mana refund or damage prevention. Sands triangular 20s rate interpolation from native endpoints is an approximation, not in-game timing. These utility scenarios deliberately charge action time without crediting many effects; not full DPS or measured lower bound. If a button has no payoff in the actual fight, don't press it on cooldown simply for the simulation. No invented measured overlap/trigger counts.

Compared with v0.8 ED Lich 51495 conditional DoT, primary-only Stormlich 60885 and Chronomancer 59616 are competitive arithmetic scenarios. Utility model without those buffs falls below ED. Neither proven superior at equal budget/full rotations, map time or controller. Still prioritize: real boss footage/tests, dynamic clear, mitigation under repeated hits/DoT, actual market prices, campaign updates. Do not remove any of five based on the new rankings.

## Reproduce

From repository root, pinned PoB and Docker permissions as in lab/README:

    mkdir -p out-v10
    python3 -m zipfile -e lab/results/v0.9/native-results.zip out-v10
    python3 lab/integrate-v10.py /path/to/PoB out-v10
    # run each of the 3 separate slices for both integrate and final:
    # LAB_VARIANTS=MM-01B,MM-02A ; MM-03B ; MM-06B,MM-07B
    LAB_TASK=integrate-v10 LAB_VARIANTS=MM-01B,MM-02A bash lab/run.sh /path/to/PoB out-v10
    # repeat for remaining two slices, then same slices with LAB_TASK=final-v10
    LAB_TASK=recheck-v10 LAB_VARIANTS=MM-03B bash lab/run.sh /path/to/PoB out-v10
    LAB_TASK=repair-g2-v10 bash lab/run.sh /path/to/PoB out-v10
    LAB_TASK=verify-v10 bash lab/run.sh /path/to/PoB out-v10
    python3 lab/rotation-v10.py out-v10
    python3 lab/pack-v10.py out-v10

Original final-v10 MM-03B standard failed because Clarity I; recheck with Clarity II replaces only that profile. Original failed result preserved, final reopened OK. Archive includes fixtures, candidate XMLs, raw results, compact logs. verified-profiles.zip: 10 verified G3 XMLs and 5 G2 controls, plus 10 import codes. PoB codes roundtrip verified; actual GUI/client not tested. No edits to game client or PC. Current patch verification https://vaal.tools/patch-notes/ and https://guidesofexile.com/poe2/news (Hotfix8) and pinned skill data.
