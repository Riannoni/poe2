"""Only the Chronomancer explosion variant needs extra mana regeneration."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'v1.5/cycle/MM-02A-focus18.xml'
x=ET.parse(src)
slot=x.find("Items/ItemSet/Slot[@name='Helmet']")
crown=x.find("Items/Item[@id='%s']"%slot.get('itemId'))
assert 'Crown of Eyes' in crown.text and 'Sockets:' not in crown.text
crown.text='\n'+'\n'.join(line for line in crown.text.strip().splitlines() if not line.startswith('Energy Shield:'))+'\n'
crown.text=crown.text.replace('LevelReq: 45','Sockets: S\nRune: Greater Inspiration Rune\nLevelReq: 45').replace('Implicits: 0','Implicits: 3\n{enchant}{rune}Bonded: +20 to maximum Life\n{enchant}{rune}Bonded: +20 to maximum Mana\n{enchant}{rune}18% increased Mana Regeneration Rate')
slot=x.find("Items/ItemSet/Slot[@name='Gloves']")
gloves=x.find("Items/Item[@id='%s']"%slot.get('itemId'))
assert 'Vaal Gloves' in gloves.text and 'Sockets:' not in gloves.text
gloves.text='\n'+'\n'.join(line for line in gloves.text.strip().splitlines() if not line.startswith('Energy Shield:'))+'\n'
gloves.text=gloves.text.replace('LevelReq: 75','Sockets: S\nRune: Greater Inspiration Rune\nLevelReq: 75').replace('Implicits: 0','Implicits: 3\n{enchant}{rune}Bonded: +20 to maximum Life\n{enchant}{rune}Bonded: +20 to maximum Mana\n{enchant}{rune}18% increased Mana Regeneration Rate')
x.write(Path(sys.argv[1])/'crown.xml',encoding='utf-8')
