"""Russian planner labels. XML, import codes, identifiers and technical fields stay intact.

The bilingual dictionary uses the Russian PoE2DB skill, item and passive pages.
Generic stat descriptions and guide prose use Russian paraphrases.
"""
from functools import lru_cache
import json
from pathlib import Path
import re

TERMS = json.loads(Path(__file__).with_name("ru-v13.json").read_text(encoding="utf-8"))
PROSE = {
    "с DPS другого": "с уроном другого", "Переход из M75": "Переход с первых карт (ур. 75)",
    "Stormlich по": "Грозовому личу по", "защитного Stormlich": "защитного Грозового лича",
    "выживаемости Chronomancer": "выживаемости хрономанта",
    "у Sorceress": "у волшебницы", "у Witch": "у ведьмы",
    "без Lich-механики": "без механики лича", "ресурс Lich": "запас маны лича",
    "Witch-точке A1": "первом акте у ведьмы", "В новой A1-точке": "В первом акте",
    "A1→A2": "из первого акта во второй", "всех четырёх сопротивлений": "всех четырёх сопротивлений",
    "После Expedition": "После экспедиции", "до Expedition": "до экспедиции",
    "До Expedition": "До экспедиции", "Перед Expedition": "Перед экспедицией",
    "без Expedition": "без экспедиции", "без бонусов Expedition": "без бонусов экспедиции",
    "бонусов Grand Expedition": "бонусов Великой экспедиции", "бонуса Grand Expedition": "бонуса Великой экспедиции",
    "boons": "наград", "с uncut rank": "с необработанного камня ранга",
    "С uncut rank": "С необработанного камня ранга", "с rank": "с ранга",
    "после rank": "после получения камня ранга", "rank": "ранг", "Hotfix": "Исправление",
    "Основной DPS": "Урон основной атаки в секунду", "полный TTK": "время убийства",
    "Полный TTK ещё не измерен": "Время убийства пока не измерено",
    "по TTK": "по времени убийства", "TTK": "время убийства",
    "основному DPS": "урону основной атаки в секунду", "основного DPS": "урона основной атаки в секунду",
    "Макс. Max Hit": "Предел удара", "физическому Max Hit": "максимальному выдерживаемому физическому удару",
    "физический Max Hit": "максимальный выдерживаемый физический удар", "Max Hit": "максимальный выдерживаемый удар",
    "10 810 ES": "10 810 ед. щита", "обходе ES": "обходе щита", "обход ES": "обход щита",
    "большой ES": "большой запас щита", "Rare ES helmet": "Редкий шлем с энергетическим щитом",
    "Rare ES/жизнь-комплект": "Редкие вещи с щитом и здоровьем",
    "Rare ES-комплект": "Редкие вещи с энергетическим щитом",
    "Собственные ES-вещи recovery-профиля": "Предметы защитного комплекта с энергетическим щитом",
    "вместе с ES": "вместе с щитом", "ES": "энергетический щит", "DPS": "урон/с",
    "hit в": "шанса попадания в", "закрыть hit": "довести шанс попадания до максимума",
    "hit": "шанс попадания", "charm charges": "заряды оберегов",
    "global Armour/Evasion/ES": "повышения брони, уклонения и энергетического щита",
    "global defences": "общая защита", "increased Mana Regeneration": "ускорения регенерации маны",
    "mana regeneration": "регенерации маны", "regen": "регенерация", "без помощи leech": "без похищения маны",
    "после utility": "после вспомогательных умений", "без utility": "без вспомогательных умений",
    "utility, leech": "вспомогательные умения, похищение маны", "leech и": "похищения маны и",
    "utility": "вспомогательные умения", "leech": "похищение маны", "uptime": "время действия",
    "life-flask recovery": "восстановление здоровья флаконом", "crit multiplier": "множитель критического урона",
    "dagger/ES узлы": "узлы на кинжалы и энергетический щит", "jewels/ES/resource-пассивы": "узлы на самоцветы, щит и ресурсы",
    "jewels": "самоцветы", "jewel socket": "гнездо для самоцвета",
    "physical/chaos": "физический урон и урон хаосом", "damage": "урона", "spam": "частое применение",
    "rare swords": "редкие мечи", "rare-комплект": "комплект редких вещей", "rare": "редкий",
    "elemental resists": "сопротивления стихиям", "resists": "сопротивления", "Fire/Cold/Lightning": "огонь, холод и молния",
    "довести Chaos": "довести сопротивление хаосу", "Chaos/Close Combat": "Власть хаоса и Бой вплотную",
    "Chaos": "хаос", "Str/Dex/Int": "сила, ловкость и интеллект", "Str/Dex": "сила и ловкость",
    "Int": "интеллект", "Darkness/Nightguard": "тьмы", "за Glory": "за славой",
    "когда накоплена Glory": "когда накоплена слава", "при реальном Glory": "когда хватает славы",
    "по накопленной Glory": "когда накопится слава", "при фактически накопленной Glory": "когда накопится слава",
    "при доступном Glory": "когда хватает славы", "по фактической Glory": "когда накопится слава",
    "готовности Glory": "готовности славы", "доступности Glory": "готовности славы", "от Glory": "от славы",
    "шока, Glory": "шока, славы", "выше Low Mana": "выше порога малой маны", "при Low Mana": "при малом запасе маны",
    "свободных Spirit": "ед. свободного духа", "хватает Spirit": "хватает духа",
    "проверки Spirit": "проверки запаса духа", "его Spirit": "его запасом духа",
    "HoWA": "Длань мудрости и деяния", "Rift": "Временной разрыв", "Conduit": "Проводящий клинок",
    "Whispers": "Шёпот проклятых", "Ethereal Knives доступен": "Бесплотные ножи доступны",
    "Convalescence отключена": "«Оздоровление» отключено", "Convalescence выключен": "«Оздоровление» выключено",
    "Convalescence пока выключен": "«Оздоровление» пока выключено", "от отключённой Convalescence": "от отключённого «Оздоровления»",
    "Войти Rending Dash": "Начать бой с «Разрывающего рывка»", "времени отдавать Charged Slash": "времени отводить на «Заряженный разрез»",
    "возможность уклониться от опасной атаки": "возможность уклониться от опасной атаки",
    "Recovery100": "Защитный вариант 100-го уровня", "recovery100": "защитный вариант 100-го уровня",
    "recovery-campaign100": "защитный вариант 100-го уровня без бонусов",
    "recovery-комплект": "защитный комплект", "recovery XML": "XML защитного варианта",
    "Recovery-навыки": "Умения восстановления", "recovery-дерево": "дерево защитного варианта",
    "Нужен recovery": "Нужен защитный комплект", "Recovery": "Защитный комплект", "recovery": "защитный комплект",
    "к offensive DPS": "к урону атакующего варианта", "offensive100": "вариант на урон 100-го уровня",
    "offensive": "атакующий", "defensive": "защитный",
    "aura100 XML": "XML варианта с аурой на уровне 100", "aura100-профиль": "комплект с аурой 100-го уровня",
    "aura100": "вариант с аурой 100-го уровня", "в compact100": "в коротком варианте 100-го уровня",
    "compact100-комплект": "короткий комплект 100-го уровня", "compact100": "короткий вариант 100-го уровня",
    "в ideal100": "в основном варианте 100-го уровня", "по ideal100": "по основному варианту 100-го уровня",
    "поверх базового ideal100": "поверх основного комплекта 100-го уровня",
    "ideal100 набор": "комплект 100-го уровня", "ideal100": "основной вариант 100-го уровня",
    "campaign100": "вариант без бонусов 100-го уровня", "к practical90": "к комплекту 90-го уровня",
    "На practical90 и compact100": "В комплекте 90-го уровня и коротком варианте 100-го уровня",
    "На practical90": "В комплекте 90-го уровня", "Точные practical90 supports": "Поддержки комплекта 90-го уровня",
    "Поддержки/уровни practical90": "Поддержки и уровни комплекта 90-го уровня", "practical90": "комплект 90-го уровня",
}
for term, label in TERMS.items():
    if term.endswith(" I") or term.endswith(" II"):
        PROSE.setdefault(term.rsplit(' ', 1)[0], label.rsplit(' ', 1)[0])

# Reuse one description for different numerical rolls. Retain every rolled value.
STATS = {
    "+# metres to Melee Strike Range with Daggers": "+# м к дистанции удара ближнего боя кинжалами",
    "+# to Shade Limit": "+# к максимуму теней",
    "#% more Maximum Lightning Damage": "На #% больше максимального урона от молнии",
    "#% of Damage taken bypasses Energy Shield": "#% получаемого урона обходит энергетический щит",
    "#% reduced maximum Mana": "Снижение максимума маны на #%",
    "#% of Damage is taken from Mana before Life": "#% урона сначала вычитается из маны, затем из здоровья",
    "#% chance for Damage of Enemies Hitting you to be Unlucky": "Шанс #% на неудачное значение урона от удара врага",
    "#% less Magnitude of Shock you inflict": "На #% меньше величина накладываемого шока",
    "#% reduced effect of Curses on you": "Снижение эффекта проклятий на вас на #%",
    "#% reduced effect of Shock on you": "Снижение эффекта шока на вас на #%",
    "# seconds after being Damaged by an Enemy Hit, take Damage equal to #% of that Hit's Damage": "Через # с после получения урона от удара врага вы получаете ещё #% урона этого удара",
    "#% chance to Wither on Hit for # seconds with Ambushing Dagger Skills": "Шанс #% наложить истощение на # с при попадании умением кинжалов из засады",
    "Add #% of maximum Energy Shield to your Ailment Threshold": "#% максимума энергетического щита добавляется к порогу наложения состояний",
    "Add #% of maximum Energy Shield to your Stun Threshold": "#% максимума энергетического щита добавляется к порогу оглушения",
    "All Damage from Hits Contributes to Shock Chance": "Весь урон от попаданий учитывается в шансе наложить шок",
    "Buffs on you expire #% slower": "Положительные эффекты на вас истекают на #% медленнее",
    "Collect all Remnants in your Presence when Stealth breaks": "При выходе из скрытности подбираются все сгустки в вашем присутствии",
    "Damage Penetrates #% Lightning Resistance": "Пробивает #% сопротивления молнии",
    "Damage Penetrates #% of Enemy Elemental Resistances": "Пробивает #% сопротивлений врага стихиям",
    "Debuffs you inflict have #% increased Slow Magnitude": "Увеличение величины замедления от ваших отрицательных эффектов на #%",
    "Enemies in your Presence are Slowed by #%": "Враги в вашем присутствии замедлены на #%",
    "Enemies within # metres of your Shades are Haunted": "Враги в пределах # м от ваших теней подвергаются преследованию",
    "Gain #% of Physical Damage as extra Chaos Damage": "#% физического урона добавляется в виде урона хаосом",
    "Gain #% of Damage as Extra Lightning Damage": "#% урона добавляется в виде урона от молнии",
    "Gain #% of Damage as Extra Physical Damage": "#% урона добавляется в виде физического урона",
    "Gain #% of Elemental Damage as Extra Lightning Damage": "#% урона от стихий добавляется в виде урона от молнии",
    "Gain Accuracy Rating equal to your Intelligence": "Дополнительная меткость равна интеллекту",
    "Grants Sands of Time": "Дарует «Пески времени»",
    "Grants Skill: Temporal Rift": "Дарует умение «Временной разрыв»",
    "Lose #% of maximum Mana per Second": "Потеря #% максимума маны в секунду",
    "Minions deal #% increased Damage": "Увеличение урона приспешников на #%",
    "No inherent Mana Regeneration": "Нет врождённой регенерации маны",
    "Recover #% of maximum Life on Kill": "Восстановление #% максимума здоровья при убийстве",
    "Regenerate Mana equal to #% of maximum Life per second": "Каждую секунду восстанавливается мана в размере #% максимума здоровья",
    "Remnants you create have #% increased effect": "Увеличение эффекта создаваемых сгустков на #%",
    "Shades have #% increased maximum Life": "Увеличение максимума здоровья теней на #%",
    "Take #% less Damage": "На #% меньше получаемого урона",
    "Targets can be affected by two of your Shocks at the same time": "На цель могут одновременно действовать два ваших шока",
    "While you are not on Low Mana, you and Allies in your Presence have Unholy Might": "Пока запас маны не мал, у вас и союзников в вашем присутствии есть Нечестивое могущество",
    "You have Arcane Surge": "На вас действует Колдовской выброс",
    "Your Life cannot change while you have Energy Shield": "Пока есть энергетический щит, здоровье не может измениться",
    "#% of Recovery applied Instantly": "#% восстановления применяется мгновенно",
    "Adds # to # Lightning Damage to Attacks per # Intelligence": "Добавляет от # до # урона от молнии к атакам за каждые # интеллекта",
    "Adds # to # Lightning damage to Attacks": "Добавляет от # до # урона от молнии к атакам",
    "Adds # to # Physical Damage": "Добавляет от # до # физического урона",
    "Adds # to # Physical Damage to Attacks": "Добавляет от # до # физического урона к атакам",
    "Ambushing Hits with this Weapon inflict Corrupted Blood on Hit equal to #% of Damage dealt": "Попадания этим оружием из засады накладывают осквернённую кровь в размере #% нанесённого урона",
    "#% chance to gain an additional random Charge when you gain a Charge": "Шанс #% получить ещё один случайный заряд при получении заряда",
    "+# Maximum Life per Level": "+# к максимуму здоровья за уровень",
    "Damage of Ambushing Hits with this weapon is Lucky": "Урон ударов этим оружием из засады удачлив",
    "Extracts an additional Impale on Hit": "При попадании извлекается дополнительный прокол",
    "Gain # Tailwind when you enter Stealth": "При входе в скрытность даёт # эффекта «Попутный ветер»",
    "Gain #% of Damage as Extra Chaos Damage": "#% урона добавляется в виде урона хаосом",
    "Gain #% of Damage as Extra Damage of all Elements": "#% урона добавляется в виде урона от всех стихий",
    "Gain #% of maximum Life as Extra maximum Energy Shield": "#% максимума здоровья добавляется к максимуму энергетического щита",
    "Gains # Charges per Second": "Получает # зарядов в секунду",
    "Gains # to # Added Chaos damage per Rage": "От # до # дополнительного урона хаосом за единицу свирепости",
    "Grants # Rage on Hit": "Даёт # свирепости при попадании",
    "Grants Skill: Parry": "Дарует умение «Парирование»",
    "Has # Charm Slot": "Ячеек оберегов — #",
    "Has # Charm Slots": "Ячеек оберегов — #",
    "Impales inflicted with this Weapon are Electrified": "Проколы, наложенные этим оружием, электризованы",
    "Parried Debuff lasts for an additional +# second": "+# с к длительности эффекта парирования",
    "Ready Stance has #% less Movement Speed Penalty": "На #% меньше штраф к скорости передвижения с оружием наизготовку",
    "Used when you become Frozen": "Используется при заморозке",
    "Used when you become Shocked": "Используется при наложении шока",
    "Used when you become Stunned": "Используется при оглушении",
}

BONUS = {
    "Dexterity": "ловкости", "Intelligence": "интеллекту", "Strength": "силе",
    "maximum Energy Shield": "максимуму энергетического щита", "Maximum Darkness": "максимуму тьмы",
    "maximum Mana": "максимуму маны", "maximum Life": "максимуму здоровья", "Spirit": "духу",
    "Dexterity and Intelligence": "ловкости и интеллекту", "all Elemental Resistances": "сопротивлениям всем стихиям",
    "Evasion Rating": "уклонению", "Accuracy Rating": "меткости", "Level of all Melee Skills": "уровню всех умений ближнего боя",
    "Level of all Strike Skill Gems": "уровню всех камней умений ударов", "all Attributes": "ко всем характеристикам",
    "maximum Sockets": "максимуму гнёзд", "Chaos Resistance": "сопротивлению хаосу", "Fire Resistance": "сопротивлению огню",
    "Cold Resistance": "сопротивлению холоду", "Lightning Resistance": "сопротивлению молнии", "Maximum Quality": "максимуму качества",
}
INCREASE = {
    "Accuracy Rating": "меткости", "Attack Damage": "урона от атак", "Duration of Elemental Ailments on Enemies": "длительности стихийных состояний на врагах",
    "Elemental Damage": "урона от стихий", "Mana Regeneration Rate": "скорости регенерации маны",
    "Physical Damage": "физического урона", "amount of Mana Leeched": "количества похищаемой маны",
    "maximum Energy Shield": "максимума энергетического щита", "Armour": "брони", "Damage with Daggers": "урона кинжалами",
    "Elemental Damage with Attacks": "урона от стихий атаками", "Evasion Rating": "уклонения",
    "Lightning Damage": "урона от молнии", "damage with Shades": "урона теней", "Chaos Damage": "урона хаосом",
    "Cost Efficiency": "эффективности расхода ресурсов", "Critical Damage Bonus": "бонуса критического урона",
    "Damage with Ambushing Skills": "урона умениями из засады", "Damage with Hits against Blinded Enemies": "урона от попаданий по ослеплённым врагам",
    "Light Radius": "радиуса света", "Magnitude of Shock you inflict": "величины накладываемого шока",
    "Shade duration": "времени существования теней", "chance to Shock": "шанса наложить шок",
    "Attack Speed": "скорости атаки", "Armour, Evasion and Energy Shield": "брони, уклонения и энергетического щита",
    "Critical Damage Bonus with Daggers": "бонуса критического урона кинжалами",
    "Effect of Arcane Surge on you per ten percent missing Mana": "эффекта Колдовского выброса на вас за каждые 10% недостающей маны",
    "Evasion Rating if you have Hit an Enemy Recently": "уклонения, если вы недавно попали по врагу",
    "Mana Cost Efficiency": "эффективности расхода маны", "Projectile Speed while wielding a Dagger": "скорости снарядов с кинжалом",
    "Attack and Cast Speed with Lightning Skills": "скорости атаки и сотворения чар умениями молнии",
    "Movement Speed while in Stealth": "скорости передвижения в скрытности", "Skill Speed": "скорости умений",
    "maximum Life": "максимума здоровья", "maximum Mana": "максимума маны",
    "Magnitude of Non-Damaging Ailments you inflict": "величины накладываемых состояний без урона",
    "Damage if you've dealt a Critical Hit in the past # seconds": "урона, если за последние # с вы нанесли критический удар",
    "Magnitude of Unholy Might Buffs you grant per # maximum Mana": "величины даруемого Нечестивого могущества за каждые # максимума маны",
    "Movement Speed": "скорости передвижения", "Critical Damage Bonus with Ambushing Skills": "бонуса критического урона умениями из засады",
    "Attack and Cast Speed with Elemental Skills": "скорости атаки и сотворения чар умениями стихий",
    "Area of Effect": "области действия", "Attack Speed if you've been Hit Recently": "скорости атаки, если по вам недавно попали",
    "Intelligence": "интеллекта", "Energy Shield from Equipped Helmet": "энергетического щита от надетого шлема",
    "Spell Damage": "урона от чар", "Amount Recovered": "восстанавливаемого количества",
    "Attack Speed per # Dexterity": "скорости атаки за каждые # ловкости", "Charm Effect Duration": "длительности эффекта оберегов",
    "Critical Hit Chance": "шанса критического удара", "Duration": "длительности", "Energy Shield": "энергетического щита",
    "Energy Shield Recharge Rate": "скорости перезарядки энергетического щита",
    "Evasion and Energy Shield": "уклонения и энергетического щита", "Mana Recovery from Flasks": "восстановления маны флаконами",
    "Melee Strike Range with this weapon": "дистанции удара в ближнем бою этим оружием",
    "Rarity of Items found": "редкости найденных предметов", "effect of Fully Broken Armour": "эффекта полного разрушения брони",
}
for what, ru in INCREASE.items():
    STATS["#% increased " + what] = "#% увеличения " + ru
for what, ru in BONUS.items():
    for sig in ("+#", "+#%"):
        STATS[sig + " to " + what] = sig + (" " if ru.startswith("ко ") else " к ") + ru

LABELS = {
    "Rarity: RARE": "Редкость — редкий", "Rarity: UNIQUE": "Редкость — уникальный",
    "Rarity: MAGIC": "Редкость — волшебный", "Item Level": "Уровень предмета", "LevelReq": "Требуемый уровень",
    "Implicits": "Собственных свойств", "Quality": "Качество", "Evasion": "Уклонение",
    "Rune": "Руна", "CatalystQuality": "Качество катализатора", "Charm Slots": "Ячейки оберегов",
    "Catalyst: Esh's": "Катализатор Иш", "Catalyst: Carapace": "Панцирный катализатор",
    "Catalyst: Neural": "Невральный катализатор", "Catalyst: Flesh": "Плотский катализатор",
    "Sockets: S S": "Гнёзда для рун — 2", "Sockets: S": "Гнёзда для рун — 1",
    "Bubbling Ultimate Life Flask of the Sylvan": "Совершенный флакон жизни • частично мгновенное восстановление",
    "Saturated Ultimate Mana Flask of the Sylvan": "Совершенный флакон маны • повышенное восстановление",
    "Experimenter's Grounding Charm of the Sylvan": "Заземляющий оберег • увеличенная длительность",
    "Experimenter's Stone Charm of the Sylvan": "Каменный оберег • увеличенная длительность",
    "Experimenter's Thawing Charm of the Sylvan": "Тающий оберег • увеличенная длительность",
    "Allocates": "Даёт пассивное умение", "Bonded": "При наличии связи",
}

VOCAB = {**TERMS, **LABELS, **PROSE}
PAT = re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(map(re.escape, sorted((k for k in VOCAB if k in PROSE or not re.search("[А-Яа-яЁё]", k)), key=len, reverse=True))) + r")(?![A-Za-z0-9])")
ROLL = re.compile(r"\d+(?:\.\d+)?")
SKIP = {"id", "code", "kind", "type", "stage", "download", "mode", "baseProfile", "buildId",
        "url", "guideUrl", "githubUrl", "profileId", "newProfileId", "stageBaseProfile", "engineCommit", "xmlPath"}


@lru_cache(None)
def tr(text):
    """Render a player-facing string, ignoring identifiers in structural fields."""
    if not isinstance(text, str) or not re.search("[A-Za-z]", text):
        return text
    if text.startswith(("https://", "http://", "downloads/", "lab/", "docs/")):
        return text
    if text in VOCAB:
        return VOCAB[text]
    if " / " in text:
        # Legacy cards had one bilingual name followed by a level and quality.
        core, sep, suffix = text.partition(" · ")
        left, _, right = core.partition(" / ")
        if right in TERMS and re.search("[А-Яа-яЁё]", left):
            return TERMS[right] + sep + suffix
    tpl = STATS.get(ROLL.sub("#", text))
    if tpl:
        values = iter(ROLL.findall(text))
        return re.sub("#", lambda _: next(values).replace(".", ","), tpl)
    if text.startswith("Bonded: "):
        return "При наличии связи — " + tr(text[8:])
    text = text.replace("Исправление 4 и ограничение Shroud", "Исправление 4 и ограничение «Покрова»")
    result = PAT.sub(lambda m: VOCAB[m[0]], text.replace("’", "'"))
    return result[0].upper() + result[1:] if text[0].isupper() and result[0].islower() else result


def item_text(text):
    """Display actual mods and rolls without XML parser annotations or lab aliases."""
    text = re.sub(r"\{[^}]*\}", "", text).replace("Corrupted Blood on\nHit", "Corrupted Blood on Hit")
    return "\n".join(tr(line) for line in text.splitlines()
                     if line and not re.match(r"^(?:Base Type Id:|Lab |Ideal\d+ |V\d+ )", line))


def localize(data):
    """Translate the merged planner in place and return it for the next build step."""
    def walk(v, key=""):
        if isinstance(v, dict):
            for k, entry in v.items():
                if k not in SKIP:
                    v[k] = walk(entry, k)
        elif isinstance(v, list):
            return [walk(entry, key) for entry in v]
        elif isinstance(v, str):
            return item_text(v) if key == "raw" else tr(v)
        return v

    return walk(data)
