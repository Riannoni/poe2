"""Publish the level 90 Storm Lich with the same tree, skill groups and items as its PoB."""
from copy import deepcopy
import json
from pathlib import Path
from xml.etree import ElementTree as ET

REPORT = Path(__file__).resolve().parents[2] / 'lab/results/v2.8'
TIPS = {
    'SkillGemChargedSlash': 'Обычной атакой накладывай шок и набирай свирепость.',
    'SkillGemSandScour': 'Удерживай X и нажми A для вращения по группе.',
    'SkillGemBladeConduit': 'Поставь клинок рядом с боссом. Обновляй землю, пока он стоит на месте.',
    'SkillGemSkewer': 'После шока удерживай LB в упор. С «Концентрацией стихий» этот удар сам не накладывает шок.',
    'SkillGemRendingDash': 'Оставь для выхода из опасной зоны.',
    'SkillGemHeraldOfThunder': 'Оставь 13-й уровень при 103 ловкости. Для активации убей врага под шоком.',
    'SkillGemTimeOfNeed': 'Вместе с «Вестником грома» и поддержками займёт 110 духа.',
    'SkillGemConvalescence': 'Вторая панель. Включай при просадке щита.',
}
SLOTS = (
    ('Weapon1', 'MoltenShortsword'), ('Offhand1', 'MoltenShortsword'),
    ('BodyArmour1', 'VileRobe'), ('Helm1', 'MagusTiara'),
    ('Gloves1', 'HandOfWisdomAndAction'), ('Boots1', 'SandswornSandals'),
    ('Belt1', 'PlateBelt'), ('Amulet1', 'StellarAmulet'),
    ('Ring1', 'AmethystRing'), ('Ring2', 'PrismaticRing'),
)


def apply_storm(site, entry, groups):
    filename = '01J-200.build'
    xml = (REPORT/'01.xml').read_bytes()
    plan = json.loads((REPORT/filename).read_bytes())
    root = ET.fromstring(xml)
    assert root.find('Build').get('level') == '90'
    spec = root.find('Tree/Spec')
    assert spec.get('ascendancyInternalId') == plan['ascendancy'] == 'Witch3'
    nodes = deepcopy(entry['peak']['nodes'][:110])
    edges = [e for e in entry['peak']['edges'] if max(e) <= 110]
    assert len(plan['passives']) == 118
    assert {node[-1] for node in nodes} <= set(map(int,spec.get('nodes').split(',')))
    attr = spec.find('Overrides/AttributeOverride')
    chosen = {int(i):label for key,label in (('strNodes','Сила'),('dexNodes','Ловкость'),('intNodes','Интеллект'))
              for i in attr.get(key).split(',')}
    jewels = {int(x.get('nodeId')):x.get('itemId') for x in spec.findall('Sockets/Socket') if x.get('itemId')!='0'}
    item_text = {x.get('id'):x.text for x in root.findall('Items/Item')}
    changes, sockets, gems = [], [], []
    for i, node in enumerate(nodes,1):
        key = node[-1]
        point = plan['passives'][i-1]
        if key in chosen and node[0] != chosen[key]:
            node[0] = chosen[key]
            changes.append((i,node[0]))
        if key in jewels:
            assert point['id'].startswith('jewel_slot') and node[0]=='Гнездо для самоцвета'
            sockets.append(i)
            first, _, tail = point['additional_text'].partition('\n')
            step, name, desc = first.split(' · ',2)
            icon = {'Сердце Колодца':'HeartOfTheWell','Изумруд':'Emerald'}[name]
            assert ('Heart of the Well' if icon=='HeartOfTheWell' else 'Emerald') in item_text[jewels[key]]
            gems.append([name,'Item'+icon,desc])
            point['additional_text'] = f'{step} · {node[0]}\n{name} · {desc}' + ('\n'+tail if tail else '')
        assert point['additional_text'].splitlines()[0] == f'Шаг {i} · {node[0]}'
    assert sockets == [76,80,110] and changes == [(i,'Интеллект') for i in (58,97,99)]
    entry['budget'] = dict(nodes=nodes, edges=edges, file=filename, profile='01-budget', spirit=35)

    groups.setdefault('Концентрация стихий','SupportInt')
    skills = []
    by_id = {s['id'].split('/')[-1]:s for s in plan['skills']}
    by_gem = {s.find('Gem').get('gemId').split('/')[-1]:s for s in root.findall('Skills/SkillSet/Skill')
              if not s.get('source') and s.get('enabled')!='false'}
    assert TIPS.keys()==by_id.keys()==by_gem.keys()
    for gem_id, tip in TIPS.items():
        native = by_id[gem_id]
        name, level, *button = native['additional_text'].split(' · ')
        gem, *links = [x for x in by_gem[gem_id].findall('Gem') if x.get('enabled')!='false']
        assert level == gem.get('level')+'/'+gem.get('quality')
        supports = [s['additional_text'] for s in native['support_skills']]
        assert len(links)==len(supports) and all(n in groups for n in supports)
        skills.append(dict(id=gem_id, name=name, key=button[0] if button else '', supports=supports,
                           tip='Камень '+level+'. '+tip))
    gear = []
    for slot, icon in SLOTS:
        item, = (x for x in plan['inventory_slots'] if x['inventory_id']==slot)
        if slot=='Offhand1':
            item['additional_text'] += ' Качество 20%, +23% скорости атаки, +57% физического урона и +136 меткости.'
        if slot=='Amulet1':
            item['additional_text'] += ' +61% регенерации маны, 17% полученного урона восполняется здоровьем.'
        text = item['additional_text']
        name, desc = text.split('\n' if '\n' in text else ' · ',1)
        gear.append([name.split(' · ')[0], 'Item'+icon, desc, slot=='Gloves1'])
    maps = entry['stages'][6]
    maps['goal'] += ' С 76-го добавь «Быстрые атаки II» в пятое гнездо A. До перехода на 01J-200 сохрани дерево прокачки.'
    entry['stages'][7] = dict(
        goal='С 90-го уровня переходи на 01J-200 при 110 очках, восьми очках Восхождения и трёх самоцветах. '
             'Проверь дерево перед сбросом. Для двух мечей с +4 к ближнему бою нужны 102 ловкости. На амулете возьми «Острый клинок».',
        clear='Включи «Вестник грома». Убей врага под шоком на A. Зажми X и нажми A для вращения.',
        boss='Поставь клинок на RB. Бей обычной A до шока, затем удерживай LB в упор. Если босс двигается, продолжай на A.',
        skills=skills, gear=gear, gems=gems)
    plan['link'] = 'https://xavoks-oura.jo3.org/poe2/#01/8/tree'
    (site/'plans'/filename).write_bytes(json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode())
    (site/'v2/budget').mkdir(exist_ok=True)
    (site/'v2/budget/01-budget.xml').write_bytes(xml)
