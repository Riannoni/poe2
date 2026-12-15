# Take only the one-rune helmet from the already audited two-rune profile.
from pathlib import Path
import xml.etree.ElementTree as ET
import sys
results = Path(__file__).resolve().parents[2]
base = ET.parse(results/'v1.5/cycle/MM-02A-focus18.xml')
two = ET.parse(results/'v1.6/shadows/MM-02A-explode.xml')

def crown(doc):
    slot = doc.find("Items/ItemSet/Slot[@name='Helmet']")
    item = doc.find("Items/Item[@id='%s']" % slot.get('itemId'))
    assert 'Crown of Eyes' in item.text
    return item

assert 'Rune: Greater Inspiration Rune' in crown(two).text
assert 'Rune:' not in crown(base).text
crown(base).text = crown(two).text
base.write(Path(sys.argv[1])/'crown.xml', encoding='utf-8')
