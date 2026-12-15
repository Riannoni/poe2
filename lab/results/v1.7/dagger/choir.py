"""Generate the v1.6 amulet comparison on the same three-rune Chronomancer."""
import subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
w=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(here.parents[1]/'v1.6/engine/prepare.py'),str(w)],cwd=here.parents[3],check=True)
subprocess.run([sys.executable,str(here/'prepare.py'),str(w)],check=True)
src=ET.parse(w/'runes.xml')
dst=ET.parse(w/'MM-02A-top.xml')
for name in ('Helmet','Gloves','Boots'):
    def item(doc):
        slot=doc.find("Items/ItemSet/Slot[@name='%s']"%name)
        return doc.find("Items/Item[@id='%s']"%slot.get('itemId'))
    item(dst).text=item(src).text
dst.write(w/'MM-02A-top.xml',encoding='utf-8')
