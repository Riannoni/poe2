"""Generate three standalone level-100 plans from the checked 2.5 XML profiles.

The local endplans.json is a small extract from PoB Community 2 v0.26.0.
It contains gameId values (not internal gem IDs), inventory IDs, passive
stringIds and the extra tree coordinates/edges after the first 110 points.
A separate plan keeps the complete target visible even below level 100.
"""
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from tusk_pair import tusk_pair

REPORT = Path(__file__).resolve().parents[2] / 'lab/results/v2.5'
IDS = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
# hero key -> profile, name, public route
END_PROFILES = {
    '01': ('01J-100-mh-charge-storm', 'Грозовой лич', '01'),
    '06R': ('06RJ-100-mh-wither-event', 'Лич хаоса', '06'),
    '07': ('07-100-ma-wither-event', 'Лич потрошения', '07'),
}
NAMES = {
    'Charged Slash': 'Заряженный разрез', 'Skewer': 'Пронзание', 'Blade Conduit': 'Проводящий клинок',
    'Sand Scour': 'Песчаное очищение', 'Rending Dash': 'Разрывающий рывок',
    'Time of Need': 'Час нужды', 'Convalescence': 'Оздоровление', 'Herald of Thunder': 'Вестник грома',
    'Eviscerate': 'Потрошение', 'Engage': 'Наступление', 'Despair': 'Отчаяние',
    'Blasphemy': 'Богохульство', 'Withering Presence': 'Истощающее присутствие',
    'Lightning Attunement': 'Власть молний', 'Chaos Attunement': 'Власть хаоса',
    'Rapid Attacks II': 'Быстрые атаки II', 'Magnified Area II': 'Увеличенная область II',
    'Elemental Armament II': 'Стихийное оружие II', 'Cooldown Recovery II': 'Ускорение перезарядки II',
    'Clarity II': 'Ясность ума II', 'Close Combat II': 'Бой вплотную II', 'Culling Strike II': 'Добивание II',
    'Living Lightning II': 'Живая молния II', 'Rage II': 'Свирепость II', 'Rage III': 'Свирепость III',
    'Efficiency I': 'Эффективность I', 'Efficiency II': 'Эффективность II',
    'Prolonged Duration II': 'Продление II', 'Heightened Curse': 'Возвышенное проклятие',
    'Physical Mastery': 'Мастерство физического урона', "Esh's Radiance": 'Сияние Иш',
}
# The concise labels describe the equipped items in these XML files.
GEAR = {
    'Apex Blade': 'Мессер\nКачество 20%, уровень предмета от 82. +175% физического урона, ещё 36–62 физического и 10–225 молнии. +27% скорости атаки, 64% увеличения шанса критического удара, +4 к уровню умений ближнего боя.',
    'Benevolence': 'Благослонность · меч командира\nКачество 20%, +15% к шансу критического удара и 155–365 добавленного хаоса. Для полной конверсии оставь в левой руке первого комплекта.',
    'Greentusk': 'Зелёный бивень · алтарный меч\nКачество 20%, 10–17 физического, 13% скорости атаки и 16 ловкости. Для «Наступления» во втором комплекте.',
    'Field Helmet': 'Тиара Камасы\nКачество 20%, +72 щита, +100% щита и +175 жизни. По 44% сопротивления огню и холоду, 26% хаосу.',
    'Field Body Armour': 'Одеяние причастия\nКачество 20%, +95 щита, +108% щита и +245 жизни. По 44% сопротивления огню и молнии, 26% хаосу.',
    'Hand of Wisdom and Action': 'Длань мудрости и деяния\nПо 20 ловкости и интеллекта. 1% скорости атаки за 20 ловкости и 1–10 урона молнией к атакам за 20 интеллекта.',
    'Field Boots': 'Сандалии хранителя песков\nКачество 20%, +35% скорости передвижения, +60 щита, +100% щита и по 44% сопротивления каждой стихии.',
    'Field Belt': 'Матерчатый пояс\n+175 жизни, +120 маны, +88 щита, +36 силы, 44% сопротивления молнии и 26% хаосу. Проверь доступные ячейки оберегов.',
    'Field Amulet': 'Амулет с нефритом\nПомазание «Чакра мысли». +3 к уровню умений ближнего боя, +50 духа, +50% максимума щита, +155 жизни, +24 ко всем характеристикам, +68% регенерации маны.',
    'Field Ring 1': 'Кольцо с рубином\n+135 жизни, +175 маны, 4–70 молнии к атакам, +68% регенерации маны. Добери 26% сопротивления хаосу и 43% холоду.',
    'Field Ring 2': 'Кольцо с сапфиром\n+135 жизни, +175 маны, 4–70 молнии к атакам, +68% регенерации маны, +33 ловкости, +16% сопротивления всем стихиям.',
    'Ultimate Life Flask': 'Совершенный флакон жизни',
    'Ultimate Mana Flask': 'Совершенный флакон маны',
    'Stone Charm': 'Каменный оберег\nСрабатывает при оглушении.',
    'Thawing Charm': 'Тающий оберег\nСрабатывает при заморозке.',
    'Grounding Charm': 'Заземляющий оберег\nСрабатывает при наложении шока.',
}
RUNES = {'Perfect Storm Rune': 'Безупречная руна шторма', 'Greater Iron Rune': 'Большая руна железа'}
EMERALDS = 'Четыре изумруда. Цель на каждом — 12% урона атак, 18% урона ударами по редким и уникальным целям, 4% скорости атак и 18% увеличения бонуса критического урона.'


def _csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=';'))


def _gear(root):
    items = {i.get('id'): i.text.strip().splitlines() for i in root.findall('Items/Item')}
    slots = []
    for slot in root.findall('Items/ItemSet/Slot'):
        if slot.get('itemId') == '0':
            continue
        key, index = IDS['slots'][slot.get('name')]
        lines = items[slot.get('itemId')]
        tip = GEAR[lines[1]]
        runes = [RUNES[line[6:]] for line in lines if line.startswith('Rune: ')]
        if runes:
            tip += '\n' + ', '.join(runes) + '.'
        slots.append(dict(inventory_id=key, slot_x=index, additional_text=tip))
    assert len({(s['inventory_id'], s['slot_x']) for s in slots}) == len(slots)
    jewels = {}
    emeralds = 0
    for socket in root.findall('Tree/Spec/Sockets/Socket'):
        lines = items[socket.get('itemId')]
        name = lines[1]
        if name == 'Boss Emerald':
            assert lines[0] == 'Rarity: RARE' and lines[2] == 'Emerald'
            emeralds += 1
            continue
        if name == 'Voices':
            assert 'Allocates 4 Sinister Jewel sockets' in lines
            tip = 'Голоса · ' + EMERALDS
        elif name == 'Megalomaniac':
            assert '{enchant}Allocates Honed Blade' in lines
            other = 'Громоотвод' if '{enchant}Allocates Lightning Rod' in lines else 'Чистый хаос'
            tip = f'Мания величия · «Острый клинок» и «{other}». Эти узлы даёт самоцвет.'
        elif name == 'Heart of the Well':
            tip = 'Сердце Колодца · ' + (
                '15% дополнительного урона молнией, 8% скорости умений'
                if '8% increased Skill Speed' in lines else
                '13% дополнительного урона хаосом, 60% увеличения щита от нагрудника'
            ) + ', 12% увеличения бонуса критического урона и 3% скорости атаки.'
        else:
            assert name == 'Prism of Belief' and '+3 to Level of all Eviscerate Skills' in lines
            tip = 'Призма убеждений · +3 к уровню «Потрошения».'
        jewels[int(socket.get('nodeId'))] = tip
    assert len(jewels) == 3 and emeralds == 4
    return slots, jewels


def _route(steps, spec, graph, base, jewels):
    assert len(steps) == len(set(i for _, i in steps)) == 123
    order = {node: pos for pos, (_, node) in enumerate(steps, 1)}
    allocated = set(map(int, spec.get('nodes').split(',')))
    assert len(allocated) == 133 and allocated >= order.keys()
    # Class and Ascendancy starting points are free.
    special = {IDS['ascendancy'][str(i)] for i in allocated - order.keys()}
    ascendancy = base['passives'][-8:]
    assert special == {a['id'] for a in ascendancy} | {'witch595', 'AscendancyWitch3Start_'}
    override = spec.find('Overrides/AttributeOverride')
    for field, attr in [('strNodes','Сила'), ('dexNodes','Ловкость'), ('intNodes','Интеллект')]:
        assert {n for name, n in steps if name == attr} == set(map(int, override.get(field).split(',')))
    nodes = graph['nodes'][:110]
    assert [[name, node] for name, node in steps[:110]] == [[n[0], n[5]] for n in nodes]
    edges = [e for e in graph['edges'] if max(e) <= 110]
    for a,b in IDS['edges']:
        if a in order and b in order and max(order[a],order[b]) > 110:
            edges.append(sorted([order[a],order[b]]))
    edges.sort()
    for name, node in steps[110:]:
        pos = len(nodes) + 1
        parent = max(a for a,b in edges if b == pos)
        nodes.append([name, parent, *IDS['position'][str(node)], node])
    ordinary = []
    for pos, (name, parent, _, _, _, node) in enumerate(nodes, 1):
        assert (pos == 1 and parent == 0) or (0 < parent < pos and [parent, pos] in edges)
        lines = [f'Шаг {pos} · {name}']
        if parent and parent != pos - 1:
            lines.append(f'Ветка от шага {parent} · {nodes[parent-1][0]}')
        game = IDS['passive'][str(node)]
        assert (node in jewels) == game.startswith('jewel_slot')
        if node in jewels:
            lines.append(jewels[node])
        if name == 'Истощающее расщепление':
            lines.append('Подойди к цели с «Истощающим присутствием». Постепенный урон отключён.')
        ordinary.append(dict(id=game, weapon_set=0, additional_text='\n'.join(lines)))
    assert [p['id'] for p in ordinary[:110]] == [p['id'] for p in base['passives'][:110]]
    assert len({p['id'] for p in ordinary + ascendancy}) == 131
    return dict(nodes=nodes, edges=edges), ordinary + ascendancy


def _skills(root, key, row):
    evade = key == '07'
    storm = key == '01'
    buttons = {'Charged Slash':'A', 'Skewer':'LB', 'Rending Dash':'Y', 'Sand Scour':'X',
             'Eviscerate':'X', 'Engage':'RB', 'Blade Conduit':'LT+RB' if evade else 'RB',
             'Convalescence':'LT+Y' if evade else ''}
    comments = {
        'Charged Slash': f"С предметами уровень {row['A уровень']}. " + (
            'На боссе бей без стойки.' if storm else 'Начни бой с A для шанса шока от «Сияния Иш».'),
        'Skewer': 'Камень 7 для сближения.' if storm else (
            f"С предметами уровень {row['LB уровень']}. Для серий в упор оставь «Эффективность II» пятой."),
        'Rending Dash': 'Сохрани для отхода.' if not evade else 'Добивание даёт заряды. Сохрани рывок для отхода при угрозе.',
        'Sand Scour': 'Для вращения удерживай X и нажми A.',
        'Time of Need': 'Включи вместе с «Вестником грома».' if storm else 'Сохрани вместе с обеими аурами.',
        'Convalescence': 'Вторая панель. Восстанови щит при просадке.',
        'Herald of Thunder': 'Используй при зачистке.',
        'Eviscerate': 'На комплекте I. С вещами, мастерством и «Призмой» уровень 31. Начинай X после получения зарядов.',
        'Engage': 'Только комплект II, два «Зелёных бивня». Камень 13 и +3 от амулета. После попадания дождись зарядов и нажми X один раз.',
        'Blade Conduit': ('Только комплект I. ' if evade else '') + 'Поставь заряженную землю в упор, когда цель остановится.',
        'Withering Presence': 'Оставайся рядом с целью. Пять интервалов в модели занимают около 7,1 с.',
    }
    active = {}
    file_rows = {}
    manual = ''
    for group in root.findall('Skills/SkillSet/Skill'):
        if group.get('source') or group.get('enabled') == 'false':
            continue
        gems = [g for g in group.findall('Gem') if g.get('enabled') != 'false']
        name, *supports = [g.get('nameSpec') for g in gems]
        assert name not in active and len(supports) == len(set(supports)) <= 5
        tags = [NAMES[s] for s in supports]
        button = buttons.get(name, '')
        skill = name
        tip = 'Камень ' + gems[0].get('level') + '/' + gems[0].get('quality') + '. '
        if name == 'Blasphemy':
            # GGG Build Planner v1 cannot import meta gems. Keep the curse
            # craftable and spell out its complete group in both places.
            assert supports == ['Despair'] + (['Heightened Curse'] if evade else [])
            assert all((g.get('level'),g.get('quality')) == ('20','20') for g in gems[:2])
            manual = 'Вручную вложи «Отчаяние» 20/20' + (' и «Возвышенное проклятие»' if evade else '') + ' в «Богохульство» 20/20. Включи ауру.'
            tip += manual
            skill, supports = 'Despair', []
        else:
            tip += comments[name]
        active[name] = dict(name=NAMES[name], key=button, supports=tags, tip=tip,
                            id=IDS['gems'][name].split('/')[-1])
        title = NAMES[skill] + (' · ' + button if button else '')
        linked = [dict(id=IDS['gems'][t], additional_text=NAMES[t]) for t in supports]
        assert all('/SupportGem' in g['id'] for g in linked)
        file_rows[name] = dict(id=IDS['gems'][skill], additional_text=title + ' · ' + tip,
                               support_skills=linked)
    order = ['Charged Slash','Sand Scour','Eviscerate','Engage','Blade Conduit','Skewer','Rending Dash',
             'Herald of Thunder','Blasphemy','Withering Presence','Time of Need','Convalescence']
    names = [name for name in order if name in active]
    assert set(names) == set(active)
    assert len(names) + int(bool(manual) and not evade) == int(row['Мест умений']) <= 9
    assert (not storm) == ('Withering Presence' in names) == bool(manual)
    assert ('Time of Need' in names) != evade
    assert ('Convalescence' in names) == (storm or evade)
    return [active[n] for n in names], [file_rows[n] for n in names], manual


def make_endplans(site, heroes, *, report=REPORT):
    """Call after 01J, 06RJ and 07 have their maps plans. Return graph and skill rows by hero."""
    directory = Path(site) / 'plans'
    summary = {r['Профиль']: r for r in _csv(report / 'summary.csv')}
    trees = {}
    for step in _csv(report / 'trees.csv'):
        path = trees.setdefault(step['Вариант'], [])
        assert int(step['Шаг']) == len(path)+1
        path.append((step['Узел'], int(step['ID'])))
    routes, pending = {}, {}
    for key, (profile, title, public) in END_PROFILES.items():
        code = profile.split('-')[0] + '-max'
        row = summary[profile]
        assert [int(row[k]) for k in ('Уровень','Пассивки','Восхождение')] == [100,123,8]
        body = (report / 'PoB' / (profile+'.xml')).read_bytes()
        root = ET.fromstring(tusk_pair(body) if key=='07' else body)
        assert root.find('Build').get('level') == '100'
        spec = root.find('Tree/Spec')
        assert spec.get('ascendancyInternalId') == 'Witch3'
        source = json.loads((directory / heroes[key]['respec']).read_bytes())
        assert source['ascendancy'] == 'Witch3'
        slots, jewels = _gear(root)
        graph, passives = _route(trees[row['Порядок дерева']], spec, heroes[key[:2]]['maps'], source, jewels)
        graph['skills'], skills, manual = _skills(root, key, row)
        rotation = {
            '01': 'Два мессера. На группах X → A. На боссе поставь RB, бей A без стойки. LB для сближения.',
            '06R': 'Мессер и «Благослонность». На группах X → A. На боссе RB, затем A и серия LB в упор. Сними «Оздоровление».',
            '07': 'На II два «Зелёных бивня», только RB. «Оздоровление» на LT+Y включи в обоих наборах. На I мессер и «Благослонность», кнопки X, A, LB, Y и LT+RB. Попади RB, дождись зарядов и нажми X. Сними «Час нужды».',
        }[key]
        if manual:
            rotation += ' ' + manual + ' Добавь «Истощающее присутствие» с «Продлением II» и «Ясностью ума II».'
        socket_names = [str(i)+' · '+jewels[n[5]].split(' · ')[0] for i,n in enumerate(graph['nodes'],1) if n[5] in jewels]
        description = 'Уровень 100 · 123 обычных очка и 8 Восхождения. ' + rotation + ' Гнёзда по шагам — ' + ', '.join(socket_names) + '. Держи ману выше 35%.'
        plan = dict(name=f'{code} · {title} · 100', author=source['author'], ascendancy='Witch3',
                    link=f'https://xavoks-oura.jo3.org/poe2/#{public}/9/tree',
                    description=description, skills=skills, passives=passives, inventory_slots=slots)
        body = json.dumps(plan, ensure_ascii=False, separators=(',',':')).encode('utf-8')
        dest = directory / (code+'.build')
        if dest.exists():
            if dest.read_bytes() != body:
                raise FileExistsError(dest)
        else:
            pending[dest] = body
        routes[key] = graph
    for dest, body in pending.items():
        with dest.open('xb') as stream:
            stream.write(body)
    return routes
