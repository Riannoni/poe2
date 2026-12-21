"""Restore the two-set Lich from archived profiles and keep its active skills in sync."""
from pathlib import Path
from copy import deepcopy
import re
from xml.etree import ElementTree as ET


def tusk_pair(xml, recovery_xml=None):
    if recovery_xml is None:
        recovery_xml = (Path(__file__).resolve().parents[2] / 'lab/results/v2.8/06.xml').read_bytes()
    base = ET.fromstring(xml)
    items = base.find('Items')
    for item in items.findall('Item'):
        if '\nChaos Incarnate\n' in item.text:
            assert '100% of Physical Damage Converted to Chaos Damage' in item.text
            assert 'All Elemental Damage Converted to Chaos Damage' in item.text
            item.text = item.text.replace('\nChaos Incarnate\n', '\n')
    tusks = {i.get('id') for i in items.findall('Item') if 'Greentusk' in i.text.splitlines()}
    swap = {s.get('itemId') for s in items.findall('ItemSet/Slot')
            if s.get('name') in ('Weapon 1 Swap', 'Weapon 2 Swap')}
    assert len(tusks) == 2 and tusks == swap
    amulet = items.find("ItemSet/Slot[@name='Amulet']").get('itemId')
    assert '+3 to Level of all Melee Skills' in items.find(f"Item[@id='{amulet}']").text
    skills, = base.findall('Skills/SkillSet')
    assert skills.find("Skill/Gem[@nameSpec='Convalescence']") is None
    engage, = skills.findall("Skill/Gem[@nameSpec='Engage']")
    engage.set('level', '13')
    recovery, = ET.fromstring(recovery_xml).findall(".//Skill/Gem[@nameSpec='Convalescence']/..")
    skills.append(recovery)
    for group in skills.findall("Skill"):
        gem = group.find('Gem')
        if gem is None or group.get('source'):
            continue
        name = gem.get('nameSpec')
        sustain = name in ('Time of Need', 'Withering Presence', 'Blasphemy', 'Convalescence')
        group.attrib.update(set1='false' if name == 'Engage' else 'true',
                            set2='true' if sustain or name == 'Engage' else 'false',
                            set3='false')
    # PoB 0.26 counts its automatic on-kill group as a tenth equipped gem.
    # This profile targets a lone boss, so only that generated calculation is off.
    # The character keeps Rupture the Soul and its normal in-game explosions.
    explosion = ET.SubElement(skills, 'Skill', source='Explode', enabled='false',
                              label='On Kill Monster Explosion', includeInFullDPS='false',
                              set1='true', set2='true', set3='false')
    ET.SubElement(explosion, 'Gem', nameSpec='', skillId='EnemyExplode', enabled='true',
                  level='1', quality='0', count='1')
    # Use the tested level-90 export as the template for the shared supports.
    # Each weapon supplies its own base skill level. This group costs no gem slot.
    tested = ET.parse(Path(__file__).resolve().parents[2]/'lab/results/v3.2/07-200.xml')
    for name, support in [('Rending Dash','Rapid Attacks II'),('Blade Conduit','Magnified Area II'),('Engage','Rage III')]:
        group, = skills.findall(f"Skill/Gem[@nameSpec='{name}']/..")
        reference, = tested.findall(f"Skills/SkillSet/Skill/Gem[@nameSpec='{name}']/..")
        assert reference[-1].get('nameSpec') == support
        group.append(deepcopy(reference[-1]))
    sword = items.find("ItemSet/Slot[@name='Weapon 2']").get('itemId')
    text = items.find(f"Item[@id='{sword}']").text
    assert 'Benevolence' in text
    level = re.search(r'Grants Skill: Level (\d+) Tear Through Reality',text).group(1)
    granted, = tested.findall("Skills/SkillSet/Skill/Gem[@nameSpec='Tear Through Reality']/..")
    granted.set('source',f'Item:{sword}:Benevolence, Commander Sword')
    granted.find('Gem').set('level',level)
    skills.append(granted)
    notes = base.find('Notes')
    tip = ('Набор II, два «Зелёных бивня». На RB поставь «Наступление» 13-го уровня. '
           'С амулетом +3 получается 16. Попади по цели и проверь заряды. '
           'На X используй «Потрошение» на основной паре I. '
           'Пока зарядов нет, бей A или LB. На LT+RB поставь «Проводящий клинок», на LT+Y — «Оздоровление». '
           'В расчёте для одиночного босса выключен урон от взрывов при убийствах. Пассивка остаётся активной в игре. Бонус от парирования не учтён.')
    notes.text = notes.text.replace('Наступление на паре II, Потрошение на I.', tip).replace(
        'Комплект II для «Наступления», I для основных атак.', tip)
    assert tip in notes.text
    notes.text += ('\nНа I доступен «Прорыв сквозь реальность» от левого меча. '
                   'При необходимости нажми LT+LB перед RB. Не прерывай серию X. '
                   'Основные атаки на I, только «Наступление» на II, ауры и «Оздоровление» на обеих парах.')
    return ET.tostring(base, encoding='utf-8')
