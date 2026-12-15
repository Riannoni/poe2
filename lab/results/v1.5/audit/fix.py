"""Synchronise player-facing cards using active XML sets, never changing the export."""
import base64
from pathlib import Path
import re
import runpy
import xml.etree.ElementTree as ET
import zlib

LAB = Path(__file__).resolve().parents[3]
LOCAL = runpy.run_path(str(LAB/'localize-v13.py'))
WORDS = runpy.run_path(str(LAB/'ru-v14.py'))['words'].copy()
WORDS.update({
    'Molten Shortsword': 'Оплавленный короткий меч',
    '+10% to Critical Damage Bonus': '+10% к бонусу критического урона',
    'Adds 1 to 56 Lightning Damage': 'Добавляет от 1 до 56 урона от молнии',
    'Adds 3 to 56 Lightning Damage': 'Добавляет от 3 до 56 урона от молнии',
    'Causes 61% increased Stun Buildup': '61% увеличения накопления оглушения',
    'Gain 42 Mana per enemy killed': 'Восстановление 42 маны за каждого убитого врага',
    'Ignites you inflict deal Damage 19% faster': 'Наложенные вами поджоги наносят урон на 19% быстрее',
    'Leeches 6.03% of Physical Damage as Mana': '6,03% физического урона похищается в виде маны',
    'Rune: Greater Iron Rune': 'Руна — Большая руна железа',
    'Rune: Iron Rune': 'Руна железа',
    'Rune: Greater Storm Rune': 'Руна — Большая руна шторма',
    'Rune: Lesser Iron Rune': 'Руна — Малая руна железа',
    'Adds 1 to 30 Lightning Damage': 'Добавляет от 1 до 30 урона от молнии',
    'Rune: Inspiration Rune': 'Руна вдохновения',
    '8% increased Spell Damage per 10 Spirit': '8% увеличения урона от чар за каждые 10 ед. духа',
})
SLOTS = {
    'Weapon 1':'Правая рука', 'Weapon 2':'Левая рука', 'Body Armour':'Нагрудник',
    'Helmet':'Шлем', 'Gloves':'Перчатки', 'Boots':'Сапоги', 'Belt':'Пояс',
    'Amulet':'Амулет', 'Ring 1':'Кольцо 1', 'Ring 2':'Кольцо 2',
    'Flask 1':'Флакон жизни', 'Flask 2':'Флакон маны',
    'Charm 1':'Оберег 1', 'Charm 2':'Оберег 2', 'Charm 3':'Оберег 3',
}
# The order of existing actions is intentional. Only append missing manual skills.
MANUAL = {'Charged Slash','Earthrend','Sand Scour','Blade Conduit','Rending Dash',
          'Convalescence','Temporal Rift','Shock and Awe','Viper Strike','Blade of Night',
          'Shroud','Ethereal Knives','Eclipse','Shadow Assault','Despair','Enfeeble',
          'Elemental Weakness','Shadow Extraction','Intimidate','War Banner'}
def localized(text):
    text = re.sub(r'\{[^}]*\}', '', text).strip()
    if text.startswith('Rune: ') and text not in WORDS:
        return 'Руна — ' + LOCAL['tr'](text[6:])
    return WORDS.get(text, LOCAL['tr'](text))

def number(value, default=0):
    return int(value) if value not in (None, '', 'nil') else default

def name(gem, primary):
    label = localized(gem.get('nameSpec', ''))
    if gem.get('skillId') == 'ThornsPlayer':
        label = 'Шипы'
    if not label:
        raise ValueError(f'Нет имени умения {gem.get("skillId")}')
    level = number(gem.get('level'), 1)
    quality = number(gem.get('quality'))
    corruption = number(gem.get('corruptLevel'))
    if primary or level > 1 or corruption:
        label += f' · ур. {level}'
    if corruption:
        label += f' ({corruption:+d} от осквернения)'
    if quality:
        label += f' · кач. {quality}%'
    return label

def active_set(x, tag):
    node = x.find(tag)
    element = tag[:-1] + 'Set'
    return node.find(f"{element}[@id='{node.get('active'+element, '1')}']")

def xml_of(profile):
    return ET.fromstring(zlib.decompress(base64.urlsafe_b64decode(profile['code']+'===')))

def groups_of(x):
    groups, manual = [], []
    for group in active_set(x, 'Skills').findall('Skill'):
        gems = [g for g in group.findall('Gem') if g.get('enabled')!='false']
        if not gems:
            continue
        first = gems[0]
        source = group.get('source') or ''
        label = name(first, True)
        enabled = group.get('enabled')!='false'
        if enabled and first.get('nameSpec') in MANUAL:
            manual.append(label.split(' ·')[0])
        entry = dict(name=label, enabled=enabled, supports=[name(g,False) for g in gems[1:]])
        if source:
            if source == 'Thorns':
                text = 'эффект экипировки'
            elif source.startswith('Tree:'):
                text = 'от дерева'
            elif first.get('nameSpec') == 'Raise Shield':
                text = 'от щита'
            elif source.startswith('Item:'):
                text = 'от предмета'
            else:
                text = 'от оружия'
            entry.update(granted=True, name=label + ' · ' + text)
        groups.append(entry)
    return groups, manual

def item_of(slot, item):
    lines = [s.strip() for s in item.text.strip().splitlines() if s.strip() and
             not s.strip().startswith(('Variant:', 'Selected Variant:', 'Crafted:', 'Prefix:', 'Suffix:', 'Base Type Id:'))]
    rarity = lines[0]
    if rarity=='Rarity: RARE':
        lines.pop(1)
    lines = list(map(localized,lines))
    title = lines[1].split(' • ')[0]
    if rarity=='Rarity: UNIQUE' and len(lines)>2 and ':' not in lines[2]:
        title += ', ' + lines[2]
    return dict(slot=slot, name=title, raw='\n'.join(lines))

def items_of(x):
    pool = {el.get('id'):el for el in x.findall('Items/Item')}
    selected = active_set(x,'Items')
    slots = {el.get('name'):el.get('itemId') for el in selected.findall('Slot') if number(el.get('itemId'))}
    tree = x.find('Tree')
    spec = tree.findall('Spec')[number(tree.get('activeSpec'),1)-1]
    result = [item_of(name,pool[slots[key]]) for key,name in SLOTS.items() if key in slots]
    for node in spec.findall('Sockets/Socket'):
        if number(node.get('itemId')):
            result.append(item_of('Самоцвет '+node.get('nodeId'),pool[node.get('itemId')]))
    return result

def profiles(data):
    for build in data['builds']:
        for v in build['campaignProfiles']+build['variants']:
            yield build,v

REPLACEMENTS = {
    'notes': {
        'Шесть основных действий с Временной разрыв; «Оздоровление» отключено.':
            'В числе шести кнопок есть «Временной разрыв». «Оздоровление» отключено.',
        'Разрывающий рывок — запасная замена Временной разрыв.':
            'Обе кнопки перемещения доступны. Для короткой панели оставьте «Временной разрыв» или «Разрывающий рывок». Мана рассчитана для исходного порядка действий.',
    },
    'automatic': {
        '«Мрачная сделка» даёт тьму при критических ударах.':
            '«Мрачная сделка» восстанавливает 3 ед. тьмы в секунду, если вы недавно нанесли критический удар.',
        '«Вестник грома» запускается после убийства врага под шоком.':
            '«Вестник грома» усиливает следующие атаки, если вы убили врага под шоком ударом атаки без помощи вестника.',
        '«Вестник грома» требует убийства под шоком.':
            '«Вестник грома» усиливает следующие атаки, если вы убили врага под шоком ударом атаки без помощи вестника.',
        '«Зазубренная кромка» даёт осколки при извлечении проколов.':
            '«Зазубренная кромка» даёт осколки при извлечении проколов. Они добавляют физический урон атакам в ближнем бою.',
    },
}

def sync(v):
    x = xml_of(v)
    groups, manual = groups_of(x)
    active = {g['name'].split(' ·')[0] for g in groups if g['enabled']}
    actions = list(dict.fromkeys(t for t in (v.get('actions',[])+manual) if t in active))
    v.update(skills=groups, items=items_of(x), actions=actions, buttons=len(actions))
    if 'plan' in v:
        v['plan']['skills'] = [g['name']+(' — '+', '.join(g['supports']) if g['supports'] else '') for g in groups if g['enabled']]
    for field,replacements in REPLACEMENTS.items():
        if isinstance(v.get(field),str):
            for old,new in replacements.items():
                if new not in v[field]:
                    v[field]=v[field].replace(old,new)
    return v

def fix(data):
    for build,v in profiles(data):
        sync(v)
        # Some classes share a start node. The display label depends on the active class.
        starts={'ClassStart':build['className'], 'AscendClassStart':build['ascendancy']}
        replacements={}
        for node in v['tree']['nodes']+v.get('passives',[]):
            if node.get('type') in starts:
                node['name']=starts[node['type']]
                replacements[str(node['id'])]=node['name']
        for field in ('gain','refund'):
            labels=v.get('treeDelta',{}).get(field,[])
            for i,label in enumerate(labels):
                parts=label.split(' · ')
                if len(parts)>1 and parts[1] in replacements:
                    labels[i]=' · '.join([replacements[parts[1]],*parts[1:]])
    return data
