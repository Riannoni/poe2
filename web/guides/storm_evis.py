"""One storm progression. Use the same XML for skill cards and game plan IDs."""
from copy import deepcopy
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from lich_loadout import KEY, NAMES, SLOTS, SWAP, pack

UI = Path(__file__).parent
LAB = UI.parents[1] / 'lab/results'
TITLES = {**NAMES, 'Rending Dash':'Разрывающий рывок','Elemental Conflux':'Слияние стихий',
          'Elemental Armament II':'Стихийное оружие II'}
BUTTON = {**KEY, 'Rending Dash':'Y'}
TITLE = 'Грозовой потрошитель'
STEPS = [
    ('Первые карты','66–89','10.build','Storm-66.xml',29,86,52,'145 / 148'),
    ('Эндгейм','90+','10-90.build','Storm-90.xml',35,125,52,'140 / 145'),
    ('Максимум','90+','10-target.build','Storm-90-Target.xml',30,132,44,'140 / 145'),
]
GOALS = [
    'Пробный переход с 07 при 80 обычных очках и 4 очках Восхождения. Нужен второй редкий меч. В модели он равен первому. Если второго меча ещё нет, продолжай играть гибридом.',
    'Два меча с +4 к ближнему бою, амулет +3 и три самоцвета. Собери 110 обычных очков, 8 Восхождения и 140 духа. Проверь 200 интеллекта на первой паре.',
    'Открой четвёртое гнездо только с готовыми самоцветами. Сначала собери «Манию величия» с обоими нужными узлами и проверь запас маны, затем ставь Призму +3.',
]
TREE = [
    'С базового 07 при 80 очках заменяются 27 обычных узлов. Первые четыре очка Восхождения оставь. Сравнение ниже использует план до ручного обмена пяти пассивок.',
    'С грозового плана на 66-й сохрани первые 80 узлов. После переодевания на шагах 3–5 поменяй ловкость на интеллект, на 56 и 58 интеллект на силу. С 07-200 меняются 40 обычных узлов и последние 2 очка Восхождения. В конце возьми «Очерневшее сердце» вместо «Разрыва души».',
    'С грозового этапа «Эндгейм» верни очки за шаг 101 и ветку 68 → 67 → 66. На этом дереве открой 66–69. Восхождение остаётся тем же. С 07-200 меняются 36 обычных узлов и последние 2 очка Восхождения.',
]


def skills(profile, phase, rb, x, lb):
    root = ET.parse(LAB/('v3.6' if not phase else 'v3.5/storm')/profile)
    groups = {g[0].get('nameSpec'):g for g in root.findall('Skills/SkillSet/Skill')
              if g.get('enabled')!='false' and not g.get('source')}
    tips = {
        'Engage': f'Только II. Попади двумя бивнями, проверь три заряда ярости. Расход {rb} маны.',
        'Eviscerate': f'Только I. Одна серия стоит {x} маны. Живая молния выходит от самого X. '+
            ('Не прерывай серию нажатием RB.' if phase else 'С пятым гнездом повысь «Эффективность» до II и поставь «Стихийное оружие II» перед «Живой молнией II».'),
        'Rending Dash': 'Только I. Оставь для выхода из опасной зоны. У редкого меча нет «Прорыва сквозь реальность».',
        'Blade Conduit':'Только I. По желанию перед боссом. '+('Поставь у цели вблизи.' if phase else 'Для проекции укажи цель правым стиком.'),
        'Shock and Awe':f'Обе пары. При 50 Славы нажми между сериями. Усиление длится около 17,6 с и стоит {lb} маны.',
        'Herald of Thunder':'Обе пары. Убей атакой цель под шоком, продолжай бить для разрядов. На одиночной цели можно заменить «Измором».',
        'Elemental Conflux':'Обе пары. Усиление меняет стихию, максимальный удар приходится на фазу молнии.',
        'Time of Need':'Обе пары. Для периодического восстановления и снятия проклятий и стихийных состояний.',
    }
    assert set(groups)==set(tips)
    cards, plan = [], []
    for name, hint in tips.items():
        gem,*links=groups[name]
        title,key=TITLES[name],BUTTON.get(name,'')
        tip=f"Камень {gem.get('level')}/{gem.get('quality')}. {hint}"
        supports=[dict(id=g.get('gemId'),additional_text=TITLES[g.get('nameSpec')]) for g in links]
        plan.append(dict(id=gem.get('gemId'),additional_text=' · '.join(filter(None,[title,key,tip])),support_skills=supports))
        cards.append(dict(name=title,key=key,id=gem.get('gemId').split('/')[-1],tip=tip,
                          supports=[s['additional_text'] for s in supports]))
    return cards, plan


def equipment(source, phase):
    gear=deepcopy(source['stages'][7 if phase else 6]['gear'])
    if phase:
        gear[0][2]='Cataclysm Bite · +4 к ближнему бою, 23% скорости атаки, 1–212 молнией, 69–127 огнём, 19–31 физического. Ядро душ Ситаквалотля.'
        gear[1]=[gear[0][0],gear[0][1],'Cataclysm Fang · +4 к ближнему бою, 23% скорости атаки, 2–183 молнией, 41–71 огнём. Обязательно 9% эффективности затрат атак. Руна охоты Фаррул.',False]
        gear[4][2]+=' Руна когтей Великого волка.'
        gear[7][2]=gear[7][2].split(' С «Древней')[0]
        for i in [7,8,9]:
            gear[i][2]+=' Доведи качество до 20% Невральным катализатором. Регенерация указана до качества.'
    else:
        gear[0][2]='Honour Stinger · +4 к ближнему бою, 25% скорости атаки, 18–29 физического, 73–105 огнём, 6–89 молнией, 15% бонуса критического урона. Руна агонии Фенумы.'
        gear[1]=[gear[0][0],gear[0][1],'Второй редкий меч с теми же свойствами. Руна охоты Фаррул. Сохрани «Благослонность» для гибрида 07.',False]
    for k,slot in enumerate(('Weapon2','Offhand2')):
        gear[k][2]+=' · Набор II · '+('«Зелёный бивень» с 16 ловкости для «Наступления».' if phase else SWAP[slot])
    return gear


def jewels(nodes, phase):
    emerald=['Изумруд','ItemEmerald','11% урона атак, 3% скорости атак, 16% бонуса критического урона и 12% урона ударами по редким и уникальным целям.']
    table={61419:emerald,22613:['Изумруд','ItemEmerald','10% урона атак, 3% скорости атак, 14% бонуса критического урона и 13% урона ударами по редким и уникальным целям.']}
    if phase:
        table={22613:['Сердце Колодца','ItemHeartOfTheWell','12% дополнительного урона молнией и 45% увеличения щита от нагрудника.'],
               61419:[*emerald[:2],emerald[2]+' Следующее улучшение — Призма +2 к Потрошению.'],
               31683:['Изумруд','ItemEmerald','11% урона атак, 3% скорости атак, 14% бонуса критического урона и 16% урона ударами по редким и уникальным целям.']}
    if phase==2:
        table={22613:['Сердце Колодца','ItemHeartOfTheWell','13% дополнительного урона молнией, 50% щита от нагрудника, 10% бонуса критического урона, 2% скорости атак.'],
               61419:['Призма убеждений','ItemPrismOfBelief','Именно +3 к «Потрошению». Проверь ману после установки.'],
               36130:table[31683],31683:['Мания величия','ItemMegalomaniac','Нужны одновременно Efficient Casting и Lightning Rod. Проверь обе пассивки конкретного экземпляра в PoB.']}
    ids=[n[5] for n in nodes if n[0]=='Гнездо для самоцвета']
    assert set(ids)==set(table)
    return [table[k] for k in ids]


def storm_guide(site):
    paths=json.loads((UI/'storm-paths.json').read_text())
    source=json.loads((site/'v2/guide-07.json').read_text())
    stages=[]
    for i,(label,level,file,profile,rb,x,lb,spirit) in enumerate(STEPS):
        path=paths['target' if i==2 else 'main']
        suffix='' if i else '66'
        nodes,edges,passives=(path[k+suffix] for k in ('nodes','edges','passives'))
        gear=equipment(source,i)
        cards,links=skills(profile,i,rb,x,lb)
        clear=f'Включи «Час нужды», «Слияние стихий» и «Вестник грома» на обеих парах. На II два бивня. Попади RB, дождись зарядов, нажми X один раз на I. Для RB → X оставь {rb+x} маны. LB при 50 Славы. Y для отхода.'
        boss='Если рядом нет других врагов, смени Вестника на «Измор» за те же 30 духа. По желанию нажми LT+RB один раз. Дальше RB → X. «Живая молния II» в X останется активной.'
        stages.append(dict(label=label,level=level,file=file,profile=profile,nodes=nodes,edges=edges,spirit=spirit,
                           goal=GOALS[i],treeHint=TREE[i],clear=clear,boss=boss,skills=cards,gear=gear,gems=jewels(nodes,i)))
        plan=json.loads((site/'plans/07-200.build').read_text())
        plan.update(name=f"{file[:-6]} · {TITLE} · {label}",description=GOALS[i]+' '+clear+' '+boss+' '+TREE[i],
                    link=f'https://xavoks-oura.jo3.org/poe2/#10/{i+1}/tree',passives=passives,skills=links)
        for obj in plan['inventory_slots']:
            k=obj['inventory_id']
            if k in SLOTS:
                row=gear[SLOTS.index(k)]
                obj['additional_text']=row[0]+'\n'+row[2].split(' · Набор II · ')[0]
            if not i and k in SWAP:
                obj['additional_text']=SWAP[k]
        (site/'plans'/file).write_bytes(pack(plan))
    return dict(name=TITLE,origin='Ведьма',ascName='Лич',file=stages[0]['file'],stages=stages,
                asc=paths['main']['asc'],trials=paths['main']['trials'],style='Два редких меча · молнии от X',
                intro='Потрошение бьёт двумя редкими мечами. «Живая молния II» выпускает сферы от самой атаки, «Вестник грома» добавляет разряды при зачистке.',
                defense='Держи ману выше 35% и дай щиту восстановиться между группами. Для отхода сохрани рывок на Y.',
                traits=['Тот же цикл RB → X. Молнии от X работают и на боссе без прислужников.',
                        'Нужны два сильных меча. Теряешь бесплатный рывок, часть щита и взрывы «Разрыва души» в эндгейме.'])
