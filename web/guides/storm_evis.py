"""Generate all three milestones from the same Lich respec and native PoB profiles."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from atlas07 import EQUIPMENT
from lich_loadout import SLOTS, SWAP, pack
from storm_final_skills import BOSS, CLEAR, SPIRIT, SPIRIT_ORDER, skills

UI = Path(__file__).parent
LAB = UI.parents[1] / 'lab/results/v4.1'
TITLE = 'Грозовой потрошитель'
STEPS = [
    ('Переход', '85–89', '10.build', 85, 'На 105 очках закончи ветку «Общая электрификация». До 90-го играй с «Потрошением» 18/20 или 19/20.'),
    ('Т15', '90–94', '10-90.build', 90, 'На 106–107 возьми «Предел разрушения», на 108–110 «Неистовство». С 90-го подними «Потрошение» до 20/20.'),
    ('Финал', '95+', '10-target.build', 95, 'Продолжай с первого пропущенного шага. На 111–113 возьми «Внутреннюю веру», на 114–115 «Жизнь из смерти».'),
]
SWITCH = ('Сравни с основным 07 версии 3.9 по числу обычных очков. Возвращай очки с концов веток. '
          'На старом шаге 96 смени силу на интеллект, это новый шаг 65. Сними В6 «Вечная жизнь» и В5 перед ней. '
          'От старта Лича возьми два независимых узла по 20% щита. Сохрани «Разрыв души».')
FLASKS = ['Совершенный флакон жизни · Используй при потере здоровья даже под щитом.',
          'Совершенный флакон маны · Не допускай падения маны ниже 35%.',
          'Оберег от яда · Вариант в PoB — Arakaali’s Gift.',
          'Оберег от заморозки · Вариант в PoB — Nascent Hope.',
          'Оберег от кровотечения · Вариант в PoB — Sanguis Heroum. Проверь третью ячейку за награду акта II.']
RUNES = [
    ['Первый меч · Мучительный рассекатель', 'При переходе на молнию замени руну агонии Фенумы на руну охоты Фаррул. Она даёт 50% увеличения урона атак по редким и уникальным целям. Сначала проверь характеристики на обоих комплектах.'],
    ['Второй меч · Brimstone Skewer', 'Оставь установленное ядро на 40% увеличения стихийного урона атаками. У самого меча ещё 97%. Сохрани оба меча с качеством 20%.'],
    ['Перчатки · Dragon Grip', 'Идол кабана даёт 1 свирепость за попадание в ближнем бою. Он нужен в новых перчатках для «Разъярения II». Проверь гнездо перед заменой.'],
    ['Сапоги · Pandemonium Slippers', 'Сохрани +11 духа. Если гнездо свободно и сопротивления закрыты, поставь большую руну железа на 18% защиты или безупречную на 20%. В расчёте стоит большая.'],
    ['Шлем, нагрудник и комплект II', 'Сохрани текущие вставки и рунический барьер. Проверь по 75% всех четырёх сопротивлений на каждой паре. Если есть недобор, сначала закрой его. Оба «Зелёных бивня» остаются на II.'],
    ['Солнечный амулет · Воля Вириди', 'Помазание на Doom Locket — разбавленный жидкий гнев → жидкая паранойя → жидкое отчаяние. Умения, поглотившие заряд ярости, получают 15% дополнительного урона молнией.'],
]


def equipment():
    gear = [[name, icon, desc, False] for name, icon, desc in EQUIPMENT]
    gear[0][2] = gear[0][2].split(' · Руна')[0] + ' · Руна охоты Фаррул вместо Фенумы. · Набор II · ' + SWAP['Weapon2']
    gear[1] = ['Имперский меч', 'ItemImperialSword',
               'Brimstone Skewer · 20% качества, 1,81 атаки/с, +4 к ближнему бою · 97–131 физического урона, 3–158 молнией · 97% стихийного урона атаками и 40% от ядра · Похищает 9,24% физического урона в виде здоровья. · Набор II · ' + SWAP['Offhand2'], False]
    gear[4] = ['Перчатки ваал', 'ItemVaalGloves',
               'Dragon Grip · +2 к ближнему бою и 14% скорости атаки · +126 здоровья, +50 щита и 79% его увеличения · 18% увеличения шанса критического удара · Идол кабана для свирепости.', False]
    gear[5] = ['Сандалии Сехемы', 'ItemSekhemaSandals',
               'Pandemonium Slippers · +11 духа, 35% скорости движения · 113% увеличения щита · +42% холода, +17% молнии и +108 к порогу оглушения · Большая руна железа, если закрыты сопротивления.', False]
    gear[7] = ['Солнечный амулет', 'ItemSolarAmulet',
               'Doom Locket · +3 к ближнему бою, +58 духа суммарно · +53 щита, +31% огня · 19% полученного урона от ударов восполняется здоровьем · Помазание «Воля Вириди». Гнев → Паранойя → Отчаяние.', False]
    return gear


def storm_guide(site):
    path = json.loads((UI / 'storm-final-path.json').read_text())
    gear = equipment()
    jewels = []
    for step, icon in zip(path['sockets'], ('HeartOfTheWell','Emerald','Sapphire','Emerald')):
        name, desc = path['passives'][step-1]['additional_text'].splitlines()[1].split(' · ', 1)
        jewels.append([name, 'Item' + icon, desc])
    stages = []
    for i, (label, level, file, lv, goal) in enumerate(STEPS):
        n = lv + 20
        profile = f'Storm-{lv}.xml'
        cards, links = skills(LAB / profile)
        stats = {x.get('stat'):round(float(x.get('value'))) for x in ET.parse(LAB / profile).findall('Build/PlayerStat')
                 if x.get('stat') in ('AverageDamage','EnergyShield','Life','ManaCost','SpiritUnreserved','Spirit')}
        assert (stats['Spirit'],stats['SpiritUnreserved']) == (169,1)
        stages.append(dict(label=label, level=level, file=file, profile=profile, nodes=path['nodes'][:n],
                           edges=[e for e in path['edges'] if max(e)<=n], spirit=SPIRIT, spiritOrder=SPIRIT_ORDER,
                           goal=goal, treeHint=SWITCH, clear=CLEAR, boss=BOSS, skills=cards, gear=gear,
                           gems=jewels, flasks=FLASKS, runes=RUNES, stats=stats))
        plan = json.loads((site/'plans/07-200.build').read_text())
        plan.update(name=f'10 · {TITLE} · 4.1 · {label}',
                    description=f'{n} обычных очков, 8 Восхождения. '+goal+' '+SWITCH+
                    ' II только A. I только X, Y, L2, R2. На обеих парах 168 духа. Вложи «Уязвимость к стихиям» в «Богохульство» вручную. Вестник грома 13/20. В «Часе нужды» третье гнездо пустое. «Ясность ума I» поставь в «Слияние стихий».',
                    link=f'https://xavoks-oura.jo3.org/poe2/#10/{i+1}/tree',
                    passives=path['passives'][:n]+path['passives'][-8:], skills=links)
        for obj in plan['inventory_slots']:
            k = obj['inventory_id']
            if k in SLOTS:
                row = gear[SLOTS.index(k)]
                obj['additional_text'] = row[0]+'\n'+row[2].split(' · Набор II · ')[0]
            elif k in SWAP:
                obj['additional_text'] = SWAP[k]
            elif k=='Flask1':
                obj['additional_text'] = FLASKS[obj['slot_x']]
        (site/'plans'/file).write_bytes(pack(plan))
    return dict(name=TITLE, origin='Ведьма', ascName='Лич', file=stages[0]['file'], stages=stages,
                asc=path['asc'], trials=path['trials'], style='Два меча · молния · без Вечной жизни',
                intro='Лич для Т15. «Наступление» набирает заряды, «Потрошение» тратит их на серию двумя мечами. «Разрыв души» и «Вестник грома» помогают чистить группы.',
                defense='Два малых узла щита бери прямо от старта Лича. Из-за «Бездушной формы» и «Крепкого барьера» 15% урона обходит щит. Лечись флаконом при активном щите. Держи ману выше 35%.',
                traits=['Восстановление здоровья работает под щитом. «Час нужды» и «Вестник грома» помещаются вместе.',
                        'Остаётся 1 дух. При смене оружия следи за аурами и проверяй, что X возвращает оба редких меча.'])
