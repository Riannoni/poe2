words = {
    "Crown of Eyes": "Корона глаз",
    "Threaded Light": "Нить света",
    "Woven Focus": "Плетёный фокус",
    "Vermeil Circlet": "Вермелевый обруч",
    "Sacred Focus": "Священный фокус",
    "Omen Sceptre": "Скипетр предвестия",
    "Stoic Sceptre": "Скипетр стоика",
    "Malice": "Злость",
    "Vaal Crest Shield": "Гербовый щит ваал",
    "Crescendo II": "Крещендо II",
    "Grants Skill: Level 14 Malice": "Дарует умение «Злость» 14-го уровня",
    "Greatsword": "Большой меч",
    "Raise Shield": "Поднять щит",
    "Grants Skill: Raise Shield": "Дарует умение «Поднять щит»",
    "Lithe Blade": "Гибкий клинок",
    "Cast on Elemental Ailment": "Сотворение чар при стихийном состоянии",
    "Elemental Weakness": "Уязвимость к стихиям",
    "Rakiata's Flow": "Поток Ракиаты",
    "Rune: Inspiration Rune": "Руна вдохновения",
    "Rune: Iron Rune": "Руна железа",
    "Rarity: NORMAL": "Редкость — обычный",
    "Rarity: UNIQUE": "Редкость — уникальный",
    "Increases and Reductions to Spell Damage also apply to Attacks": "Увеличения и уменьшения урона от чар также действуют на атаки",
    "Increases and Reductions to Spell damage also apply to Attacks": "Увеличения и уменьшения урона от чар также действуют на атаки",
    "20% more Spell Damage": "На 20% больше урона от чар",
    "10% increased Spell Damage per 10 Spirit": "10% увеличения урона от чар за каждые 10 ед. духа",
    "12% increased Spell Damage per 10 Spirit": "12% увеличения урона от чар за каждые 10 ед. духа",
    "+78 to Armour": "+78 к броне",
    "-10% to Fire Resistance": "−10% к сопротивлению огню",
    "22% increased Block chance": "22% увеличения шанса блока",
    "61% increased Armour and Energy Shield": "61% увеличения брони и энергетического щита",
    "Armour: 341": "Броня — 341",
    "Ambushing Hits with this Weapon inflict Corrupted Blood on": "Удары этим оружием из засады накладывают осквернённую кровь",
    "Hit equal to 29% of Damage dealt": "при попадании в размере 29% нанесённого урона",
    "Causes 33% increased Stun Buildup": "33% увеличения накопления оглушения",
    "Leeches 7.1% of Physical Damage as Mana": "7,1% физического урона похищается в виде маны",
    "Leeches 7.34% of Physical Damage as Life": "7,34% физического урона похищается в виде здоровья",
}
for n in (13, 25):
    words[f"+{n}% to Critical Damage Bonus"] = f"+{n}% к бонусу критического урона"
for n in (20, 25, 35):
    words[f"{n}% reduced Attribute Requirements"] = f"Снижение требований к характеристикам на {n}%"
for n in (36, 39, 44):
    words[f"Gain {n} Life per enemy killed"] = f"Восстановление {n} здоровья за каждого убитого врага"
for n in (2, 31):
    words[f"Gain {n} Mana per enemy killed"] = f"Восстановление {n} маны за каждого убитого врага"
for element, ru, rolls in (
    ("Fire", "огня", ((25, 43), (27, 40))),
    ("Cold", "холода", ((22, 38), (32, 54), (33, 52), (8, 13))),
    ("Lightning", "молнии", ((2, 24), (2, 81))),
):
    for lo, hi in rolls:
        words[f"Adds {lo} to {hi} {element} Damage"] = f"Добавляет от {lo} до {hi} урона от {ru}"

words.update({
    "Arcane Raiment": "Колдовские одежды",
    "Vile Robe": "Нечестивое облачение",
    "Rune: Greater Desert Rune": "Руна — Большая руна пустыни",
    "+1 to maximum number of Elemental Infusions": "+1 к максимальному количеству стихийных насыщений",
    "51% reduced Poison Duration on you": "Сокращение длительности отравления на вас на 51%",
    "30 to 47 Physical Thorns damage": "От 30 до 47 физического урона от шипов",
})
words["Rune: Greater Iron Rune"]="Руна — Большая железная руна"
