"""Generate the focus test on the Chronomancer with the exact same purchased items."""
from pathlib import Path
import xml.etree.ElementTree as ET
import sys

root = Path(__file__).resolve().parents[1]
src = root.parent / 'v1.4'
scratch = Path(sys.argv[1])
a = ET.parse(src/'gear/entry/MM-02A-90.xml')
b = ET.parse(src/'solo/MM-01B-better18.xml')
at = list(a.getroot()).index(a.find('Items'))
a.getroot().remove(a.find('Items'))
a.getroot().insert(at,b.find('Items'))
a.find('.//SkillSet').append(next(sk for sk in b.findall('.//Skill') if sk.find('Gem') is not None and
                                 sk.find('Gem').get('nameSpec')=='Blasphemy'))
a.write(scratch/'MM-02A-focus.xml',encoding='utf-8')
