# Ревизия 0.9 — перенос механик мили-билдов в Lich, Chronomancer и Stormweaver

14.12.2026. Сохранены все семь кандидатов из 0.6–0.8. Не заменяем их чистыми кастерами. Нативный PoB v0.26.0 (3d6df1a6600976d50131baa5698e606f31e51db5), Pinnacle 82, дистанция 20, базовые конфигурации без принудительных боевых окон. Исследовано 374 строки transfer, 47 adapt, 53 payoff (всего 474 сценария, не обязательно уникальных конфигураций); 5 внешних персонажей, 58 строк их навыков/подэффектов. В завершенных отчетах нет ошибок прогона. Условия с valid=false не считаются принятыми улучшениями. Сохранено 44 экспериментальных XML и 6 исходных донорских XML, включая отклоненный импорт без Charged Slash.

## Основной результат

| ID | Исходный | Новые поддержки, то же оружие | Лучшее прошедшее G3 | Баланс маны G3/с | Physical max hit ES G3, отдельно |
|---|---:|---:|---:|---:|---:|
| MM-01B Shadowblade Lich |15195|15537|43148 (Viper Strike)|285.9|6614|
| MM-02A Phantom Chrono |9741|10260|21752 (Viper Strike)|88.4|8516|
| MM-03A Chrono 2H |18648|22671|35075|127.4|8516|
| MM-03B Chrono dual |22443|27589|40497|71.3|8696|
| MM-06B Stormweaver dual |29034|35659|57569|44.5|6811|
| MM-07A Stormlich 2H |23101|27322|40165|345.3|6474|
| MM-07B Stormlich dual |34799|41285|66990|143.5|6552|

DPS — TotalDPS основного атакующего эффекта, не Full DPS комбинации. База кинжалов — Blade of Night; столбец G3 для кинжалов — альтернативная атака Viper Strike. Новые защиты посчитаны с прежним оружием и обновленными поддержками, не одновременно с G3 DPS. G3 — обычные легальные аффиксы с более высокими пределами и качеством 20%, а не одинаковая цена на торговой площадке. Проверка: требования атрибутов, резерва, сопротивлений, hit chance >=99%, запас маны >=20/с (regen минус расход, без leech); не все внешние доноры удовлетворяют этим критериям. Глобальный максимум не доказан.

## Перенос

* Lightning Attunement + Close Combat II + Efficiency II + Elemental Armament II + Rapid Attacks II для Chrono swords и Stormweaver; для Stormlich — Lightning Mastery вместо Efficiency II. Clarity I на Ghost Dance. Это новые matched профили. Blade of Night: MM-01B Chaos Attunement/Close Combat II/Heft/Rapid Attacks II/Rage III; MM-02A Chaos Attunement/Close Combat II/Efficiency II/Lightning Attunement/Supercritical. Качество 20% Blade of Night дает 17648/12328.
* Viper Strike с Chaos Attunement, Close Combat II, Efficiency II, Heft, Rapid Attacks II на прежнем оружии: 24170/19703 DPS, +310.7/+37.6 маны/с. PoisonDPS есть отдельным полем (5460/4585); не складывать с остальными полями без проверки семантики и uptime. Blade of Night, Shadow Assault, тени и Eclipse остаются альтернативными ролями; Viper не автоматически добавляется к общему DPS и не объявлен окончательной ротацией. Верхний вариант Phantom 35713/+12.2 не проходит порог 20; Chrono dual 58692/-12.5 также отклонен.
* Rage 30, Intimidate, War Banner проверены как отдельные условные состояния. На Stormlich dual с прежним оружием 53929, 45413, 51818 соответственно. Ни один эффект не считается постоянным. Rage II в Rending Dash/Shadow Assault; необходимо генерировать попаданиями. War Banner, Herald of Thunder и другие 30 Spirit навыки заменяют Time of Need, а не бесплатно добавляются. Herald — зачистка, не DPS одиночного босса без необходимых убийств.
* Galvanising Blades II (0/3/5 blades) не изменил нативный DPS: считать неподтвержденным. Stoicism + Living Lightning точной связки донора уступает по прямому DPS; триггеры не включены в этот вывод. Cyclone без усиленной стойки слабее, Eviscerate интересен для отдельного теста. Impale extraction, Ethereal Knives spectral impales, Nightmare, реальный цикл Eclipse и триггеры требуют отдельного учета. Не суммировать разные labels как одновременные попадания.
* Withering Disintegration: в 1.0 обычный Wither усиливает DoT, keystone распространяет его на Chaos hit и запрещает собственный DoT. При 10 стаках MM-01B 19702, MM-02A 11862: семь очков, жертва полезных пассивов и потеря запаса маны (15.38/11.89), оба отклонены. MM-07B два очка, 40353 без стаков /42373 при 10 стаках, против 41285 baseline; не оправдано для основной версии без проверки uptime. Withering Presence + Withering Touch на вспомогательной атаке, аура вместо Time of Need. Не использовать с расчетом на poison.
* Экипировка с чистым ES: 4 слота, качество 20%, жизнь/резисты, без специальных аффиксов. У Chrono 2H/dual на cap70 уже max hit 8301/8481, ES 3094. У всех кандидатов G3 ES действителен. Hybrid G3 дает больше EHP у большинства профилей; выбирать с учетом уклонения, recharge и фактического боя. У Chrono PhysicalMaximumHitTaken — непосредственная часть удара в модели, не доказательство переживания отложенного урона; нужна проверка без Temporal Rift. До и после — независимые конфигурации, не складывать улучшения.

## Сравнение с 0.8

ED Lich (84) — 21792 DoT без условий, 51495 с Despair и 10 Wither; max phys hit 8799, chaos res 0. Новый Stormlich dual G3 66990 прямого DPS дает арифметические 53592 при 80% времени атаки и 40194 при 60%, без вспомогательных эффектов. Для паритета с 51495 нужен uptime 76.9%. Не сравнение полного цикла: ED продолжает наносить урон в движении, может применять Contagion и Dark Effigy. Firestorm Stormweaver условно около 100.7k, не засчитывать постоянным. Равный торговый бюджет, фактическое время убийства босса, наложение баффов, карты и контроллер еще не проверены. Цель следующего теста — объединить прошедшие оборону, оружие и поддержки в одной сборке, затем сравнить фиксированный боевой цикл.

## Источники и внешние персонажи

Оригинальные публичные коды/ссылки в архиве DONOR-*.txt/.source/.xml, метрики в donors.csv и donor-actions.csv. Chronomancer ERATCHIA_STORMY, ChronoMayday; Chre Acolyte of Chayula, YzCyclone/Openwideforme Master at Arms. Нормализация исходных конфигураций к Pinnacle82 не уравнивает цену, уровень, дерево, активные weapon sets и доступность всех условий. Chre не проходит требования интеллекта (99 против 115) в импортированной нормализованной конфигурации; не считать полностью валидным контрольным билдом. Импорт DONOR-DUELIST исключен из расчета: actual Rend, не Charged Slash. Публичная выборка реальных профилей не является рейтингом всех мили-билдов.

- https://mobalytics.gg/poe-2/builds/melee-chronomancer
- https://mobalytics.gg/poe-2/builds/paint-master-shrine-stacker-lich
- https://mobalytics.gg/poe-2/builds/imortilize-storm-lord-duelist
- https://mobalytics.gg/poe-2/builds/cyclone-duelist-build-leveling-starter
- https://mobalytics.gg/poe-2/builds/chaos-dagger-chayula-shade-master
- https://mobalytics.gg/poe-2/builds/waggle-impale-daggers-infiltrator
- https://mobalytics.gg/poe-2/builds/siahz-s-perma-eclipse-shadow-league-starter

## Воспроизведение и файлы

Проверенный стенд: см. lab/README.md. native-results.zip содержит 85 файлов, включая исходные JSON, логи, исходные и экспериментальные XML, fixtures и источники. summary.csv, transfer.csv, adapt.csv, payoff.csv, donors.csv, donor-actions.csv — числовые таблицы. pob-codes.json — 44 экспериментальных кода, XML roundtrip проверен, GUI и импорт в клиент не проверены. Нативные расчеты выполняются задачами melee-transfer-v09, melee-adapt-v09, melee-payoff-v09, melee-donors-v09 через lab/run.sh. Transfer должен завершиться до adapt/payoff. Использовать зафиксированные fixtures из архива; по группам LAB_VARIANTS из имен отчетов. lab/pack-v09.py собирает результаты. 0.4/0.5 исходные XML и список семи активных кандидатов не менялись.
