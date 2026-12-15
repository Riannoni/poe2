"""Third mana rune for comparing Chronomancer supports."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'v1.6/shadows/MM-02A-explode.xml'
x=ET.parse(src)
slot=x.find("Items/ItemSet/Slot[@name='Boots']")
boots=x.find("Items/Item[@id='%s']"%slot.get('itemId'))
assert 'Sandsworn Sandals' in boots.text and 'Sockets:' not in boots.text
boots.text='\n'+'\n'.join(line for line in boots.text.strip().splitlines() if not line.startswith('Energy Shield:'))+'\n'
boots.text=boots.text.replace('LevelReq: 75','Sockets: S\nRune: Greater Inspiration Rune\nLevelReq: 75').replace('Implicits: 0','Implicits: 3\n{enchant}{rune}Bonded: +20 to maximum Life\n{enchant}{rune}Bonded: +20 to maximum Mana\n{enchant}{rune}18% increased Mana Regeneration Rate')
x.write(Path(sys.argv[1])/'runes.xml',encoding='utf-8')
