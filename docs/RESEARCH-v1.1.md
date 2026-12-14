# Исследование пяти melee-сборок Witch / Sorceress — v1.1

Дата проверки: **14 декабря 2026**. Игра: **PoE 2 1.0**. Область исследования: MM-07B Stormlich dual, MM-01B Shadowblade Lich, MM-03B Chronomancer dual, MM-02A Phantom Chronomancer и MM-06B Stormweaver dual.

Документ объясняет, какие механики сильных актуальных сборок можно перенести на выбранные классы, какие предметы заслуживают следующего эксперимента и как проверять результат. Названия игровых навыков и свойств сохранены на английском, чтобы их было удобно находить в игре и PoB.

**Статус сборок:** в историческом отчете v0.9 лучшие варианты урона и ES-защиты были отдельными. В последующих объединенных комплектах и в v1.1 они уже совмещены; свежий нативный повторный импорт прошел аудит. Итоговое сравнение v1.1 повторяется от пяти опубликованных boss XML Revision 1.0 на [commit `23ea7db8166507ad59917367d5a615055835ab54`](https://github.com/Riannoni/poe2/tree/23ea7db8166507ad59917367d5a615055835ab54). Ранние frozen V10 G3-es использовались для предварительного отбора гипотез и не подменяют эту контрольную точку. Ниже описаны внешние основания и дальнейшие гипотезы, а не новые численные результаты v1.1. Нативный расчет подтверждает модель и экспорт; игровой замер в клиенте остается отдельной проверкой.

**Границы доказательств:** свежие исходные PoB-экспорты перечисленных авторских гайдов в этой исследовательской работе не получены. Сохраненные ранее внешние профили есть в репозитории. Равная рыночная стоимость нашей экипировки и актуальных авторских сборок не установлена; паритет с топовой метой пока не доказан.

## 1. Версия игры и пределы актуальности

GGG подтверждает полный релиз 1.0 11 декабря 2026 в 19:00 UTC. Самый свежий проверенный выпуск `PathOfBuildingCommunity/PathOfBuilding-PoE2` — **v0.26.0**, опубликован 14 декабря; commit `3d6df1a6600976d50131baa5698e606f31e51db5`. В списке изменений есть поддержка новых умений и типов оружия 1.0, Withering Disintegration, Guard, исправления импорта пассивов и базовых времен атаки. Свежая версия программы не означает, что все сложные циклы новых умений полностью моделируются.

### Источники и закрепленные версии

| Назначение | Источник / версия |
|---|---|
| Полный релиз и дата запуска | [GGG: Full Release — Live Updates](https://pathofexile2.com/en/news/1758) |
| Официальные изменения 1.0 | [GGG: patch notes](https://pathofexile2.com/community/post/683/comment/1494), [изменения Withered](https://pathofexile2.com/community/post/683/comment/1831), [уникальные предметы](https://pathofexile2.com/community/post/683/comment/1569) |
| Расчетный движок | [PoB v0.26.0](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/tag/v0.26.0), [точный commit `3d6df1a6600976d50131baa5698e606f31e51db5`](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/tree/3d6df1a6600976d50131baa5698e606f31e51db5) |
| Официальное дерево и рецепты назначения пассивов | [GGG skilltree export, commit `73854d1d3484e99dac5a4f82f3b6e0ab9ee45c18`](https://github.com/grindinggear/poe2-skilltree-export/tree/73854d1d3484e99dac5a4f82f3b6e0ab9ee45c18) |
| Определения навыков и предметов в модели | [PoB Data на закрепленном commit](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/tree/3d6df1a6600976d50131baa5698e606f31e51db5/src/Data) |

Официальные страницы GGG местами доступны только через поисковую индексацию из-за загрузки JavaScript. Страницы PoE2DB ниже используются как удобное представление данных игры; существенные свойства сверяются с официальными изменениями и закрепленными исходниками PoB. Живой гайд может измениться после даты исследования.

[Новостной трекер](https://guidesofexile.com/poe2/news) перечисляет hotfixes 8 и 9, включая исправления отдельных снарядов и Fragmentation Rounds. Официальная страница [hotfix 9](https://pathofexile2.com/community/post/7232) открывается как JS, ее содержимое независимо не извлечено. Поэтому нельзя приписывать конкретному исправлению статус проверенного официального факта. Для воспроизводимости сохранять точную клиентскую версию из игры и время замера.

## 2. Что в репозитории действительно сравнивается

Выбранный пул содержит ровно пять ID, перечисленных в начале документа. Упоминание семи кандидатов относится к прежним ревизиям. В [v0.9](../lab/results/v0.9/README.md) лучшие строки G3 по урону и лучшие строки по ES-защите были разными конфигурациями. Это историческое ограничение устранено в объединенных комплектах; старые числа по-прежнему нельзя складывать задним числом. Для итогового сравнения v1.1 исходными служат опубликованные boss XML Revision 1.0, а ранние G3-es остаются материалом предварительных экспериментов.

G3 нормализует разрешенные свойства и их уровни. Это техническая категория экипировки, а не доказательство одинаковой стоимости на рынке. Добавленные руны, самоцветы и назначенные пассивы тоже имеют цену: результаты после их установки нельзя автоматически считать сравнением при прежнем бюджете G3.

Четыре внешних профиля v0.8 имеют уровни 83–90, разные вещи и разное число полученных очков восхождения. Они подходят как контрольные примеры для проверки импорта, но не устанавливают уровень топовой меты. У v0.9 появились melee доноры, однако отдельная главная атака также не воспроизводит суммарную ротацию автора.

Контрольная группа текущего аудита использует уровень 90, 110 обычных очков дерева и 8 очков восхождения. Это фиксированный сравнительный бюджет. Максимальное число очков за задания кампании из шести актов независимо по официальному первичному источнику не подтвержден; не называть 110 доказанным максимумом и не утверждать автоматически, что любой импорт с таким счетчиком законен. Нужна также проверка соединенности дерева, распределения очков между наборами оружия и реально полученных наград за задания. Быстрый поиск нашел противоречивые сторонние списки 24/25 и не дал полного официального списка, поэтому их числа не приняты за факт.

В исторических исходных XML для кинжалов есть Blade of Night, Shadow Extraction, Shadow Assault, Shroud и защитные умения с резервированием Spirit. Eclipse, Grim Bargain, Ethereal Knives, Nightmare не входят в исходное ядро. Некоторые поздние эксперименты добавляют их. Исходные XML для мечей используют Charged Slash/Earthrend/Sand Scour/Rending Dash. Следовательно, нужно проверять именно экспорт итогового эксперимента, а не считать, что все известные усиления уже включены в базу.

## 3. Сильные доноры и переносимые части

| Автор / источник | Что полезно для наших пяти | Что нельзя переносить как готовое доказательство |
|---|---|---|
| [CaptainLance9 — Chayula Chaos Dagger](https://mobalytics.gg/poe-2/builds/chaos-dagger-chayula-shade-master), обновлен 14 декабря | Blade of Night → Shroud → Ethereal Knives → Shadow Assault; Eclipse для атак из stealth и повторов shades; отдельный Nightmare burst. Крит, скорость, уровни камней. | Into the Breach + Lucid Dreaming дают специфическое Chayula extra chaos; Archon tornado тоже не принадлежит Lich/Chrono. Автор сохраняет WIP/untested пометку. Viper — ранний этап, актуальный текст заменяет его на Shadow Assault для single target. |
| [SiahZ — Eclipse Assassin](https://mobalytics.gg/poe-2/builds/siahz-s-perma-eclipse-shadow-league-starter), 14 декабря | Проверка цикла Darkness/Glory, длительности shades и реального времени Eclipse. | Слово «perma» в заголовке не является измерением uptime на другой ascendancy. |
| [Waggle — Impale Daggers Infiltrator](https://mobalytics.gg/poe-2/builds/waggle-impale-daggers-infiltrator), 14 декабря | Массовая генерация impales, darkness, работа вблизи босса, баланс crit/AS. | Target: Maligaro’s Workshop — преимущество Infiltrator. Автор еще выбирает базовые вещи/CI; два сильных оружия стоят дорого. |
| [imortilize — Storm Lord Duelist](https://mobalytics.gg/poe-2/builds/imortilize-storm-lord-duelist), 14 декабря | Ready stance → Charged Slash, Earthrend/Buried Blades, Intimidate, Shock and Awe. Измерять комбинацию. | Conduit of the Stormy Seas — Master at Arms. Thunderous Leap требует копье. Гайд описывает ранний эндгейм и еще дорабатывается, перенос добавляет кнопки и иногда второй оружейный набор. |
| [Ronarray — Cyclone / Charged Slash](https://mobalytics.gg/poe-2/builds/cyclone-duelist-build-leveling-starter), 13 декабря | Физическая база оружия, +melee levels, скорость, проверка Charged Slash перед переходом на Cyclone. | Автор уже пишет, что elemental Cyclone недостаточно силен для endgame и предлагает physical T15+. Начальную теорию elemental Cyclone не следует принимать за доказанную мету. |
| [PaintMaster — Melee Chronomancer](https://mobalytics.gg/poe-2/builds/melee-chronomancer) и [Shrine Stacker Lich](https://mobalytics.gg/poe-2/builds/paint-master-shrine-stacker-lich) | Подтверждают существование сильной melee концепции на Sorceress/Witch: длительность усилений, self Temporal Chains, shrine stacking. | Требуют двух Hammer of Faith, Atziri’s Allure/Cospri’s Will/Wanderlust и существенной перестройки. Это отдельная сборка с булавами; shrine buffs пропадают при смене оружия. Сложный старт, часть демонстраций относится к прежней версии. |

### Контрольные сборки заклинателей

[animeprincess Spark / Comet Stormweaver](https://mobalytics.gg/poe-2/builds/animeprincess-stormweaver-sorc-league-starter), обновлен 14 декабря, полезен как ориентир для сравнения с заклинателями. Его двигатель включает Spark, несколько Orb of Storms и автоматический запуск Comet через стихийные состояния. Call of the Brotherhood, Shaper of Storms и дополнительный огненный урон обеспечивают разные состояния; вспомогательные умения используют второй набор оружия. Условное «Spark DPS» без автоматических и длительно действующих составляющих занижает задуманную автором сборку. Сам гайд еще содержит оговорки о доработке триггеров.

[DEADRABB1T ED / Contagion Lich](https://mobalytics.gg/poe-2/profile/deadrabb1t/builds/0-3-ed-contagion-lich-league-starter-level-1-to-endgame) по основной ссылке показывает актуальный 1.0 гайд 14 декабря. Контрольный урон — ED/Contagion/Dark Effigy/Despair с легально поддерживаемыми debuffs. Защитная комбинация Lich переносима на melee; специфический урон заклинаний не переносится. Версии ссылки с параметрами однажды отдавали кеш 0.5.5, поэтому дата в заголовке не заменяет проверку содержимого.

У Phalanx есть свежий [Ice Nova Chronomancer](https://www.youtube.com/watch?v=evKWTr7Ky9o), но числа Arbiter/бюджета из агрегаторов независимо не подтверждены. Поэтому они не используются как измеренный эталон. Поиск нашел производные pobb.in, авторы которых переписывают чужие гайды и сохраняют старое дерево; такие ссылки нельзя выдавать за исходный экспорт автора.

## 4. Механики, которые могут изменить вывод эксперимента

### Обычные поддержки можно повторять между разными умениями

Правило одной копии support на персонажа убрано в 0.3. Поэтому один и тот же обычный support на Blade of Night и Viper Strike не делает сборку незаконной. Остаются ограничения внутри одной группы, особые ограничения Lineage и global persistent reservation supports. Официальная страница [The Third Edict](https://pathofexile2.com/es/edict) подтверждает изменение; текущие исключения также требуют проверки по актуальным данным камней. Не добавлять в валидатор устаревший общий запрет дубликатов.

### Wither теперь относится к damage over time

В 1.0 один Withered дает 5% increased damage over time taken, максимум 10 stacks. Для chaos **hit** нужен Withering Disintegration; он запрещает наносить DoT. Следовательно, Withering Touch сам по себе не дает прежнее увеличение chaos hit. Нельзя одновременно начислять старый hit-множитель и poison/DoT. Даже с keystone необходимо доказать источник и скорость набора stacks. Основание — официальные изменения 1.0, ссылки на которые приведены в таблице источников.

### Rage, Darkness и Valour нельзя максимизировать независимо

Текущая игровая подсказка говорит, что Rage и Darkness конкурируют за доступную емкость: получение одного вытесняет другое, если обоим не хватает места. Частичное совместное существование возможно; утверждение «вообще не совместимы» слишком грубое. Наличие Valour блокирует получение Rage/Darkness. Для dagger ветки сравнивать отдельный Rage-вариант и вариант с устойчивым Darkness/Eclipse, а не назначать каждому максимальную величину.

Источники: [Darkness](https://poe2db.tw/us/Darkness); [Rage](https://poe2db.tw/us/Rage). Это данные игры, опубликованные сторонней базой; проверять с закрепленной версией PoB и подсказкой в клиенте.

### Eclipse не получается постоянным одной галочкой

[Eclipse](https://poe2db.tw/us/Eclipse) требует 100 Glory. Первые 3 секунды дают отсрочку расходования Darkness, затем Darkness расходуется с возрастающей скоростью. Во время действия 80% less Darkness gained. [Grim Bargain](https://poe2db.tw/us/Grim_Bargain) резервирует 60 Spirit и дает 3 Darkness/s при crit recently: во время Eclipse это лишь 0.6/s до прочих модификаторов. Следовательно, Grim Bargain сам по себе не доказывает постоянство эффекта. Нужны запись изменения Darkness, частота критических ударов, генерация impales и фактическое время накопления Glory.

[Nightmare](https://poe2db.tw/us/Nightmare) превращает shades в самостоятельных демонов на 15s. Они больше не копируют навыки персонажа обычным способом. Нельзя одновременно начислять одного и того же shade как обычную копию атаки и как Nightmare demon.

### Charged Slash имеет несколько различных эффектов

У [Charged Slash](https://poe2db.tw/us/Charged_Slash) базовый удар, Readied Spin и projectile различаются конвертацией, скоростью, количеством hits и возможностью shock. Readied Spin и projectile имеют **Cannot Shock**. Shaper of Storms не отменяет прямой запрет. Поэтому цепочка заряда [Shock and Awe](https://poe2db.tw/us/Shock_and_Awe) нуждается в реальном генераторе shock, а не в предположении, что всякий lightning hit дает Glory.

[Living Lightning II](https://poe2db.tw/us/Living_Lightning_II) имеет отдельные attack/spell эффекты, лимит сущностей, cooldown и количество bolts. [Buried Blade](https://poe2db.tw/us/Buried_Blade) имеет лимит 10 и собственные длительности/charging. Главный `TotalDPS` может упасть при добавлении такой поддержки, хотя полный цикл станет сильнее; обратное тоже возможно. Нужно считать выбранные attack effects с их реальными trigger limits, а не складывать одновременно attack и spell ветки.

[Intimidate](https://poe2db.tw/us/Intimidate), дает увеличение входящего урона и снижение исходящего урона врага; warcry имеет время применения, mana, cooldown и длительность. Его uptime тоже не бесплатен.

**Почему Elemental Weakness может дать нулевой прирост.** В трех выбранных мечевых деревьях есть суммарно 50% пробивания сопротивления молнии: 20% стихийного и 30% молниевого. Профиль Pinnacle в [закрепленном ConfigOptions.lua](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/blob/3d6df1a6600976d50131baa5698e606f31e51db5/src/Modules/ConfigOptions.lua) задает 50% исходного сопротивления и 50% less effect of curses. Если проклятие снижает сопротивление, но оставляет его положительным, это пробивание уже приводит результат к нулю и без проклятия, и с ним. Функции `calcResistForType` и `calcPenResist` в [закрепленном CalcOffence.lua](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/blob/3d6df1a6600976d50131baa5698e606f31e51db5/src/Modules/CalcOffence.lua) учитывают общее снижение `ElementalResist` и ограничивают пробивание нулевым минимумом. Поэтому полезен совместный тест проклятия с перераспределением части пробивания, а также проверка других сопротивлений цели. При снятии Electric Amplification нужно учесть потерю не только 18% пробивания, но и 6% elemental damage as extra lightning; отдельное добавление проклятия не оценивает эту замену дерева.

## 5. Конкретный перенос защиты на MM-07B и MM-01B

Связка **Soulless Form + Eternal Life + Atziri’s Disdain + Heavy Buffer** уже используется в авторском Lich гайде и поддержана pinned PoB кодом.

- [Atziri’s Disdain](https://poe2db.tw/us/Atziris_Disdain): текущая обычная версия дает 10–15% maximum life as extra maximum ES и 10% bypass ES. Старые 25–30% life-as-ES и 20–25% bypass брать нельзя.
- [Heavy Buffer](https://poe2db.tw/us/Heavy_Buffer), node `27491`: 40% increased maximum ES, 5% bypass ES. Цена пути или актуальный способ назначения должна учитываться; это не бесплатная строка custom modifier.
- [Lich](https://poe2db.tw/us/Lich): Soulless Form добавляет 10% bypass; [Eternal Life](https://poe2db.tw/us/Eternal_Life) не дает меняться жизни при наличии ES. Life cost умения при этом не превращаются в бесплатные.

В [закрепленном CalcDefence.lua](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/blob/3d6df1a6600976d50131baa5698e606f31e51db5/src/Modules/CalcDefence.lua) код EternalLife предотвращает bypass только в части удара, которую покрывает оставшийся ES. Остаток летального удара может пройти в жизнь. При одинаковом ES изменение bypass с 10% на 25% увеличивает защищаемую ES часть hit pool в `.9/.75 = 1.2` раза. Это **не** означает автоматически +20% к полному max hit: редкий шлем теряет свойства, tree имеет цену, тип входящего урона и остаточная life часть имеют значение.

Первый эксперимент должен заменить настоящий helmet, сохранить легальные resist/attribute caps и вывести отдельно phys/elemental/chaos max hit, ES recovery и DPS.

### Возможность leech для melee с ES

Обычные [Essentia Sanguis](https://poe2db.tw/us/Essentia_Sanguis) конвертируют Life Leech в ES Leech. Но сами не добавляют процент leech. Нужен реальный источник и урон, на котором он основан, с учетом физического остатка после conversion и сопротивления leech босса. Проверять `EnergyShieldLeechRateTotal`, а не только наличие строки на перчатках.

[Закрепленный gloves.lua](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/blob/3d6df1a6600976d50131baa5698e606f31e51db5/src/Data/Uniques/gloves.lua) содержит обычный вариант: 50–70% inc evasion/ES, добавленный lightning attack damage 1–30…50, 15–25 INT, 25–35 lightning resistance и conversion leech. На одной странице базы видны и другие варианты; строки mana leech→ES, CDR и maxres нельзя склеивать с обычной версией. Это эксперимент восстановления в обмен на rare gloves DPS/resists, не уже установленное улучшение.

## 6. Приоритеты по пяти сборкам

| Билд | Ближайший содержательный эксперимент | Что считать условием успеха |
|---|---|---|
| MM-07B Stormlich dual | На объединенном комплекте v1.1 проверить Atziri/Heavy Buffer отдельной заменой и измерить полный цикл Charged Slash. | Одновременно доступны damage, защита и Unholy Might; mana не пересекает условие его отключения во время боя. |
| MM-01B Shadowblade Lich | Сравнить Viper-only с Shadow Assault + shades/Eclipse; убрать конфликтующие assumptions Rage/Darkness; проверять Withering Disintegration как отдельную hit-only ветку. | Наблюдаемый Eclipse uptime/число shade hits; легальные 60 Spirit под Grim Bargain; сохраняется достаточная recovery. |
| MM-03B Chronomancer dual | Посчитать ready / Charged Slash / buried-blade последовательность, стоимость utility и реальное время между bursted периодами. | Рост урона за полный цикл, а не только краткий максимум с несколькими временными buffs. |
| MM-02A Phantom Chronomancer | Dagger shade/ambush цикл с учетом Shroud cooldown и mana; отдельно budget Viper вариант. | Урон переживает движение и downtime, рабочая генерация Darkness/Glory, приемлемая нагрузка на управление. |
| MM-06B Stormweaver dual | Разделить base hit, Readied Spin, projectile; проверить генератор shock и Shock and Awe; затем Living Lightning/Buried Blade contribution. | Не начисляется shock от Cannot Shock частей; дополнительный damage превышает стоимость setup/cooldown/mana. |

Результаты испытаний рун, самоцветов, назначения пассивов и повторного импорта приведены в основном отчете v1.1. Объединенные комплекты уже служат исходной точкой. Следующие предметные эксперименты следует сравнивать именно с ними, сохраняя одновременно урон, защиту и устойчивость ресурсов.

## 7. Что нужно для честного утверждения «сопоставимо с метой»

Сохранить оригинальный авторский export или snapshot poe.ninja, дату, hash, версию PoB, выбранный skill/variant и происхождение каждой настройки. Дать одинаковые уровень/очки/quest rewards и бюджет, причем стоимость фиксировать в одной лиге и на одну дату. Не менять ascendancy донора и не выдавать переносимые support gems за перенос его эксклюзивных возможностей.

Нужны минимум раздельные показатели: короткий burst, sustained single target, время убийства одного босса с фазами, скорость одинакового маршрута карты, смерти и recovery после последовательности попаданий. Записывать время setup, использование flask, число кнопок и время обязательного стояния в melee. Полный damage складывается только из эффектов, которые действительно могут существовать одновременно при заданной скорости действий и лимитах.

PoB расчет на локальном железе подтверждает воспроизводимость модели. Он сам по себе не подтверждает попадания projectile в босса, фактическое управление, FPS/frametime или время карты. Для таких утверждений нужен клиентский gameplay замер. До этого корректный итог — список прошедших модельный отбор кандидатов и оставшихся допущений, а не обещание паритета топовой мете.

## 8. Ограничения исследования

Не получены в этой работе: новый авторский XML/PoB-export для перечисленных текущих гайдов; прямое извлечение текста hotfix9; gameplay нашего героя; доказательство рыночной стоимости G3. Эти пробелы нельзя заменять догадками.

## 9. Приоритетные кольца и уникальные предметы

Порядок ниже — порядок проверки гипотез, а не утверждение о рыночной цене или уже доказанном превосходстве. Перед покупкой требуется сравнить полный экспорт после замены вещей: rares закрывают attributes, life, mana, attack damage и resistances.

| Приоритет | Предмет / кому | Почему проверять | Главная цена или ограничение |
|---|---|---|---|
| 1, целевой дорогой эксперимент | **Original Sin**, прежде всего MM-07B и MM-01B | В 1.0 преобразует elemental damage в chaos и обнуляет chaos resistance врагов в Presence. Может существенно изменить sword Lich и chaos hit ветку. | Нужен свежий вариант предмета; теряется rare ring. Проверять последствия для elemental scaling/supports/ailments. Fixed zero нельзя складывать с отрицательным resistance от Despair. **Текущая модель PoB неполна — см. ниже.** |
| 1, устойчивость | **Dream Fragments**, все с дефицитом mana, особенно Chrono | Текущие 10–15% increased max mana, 30–50% mana regeneration и immunity chill/freeze. | Не дает обычный offensive rare ring. На Lich рост max mana также увеличивает абсолютный drain от Necromantic Conduit; итоговый balance нужно измерить. |
| 1, защита Lich | **Atziri’s Disdain + Heavy Buffer** | Совмещают дополнительные ES и bypass с Eternal Life; понятная проверяемая модель. | Снять реальный rare helmet и оплатить доступ к node; не прибавлять строки бесплатно. |
| 2, curse/utility и mana | **Veilpiercer**, MM-01B и другие curse варианты | 60–100 mana, 15–25 INT, 20–40% increased hit damage в Presence, curse spread и источник Dark Whispers без требования убийств. | Increased damage аддитивен другим increases. Нет привычного набора life/elemental res; полезность Whispers нужно проверить полным циклом. |
| 2, предел DPS | **Ming’s Heart**, Lich/hit chaos варианты | 30–40% damage as extra chaos на обычном текущем предмете. | 20% reduced max life и 30% reduced global armour/evasion/ES. Это reduced, а не less: нельзя просто умножить конечный ES на 0.7. Уже имеющийся extra chaos уменьшает относительную выгоду. |
| 2, диагностика sustain | **Thief’s Torment**, быстрые multi-hit attack варианты | 15 mana gain on enemy hit позволяет проверить, насколько реальный дефицит закрывается попаданиями. | Запрещает второе кольцо. Для компенсации дефицита D mana/s надо не менее D/15 подтвержденных попаданий в секунду до учета regen. Life on hit не является leech и не конвертируется Essentia Sanguis в ES recovery. |
| 2, recovery | **Essentia Sanguis**, ES melee варианты | Конверсия life leech в ES leech. | Нужен отдельный источник leech; остающийся физический урон после conversion может быть мал. Не путать разные версии предмета. |
| 3, полноценная перестройка | [Doryani’s Prototype](https://poe2db.tw/us/Doryanis_Prototype) / [Hand of Wisdom and Action](https://poe2db.tw/us/Hand_of_Wisdom_and_Action) / shrine stacker | Потенциально сильные отдельные архитектуры через enemy resistance, attributes или длительные buffs. | Doryani требует решить собственную lightning defence; HowA — большого INT/DEX бюджета; shrine stacker меняет выбранное оружие. Приоритет ниже дальнейшей проверки уже объединенных пяти комплектов: это отдельные перестройки, требующие нового бюджета и валидации. |

Источники новых колец: [Original Sin](https://poe2db.tw/us/Original_Sin); [официальный 1.0 rebalance](https://pathofexile2.com/community/post/683/comment/1569); [Dream Fragments](https://poe2db.tw/us/Dream_Fragments); [Veilpiercer](https://poe2db.tw/us/Veilpiercer); [Ming’s Heart](https://poe2db.tw/us/Mings_Heart), свойства также сверены с закрепленным `ring.lua`; [Thief’s Torment](https://poe2db.tw/us/Thiefs_Torment).

### Original Sin: два независимых дефекта поддержки в закрепленной версии PoB

1. [Закрепленный ring.lua](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/blob/3d6df1a6600976d50131baa5698e606f31e51db5/src/Data/Uniques/ring.lua) содержит conversion и собственный chaos resistance, но **не содержит** новую строку про enemy Presence. Стандартный unique import недооценит новое свойство.
2. При аудите [закрепленного ModCache.lua](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/blob/3d6df1a6600976d50131baa5698e606f31e51db5/src/Data/ModCache.lua) установлено: он разбирает точную новую фразу как **собственный** `ChaosResist OVERRIDE 0` с неразобранным хвостом `of Enemies in your Presence`. Просто добавить эту строку в item text нельзя: strict parser должен отклонить ее, а не молча принять неправильное действие.

В [закрепленном ModParser.lua](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/blob/3d6df1a6600976d50131baa5698e606f31e51db5/src/Modules/ModParser.lua) есть старый поддержанный шаблон `nearby enemies' chaos resistance is (%d+)`, который создает EnemyModifier override. Допустим только отдельный явно обозначенный sensitivity scenario: actual enemy chaos resistance = 0, герой находится в Presence, дополнительное снижение chaos resistance отключено. Это не готовый верифицированный baseline и не повод скрытно менять pinned исходники. При выходе за Presence эффект должен исчезать. Свойство официально добавлено именно новым предметам; существующие предметы не изменились.

## 10. Компактный ручной протокол для всех пяти билдов

Это план ручной клиентской проверки. Такие игровые прогоны в рамках исследования не выполнены; запуск PoB не заменяет их.

1. **Зафиксировать комплект.** Один экспорт на вариант со всем экипированным снаряжением, skill groups, tree, quest bonuses и config. Одинаковый уровень, тот же patch, одинаковые Atlas modifiers, server/gateway, настройки графики и ограничение FPS. Записать бюджет по одному моменту времени. Сопоставлять как минимум caster donor и melee donor с тем же критерием бюджета.
2. **Один T15 сценарий.** Выбрать одну карту/tileset и ее фиксированного босса; normal waystones без модификаторов, одинаковое внешнее влияние Atlas. Делать по три прохода на каждый билд. Если mods или внешние эффекты различаются, записать их и не объединять такие попытки в одну строку. Повторный запуск карты не гарантирует одинаковый seed; трех попыток достаточно для предварительного отбора, а не для точного рейтинга.
3. **Босс с холодного старта.** Одинаковая дистанция, полные Life/ES/mana, нет заранее набранных Glory/Darkness/Rage и временных эффектов. Начало таймера — первое разрешенное действие, включая curse/warcry/setup; конец — смерть босса. Записать полное время и время, когда босс реально уязвим. Три убийства на вариант, медиана и диапазон. Отдельно можно измерить подготовленный burst, но не подменять им cold-start результат.
4. **Трасса ресурсов и buffs.** На видеозаписи отметить minimum mana/ES, секунды без mana для основного skill, Eclipse/Shock and Awe uptime, количество обычных shades и Nightmare, моменты потери Unholy Might. Для daggers явно фиксировать наличие Rage/Valour; для swords — какая атака действительно генерирует shocks. Проверить, работают ли cursing и Presence при реальном движении.
5. **Прохождение и управление.** Записать время от входа до босса, смерти, flask uses, необходимость останавливаться для setup и число регулярно нажимаемых кнопок. Одинаковый loot filter и одинаковое правило подбора предметов. Первичный критерий улучшения: выигрыш single target не сопровождается неприемлемым провалом clear/выживания/управления.
6. **Локальное железо.** Сохранять average FPS вместе с 1% low или frametime distribution на том же маршруте. Падение кадров при shades/projectiles может объяснять ухудшение реального результата при росте PoB. Фиксировать параметры записи, чтобы overhead был одинаковым. Сам headless PoB оценивает расчетную модель и CPU throughput, а не игровую производительность GPU.

Минимальная строка результата: `build, export_hash, client_patch, PoB_commit, budget_snapshot, map/boss, modifiers, run, start_state, full_TTK, vulnerable_TTK, map_time, deaths, min_mana, mana_stall_seconds, min_ES, main_buff_uptime, fps_p1, notes`. Сначала пройти эту небольшую матрицу; повторять больше только если разброс меняет выбор между кандидатами.

## 11. Словарь показателей

| Термин | Что означает в этом исследовании |
|---|---|
| Hit DPS | Расчетный урон выбранного эффекта от попаданий. Он может не включать снаряды, тени и другие отдельные эффекты. |
| Полный цикл | Все совместимые действия, их время подготовки, задержки повторного использования и реально работающие дополнительные эффекты. |
| Burst | Краткий период максимального урона с подготовленными ресурсами или временными усилениями. |
| Sustained damage | Урон, который сборка поддерживает на протяжении всего выбранного интервала, включая подготовку и простои. |
| Uptime | Доля времени, когда эффект действительно действует. |
| Max hit | Максимальный расчетный одиночный удар заданного типа, переживаемый в заданном состоянии. Это не скорость восстановления после серии ударов. |
| ES / bypass | Энергетический щит / часть урона, проходящая мимо него. Взаимодействие с Eternal Life требует отдельного расчета. |
| Increased / reduced | Суммируемые модификаторы соответствующей категории. Они не равны отдельным множителям more / less. |
| TTK | Время убийства цели. Полное время и время уязвимости босса учитываются отдельно. |
| Экспериментальная гипотеза | Предложенная проверка, результат которой еще не принят в итоговую сборку. |
