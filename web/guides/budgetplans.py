"""Write two standalone level-90 plans from PoB, using the existing plan IDs.

Run against an existing guide build. The budget folder must contain
06-budget.xml and 07-budget.xml, both with the three-socket tree.
"""
import copy
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from tusk_pair import tusk_pair

from endplans import GEAR, IDS as PLAN_IDS, NAMES as PLAN_NAMES

IDS = copy.deepcopy(PLAN_IDS)
IDS['gems']['Heightened Charges'] = 'Metadata/Items/Gem/SupportGemTwofold'
NAMES = dict(PLAN_NAMES, **{'Heightened Charges':'Возвышенные заряды'})

KIT = {
    'Cataclysm Bite': 'Оплавленный короткий меч\nКачество 20%. +4 к уровню умений ближнего боя, +23% скорости атаки, 19–31 физического урона, 69–127 огнём и 1–212 молнией. 37 здоровья за убийство. Руна агонии Фенумы даёт 13% дополнительного урона хаосом.',
    'Benevolence': 'Благослонность · меч командира\nЛевая рука комплекта I. Качество 20%, +14,25% к шансу критического удара, 126–344 хаосом, 282% силы поджога. «Воплощение хаоса» даёт конверсию. Безупречная руна шторма.',
    'Grim Shroud': 'Нечестивое облачение\nЦель 694 щита с качеством 20%. +240 здоровья, +70 щита, +100% щита и +40% к броне, уклонению и щиту суммарно с рун. Сопротивления +37% огню, +35% молнии, +21% хаосу.',
    'Brood Peak': 'Тиара волшебника\nЦель 403 щита с качеством 20% и большой руной железа. +163 здоровья, +68 щита, +100% щита. Сопротивления +29% огню, +35% молнии, +22% хаосу.',
    'Hand of Wisdom and Action': 'Длань мудрости и деяния · витые обмотки\n+19 ловкости, +24 интеллекта. При 200 интеллекта перчатки добавляют 10–100 молнии к атакам. За каждые 20 ловкости ещё 1% скорости атаки.',
    'Grim Spark': 'Сандалии хранителя песков\nЦель 322 щита с качеством 20% и большой руной железа. +30% скорости передвижения, +58 щита, +79% щита. Сопротивления +40% огню, +36% холоду, +34% молнии.',
    'Invasion Locket': 'Ремень из пластин\n2 ячейки оберегов, +175 здоровья, +106 маны, +30 силы, +171 брони. Сопротивления +32% молнии, по +17% огню и хаосу. +9% к скорости восстановления маны от флаконов.',
    'Spirit Braid': 'Звёздный амулет\n+3 к уровню умений ближнего боя, +45 духа, +36% максимума щита, +61% регенерации маны, +7 ко всем характеристикам. Помазание «Острый клинок» для редких врагов и боссов. С «Древней эгидой» на 416 щита больше.',
    'Horror Gyre': 'Кольцо с аметистом\n+120 здоровья, +98 маны, 1–32 молнии к атакам, +58% регенерации маны. Сопротивления +37% холоду и суммарно +27% хаосу.',
    'Glyph Whorl': 'Радужное кольцо\n+131 здоровья, +88 маны, 3–56 молнии к атакам, +24 интеллекта, +52% регенерации маны. +10% ко всем сопротивлениям стихиям и ещё +43% холоду.',
}
JEWELS = {
    'Honour Creed': 'Изумруд · +11% урона атак, +3% скорости атак, +16% к бонусу критического урона и +12% урона ударами по редким и уникальным врагам.',
    'Heart of the Well': 'Сердце Колодца · 13% дополнительного урона хаосом и +45% щита от нагрудника.',
    'Maelström Stone': 'Изумруд · +11% урона атак, +3% скорости атак, +14% к бонусу критического урона и +16% урона ударами по редким и уникальным врагам.',
}
NEST = 'Вручную вложи «Отчаяние» 20/20 и «Возвышенное проклятие» в «Богохульство» 20/20 и включи ауру.'
ORDER = ['Charged Slash', 'Sand Scour', 'Eviscerate', 'Engage', 'Blade Conduit',
         'Skewer', 'Rending Dash', 'Blasphemy', 'Time of Need', 'Convalescence']


TEAR = ('«Прорыв сквозь реальность» даёт сам меч. Удерживай X до готовности оружия и нажми LT+X возле босса. '
        'Поставь «Обжигающее пламя III», «Поджог III», «Власть хаоса». Если есть ещё гнёзда, добавь «Бой вплотную II» и «Мастерство огня». '
        'Профиль рассчитан на встроенное умение 18-го уровня и четыре поддержки. На базовом мече оно может быть ниже.')


def skills(root, ev):
    tips = {
        'Charged Slash': ('A', 'С предметами уровень 27. Перед серией LB ударь A дважды для шанса шока от «Сияния Иш».'),
        'Sand Scour': ('X', 'Для вращения удерживай X и нажми A.'),
        'Eviscerate': ('X', 'Только комплект I. Уровень 28 с мечом, амулетом и мастерством. Дождись зарядов. С «Возвышенными зарядами» расход 193 маны. Если её не хватает, верни «Эффективность II» в третье гнездо для расхода 101.'),
        'Engage': ('RB', 'Два «Зелёных бивня» в комплекте II. Камень 13 и +3 от амулета дают уровень 16. Попади, проверь заряды и один раз нажми X.'),
        'Blade Conduit': ('LT+RB' if ev else 'RB', 'Ставь рядом с боссом, когда он остановится.'),
        'Skewer': ('LB', 'С предметами уровень 27. Для непрерывной серии оставь «Эффективность II» пятой.'),
        'Rending Dash': ('Y', 'Сохрани для отхода.'),
        'Blasphemy': ('', NEST),
        'Time of Need': ('', 'Включи вместе с «Богохульством». «Ясность ума II» поддерживает расход маны при удержании LB.'),
        'Convalescence': ('LT+Y' if ev else '', 'Вторая панель. Верни щит, когда он почти иссяк.'),
    }
    groups = {}
    for skill in root.findall('Skills/SkillSet/Skill'):
        if skill.get('source') or skill.get('enabled') == 'false':
            continue
        gems = [g for g in skill.findall('Gem') if g.get('enabled') != 'false']
        name, *links = [g.get('nameSpec') for g in gems]
        assert name in ORDER and name not in groups
        assert len(links) == len(set(links)) <= 5
        button, advice = tips[name]
        if ev:
            expected = ('false','true') if name=='Engage' else ('true','false') if button and name!='Convalescence' else ('true','true')
            assert (skill.get('set1'),skill.get('set2')) == expected
        if name == 'Blasphemy':
            # The planner cannot import a meta gem that contains another skill.
            assert links == ['Despair','Heightened Curse']
            assert all((g.get('level'),g.get('quality'))==('20','20') for g in gems[:2])
            actual, links = 'Despair', []
        else:
            actual = name
        tip = NAMES[actual] + (' · '+button if button else '')
        if ev and button and name!='Convalescence':
            tip += ' · набор '+('II' if name=='Engage' else 'I')
        tip += ' · Камень '+gems[0].get('level')+'/'+gems[0].get('quality')+'. '+advice
        supports = [dict(id=IDS['gems'][g], additional_text=NAMES[g]) for g in links]
        assert all('/SupportGem' in g['id'] for g in supports)
        groups[name] = dict(id=IDS['gems'][actual], additional_text=tip, support_skills=supports)
    assert len(groups) == (9 if ev else 8) and 'Blasphemy' in groups
    assert ('Eviscerate' in groups) == ('Engage' in groups) == ev
    assert ('Sand Scour' in groups) == (not ev) and 'Convalescence' in groups
    return [groups[g] for g in ORDER if g in groups]


def build_plan(code, doc, hero, base):
    ev = code == '07'
    title = ('07' if ev else '06RJ')+'-200'
    assert base['ascendancy']=='Witch3' and doc.find('Build').get('level')=='90'
    spec = doc.find('Tree/Spec')
    assert spec.get('ascendancyInternalId') == base['ascendancy']
    items = {i.get('id'): i.text.strip().splitlines() for i in doc.findall('Items/Item')}
    if not ev:
        assert 'Tear Through Reality' in [g[0].get('nameSpec') for g in doc.findall('Skills/SkillSet/Skill') if g.get('source')]
    inventory = []
    for slot in doc.findall('Items/ItemSet/Slot'):
        if slot.get('itemId')=='0': continue
        kind, x = IDS['slots'][slot.get('name')]
        item = items[slot.get('itemId')][1]
        tip = KIT[item] if item in KIT else GEAR[item]
        if item == 'Benevolence' and not ev:
            tip += '\n'+TEAR
        inventory.append(dict(inventory_id=kind,slot_x=x,additional_text=tip))
    assert len(inventory) == len({(i['inventory_id'],i['slot_x']) for i in inventory}) == (17 if ev else 15)
    jewels = {int(s.get('nodeId')):JEWELS[items[s.get('itemId')][1]] for s in spec.findall('Sockets/Socket') if s.get('itemId')!='0'}
    assert len(jewels)==3
    nodes = copy.deepcopy(hero['peak']['nodes'][:110])
    edges = [e for e in hero['peak']['edges'] if max(e)<=110]
    regular = {p[-1] for p in nodes}
    asc = base['passives'][-8:]
    allocated = set(map(int,spec.get('nodes').split(',')))
    assert len(regular)==110 and regular<=allocated and len(allocated)==120
    assert {IDS['ascendancy'][str(i)] for i in allocated-regular} == {p['id'] for p in asc}|{'witch595','AscendancyWitch3Start_'}
    override = spec.find('Overrides/AttributeOverride')
    attr = {int(i):name for k,name in [('strNodes','Сила'),('dexNodes','Ловкость'),('intNodes','Интеллект')] for i in override.get(k).split(',')}
    assert attr.keys() <= regular
    changes = []
    points = []
    for i,p in enumerate(nodes,1):
        parent, node = p[1],p[-1]
        assert (i==1 and parent==0) or (0<parent<i and [parent,i] in edges)
        if node in attr and attr[node]!=p[0]:
            p[0]=attr[node]
            changes.append((i,p[0]))
        text = [f'Шаг {i} · {p[0]}']
        if parent and parent!=i-1:
            text.append(f'Ветка от шага {parent} · {nodes[parent-1][0]}')
        game = IDS['passive'][str(node)]
        assert game==base['passives'][i-1]['id'] and game.startswith('jewel_slot') == (node in jewels)
        if node in jewels: text.append(jewels[node])
        points.append(dict(id=game,weapon_set=0,additional_text='\n'.join(text)))
    assert changes == [(i,'Ловкость') for i in (91,92,93)]
    assert [i for i,n in enumerate(nodes,1) if n[-1] in jewels]==[61,101,106]
    assert len({p['id'] for p in points+asc})==118
    rotation = ('RB на II. После попадания и появления зарядов нажми X на I. A, LB, Y и LT+RB на I. Оздоровление на LT+Y в обоих наборах.'
                if ev else 'На группах удерживай X и нажми A. На боссе два удара A и затем удерживай LB.')
    description = ('Уровень 90 · 110 очков дерева и 8 Восхождения. Шаги 91–93 — ловкость. '
                   '61 и 106 — изумруды, 101 — «Сердце Колодца». '+rotation+' '+NEST+
                   ' С «Часом нужды» зарезервировано 142 духа. Держи ману выше 35%.')
    out = dict(name=title+' · '+hero['name']+' · 90', author=base['author'], ascendancy=base['ascendancy'],
               link=f'https://xavoks-oura.jo3.org/poe2/#{code}/8/tree', description=description,
               skills=skills(doc,ev),passives=points+asc,inventory_slots=inventory)
    graph = dict(file=title+'.build',nodes=nodes,edges=edges)
    return graph,out


REPORT = Path(__file__).resolve().parents[2] / 'lab/results/v2.8'
ICONS = ('MoltenShortsword', 'Benevolence', 'VileRobe', 'MagusTiara', 'HandOfWisdomAndAction',
         'SandswornSandals', 'PlateBelt', 'StellarAmulet', 'AmethystRing', 'PrismaticRing')
LEVELS = (79,54,65,61,33,75,52,63,56,65)


def apply_budget(site, code, entry, groups):
    """Build the in-game plan and the level 90 guide from one verified PoB."""
    ev = code == '07'
    profile = code+'-budget'
    xml = (REPORT/(code+'.xml')).read_bytes()
    if ev:
        xml = tusk_pair(xml)
    doc = ET.fromstring(xml)
    base = json.loads((site/'plans'/entry['peak']['file']).read_bytes())
    graph, plan = build_plan(code, doc, entry, base)
    (site/'plans'/graph['file']).write_bytes(json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode())
    (site/'v2/budget').mkdir(exist_ok=True)
    (site/'v2/budget'/(profile+'.xml')).write_bytes(xml)
    graph.update(profile=profile, spirit=3,
                 trade=json.loads(Path(__file__).with_name('trade27.json').read_text()))
    graph['market'] = [r for r in json.loads(Path(__file__).with_name('market32.json').read_text())
                       if ev or r['slot']!='tuskspeed']
    entry['budget'] = graph
    stage = entry['stages'][7]
    stage['goal'] = ('На 90-м переходи на '+graph['file'][:-6]+' с тремя самоцветами. '
                     'Нужны 110 обычных очков, 8 очков Восхождения и 142 духа. '
                     'До этого продолжай план «Карты».')
    entry['stages'][6]['goal'] += (' С 78-го при 137 интеллекта подними оба камня проклятия до 18. '
                                   'С 84-го можно использовать камни 19-го уровня.')
    if not ev:
        stage['boss'] = ('На неподвижной цели удерживай X до готовности оружия. Вместо A нажми LT+X и вернись к LB. '
                         'Если X перевёл в стойку песка, разрыв не откроется. На подвижной цели сразу используй A и LB.')
    stage['gear'] = []
    for i, (full,icon,level) in enumerate(zip(KIT.values(), ICONS, LEVELS, strict=True)):
        name, desc = full.split('\n')
        info = 'С '+str(level)+'-го уровня · '+desc
        if i == 1 and not ev:
            info += ' · ' + TEAR
        if ev and i < 2:
            info += ' · Набор II · «Зелёный бивень» для «Наступления». Используй два таких меча.'
        stage['gear'].append([name.split(' · ')[0], 'Item'+icon, info, i in (1,4)])
    stage['gems'] = []
    for text, icon in zip(JEWELS.values(), ('Emerald','HeartOfTheWell','Emerald'), strict=True):
        name, effect = text.split(' · ')
        stage['gems'].append([name, 'Item'+icon, effect])
    # Link order, levels, quality, controls and notes come from the same
    # source as the planner. The planner stores Despair for the meta slot.
    rows = {r['name']:dict(r) for r in stage['skills']}
    if ev:
        rows['Оздоровление'] = dict(id='SkillGemConvalescence',key='LT+Y',name='Оздоровление')
    active = {g.find('Gem').get('nameSpec'):g for g in doc.findall('Skills/SkillSet/Skill')
              if not g.get('source') and g.get('enabled')!='false'}
    stage['skills'] = []
    for name, native in zip([n for n in ORDER if n in active], plan['skills'], strict=True):
        row = rows.pop(NAMES[name])
        first, *linked = [g for g in active[name].findall('Gem') if g.get('enabled')!='false']
        row['supports'] = [NAMES[g.get('nameSpec')] for g in linked]
        assert all(g in groups for g in row['supports'])
        row['tip'] = 'Камень '+native['additional_text'].split(' · Камень ',1)[1]
        assert row['tip'].startswith('Камень '+first.get('level')+'/'+first.get('quality')+'.')
        if name == 'Sand Scour':
            row['tip'] += ' ' + TEAR
        stage['skills'].append(row)
    assert not rows
    align_campaign(site, entry, ev)
    if ev:
        stage['goal'] += ' При 115–141 духа отложи «Оздоровление». Вложи «Отчаяние» внутрь «Богохульства», чтобы занять одно место из девяти.'
        stage['boss'] = 'LT+RB под босса. Попади RB и дождись заряда. Один X за серию. Между сериями удерживай LB или бей A. При просадке щита нажми LT+Y. Пара RB и X стоит 220 маны.'
        for act in entry['stages'][2:7]:
            for item in act['gear'][:2]:
                item[2] = item[2].split(' · Набор II · ')[0] + ' · Набор II · «Зелёный бивень» в каждой руке с 41-го. Закрепи только RB за II.'


def align_campaign(site, entry, ev):
    """Show the same targets on the Act VI and maps tabs and in the planner."""
    act, maps, funded = entry['stages'][5:8]
    act['gear'] = copy.deepcopy(act['gear'])
    maps['gear'] = copy.deepcopy(maps['gear'])
    for dest in (act, maps):
        dest['gear'][1][2] = ('С 54-го уровня · 44 силы и 62 ловкости · Воплощение хаоса · '
                              'ориентир 126–344 хаосом и +14% к шансу крита или выше. '
                              'Если меч уже есть, сначала проверь остальные слоты.')
        dest['gear'][4] = funded['gear'][4].copy()
    maps['gear'][2] = funded['gear'][2].copy()
    maps['gear'][2][2] += ' · Нужно 121 интеллекта. Если не хватает духа без «Шелков преклонения», сохрани их до смены амулета.'
    maps['gear'][9] = funded['gear'][9].copy()
    maps['gear'][5][2] += ' · С 75-го можно заменить на «Сандалии хранителя песков» с 30% скорости и щитом.'
    maps['gear'][0][2] += ' · С 79-го при 82 силы и 102 ловкости переходи на оплавленный короткий меч с +4 к ближнему бою, если хватает маны.'
    for s in (act, maps):
        s['gear'][0][2] += ' · Для замены слабого меча ищи от 300 урона/с и 1,55 атаки/с.'
    if ev:
        act['goal'] += ' Для комплекта на 64-й уровень открой «Покупки по уровням». С амулетом +2 оставь «Наступление» 14 и «Потрошение» 15/20. На RB и X вместе уходит 107 маны.'
        act['gear'][0][2] += ' · При запасе маны возможен меч командира +4 с 64-го, от 1,6 атаки/с. Бонус действует только на I.'
        act['gear'][7][2] += ' · Для RB бери +2 к ближнему бою с 48 духа и камень 14. Проверь силу после снятия старого амулета.'
        act['gear'][2][2] += ' · Дорогой нагрудник выбирай с 65-го по остаточным сопротивлениям и запасу духа.'
    # Reuse the campaign ID and every level interval for skills and passives.
    path = site/'plans'/entry['file']
    campaign = json.loads(path.read_bytes())
    campaign['description'] += ' На 90-м с 110 очками и 8 очками Восхождения смотри план '+entry['budget']['file'][:-6]+'.'
    campaign['link'] = 'https://xavoks-oura.jo3.org/poe2/#'+('07' if ev else '06')+'/6/shopping'
    if ev:
        campaign['description'] += ' На 64-м для RB нужен камень 14 с амулетом +2, для X — 15/20. В этой связке с мечом +4 расход RB и X составляет 107 маны.'
    slot_index = {'Weapon1':0, 'Offhand1':1, 'BodyArmour1':2, 'Helm1':3, 'Gloves1':4,
                  'Boots1':5, 'Belt1':6, 'Amulet1':7, 'Ring1':8, 'Ring2':9}
    for item in campaign['inventory_slots']:
        slot = slot_index.get(item['inventory_id'])
        lo, hi = item.get('level_interval', [1,100])
        if lo < 61 or slot is None:
            continue
        gear = act['gear'] if lo==61 else maps['gear'] if lo<80 else funded['gear']
        name, _, desc, _ = gear[slot]
        if slot==1:
            desc = 'Меч командира. Нужны 44 силы и 62 ловкости. Без него сохрани связку молнии. '+desc
        if slot==0:
            desc += ' С «Благослонностью» ставь «Власть хаоса» на A и LB.'
        if hi==65 and slot in (2,9):
            desc += ' С 65-го цель — '+maps['gear'][slot][0].lower()+'.'
        item['additional_text'] = name+'\n'+desc.split(' · Набор II · ')[0].replace(' · ','\n')
    body = json.dumps(campaign,ensure_ascii=False,separators=(',',':')).encode()
    path.write_bytes(body)
    if ev:
        (site/'witch'/path.name).write_bytes(body)
