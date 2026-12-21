"""Generate one-pair Lich profiles without changing the historical PoB snapshots."""
from xml.etree import ElementTree as ET


def single_pair(xml):
    root = ET.fromstring(xml)
    items = root.find('Items')
    # Earlier profiles carry the keystone name alongside its two explicit
    # effects. PoB 0.26.0 recognises only those effects.
    for item in items.findall('Item'):
        if '\nChaos Incarnate\n' in item.text:
            assert '100% of Physical Damage Converted to Chaos Damage' in item.text
            assert 'All Elemental Damage Converted to Chaos Damage' in item.text
            item.text = item.text.replace('\nChaos Incarnate\n', '\n')
    old = [item for item in items.findall('Item') if 'Greentusk' in item.text.splitlines()]
    swap = [s for s in items.findall('ItemSet/Slot') if s.get('name') in ('Weapon 1 Swap', 'Weapon 2 Swap')]
    assert len(old) == 2 and {i.get('id') for i in old} == {s.get('itemId') for s in swap}
    for item in old:
        items.remove(item)
    for slot in swap:
        slot.set('itemId', '0')

    group, = root.findall(".//Skill/Gem[@nameSpec='Engage']/..")
    group.attrib.update(enabled='false', set1='true', set2='false', set3='false')
    for gem in group.findall('Gem'):
        group.remove(gem)
    gem = ET.SubElement(group, 'Gem', nameSpec="Sniper's Mark", level='7', quality='0',
                        enabled='true', count='1', enableGlobal1='true', enableGlobal2='true',
                        gemId='Metadata/Items/Gems/SkillGemSnipersMark',
                        variantId='SnipersMark', skillId='SnipersMarkPlayer')
    ET.SubElement(gem, 'StatSetIndex', grantedEffect='SnipersMarkPlayer', index='1')

    notes = root.find('Notes')
    tip = ('Одна пара мечей. Бей A или LB, ставь клинок на RB. Добивание через Y даёт заряды ярости. '
           'Нажимай X только при наличии хотя бы одного заряда. На боссе по желанию поставь '
           '«Метку снайпера» 7 через LT+RB. Крит A или LB по отмеченной уникальной цели даёт три заряда. '
           'Без зарядов продолжай бить A или LB. В PoB метка выключена, чтобы её разовый бонус к криту не завышал постоянный урон.')
    notes.text = notes.text.replace('Наступление на паре II, Потрошение на I.', tip).replace(
        'Комплект II для «Наступления», I для основных атак.', tip)
    assert tip in notes.text
    return ET.tostring(root, encoding='utf-8')
