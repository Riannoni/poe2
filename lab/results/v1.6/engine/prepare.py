"""Prepare native level-90 tests with unchanged trees."""
import sys,copy,xml.etree.ElementTree as ET
from pathlib import Path
w=Path(sys.argv[1])
root=Path('lab/results')
a=ET.parse(root/'v1.4/solo/MM-01B-better18.xml')
b=ET.parse(root/'v1.5/cycle/MM-02A-focus18.xml')
for name,base in [('MM-01B',a),('MM-02A',b)]:
 for case in ('base','meta','choir','combo','pin','top','plain'):
  d=copy.deepcopy(base)
  ss=d.find('.//SkillSet')
  for group in list(ss):
   gem=group.find('Gem')
   if gem is None:continue
   n=gem.get('nameSpec')
   if group.get('source')=='Default Attack':group.set('enabled','false')
   if case not in ('base','plain') and n in ('Eclipse','Grim Bargain'):ss.remove(group)
   elif case=='meta' and n in ('Convalescence','Jagged Edge'):ss.remove(group)
   elif case=='combo' and n in ('Convalescence','Jagged Edge','Time of Need'):ss.remove(group)
   elif case=='choir' and n=='Time of Need':
    pass
  if case in ('choir','combo','pin','top'):
   it=d.find('Items')
   am=it.find("Item[@id='42']")
   am.clear();am.set('id','42')
   am.text="""Rarity: UNIQUE
Choir of the Storm
Jade Amulet
Variant: Pre 0.4.0
Variant: Current
Selected Variant: 2
Item Level: 80
Quality: 0
LevelReq: 55
Implicits: 2
Grants Skill: Level 18 Lightning Bolt
+12 to Dexterity
+66% to Lightning Resistance
Critical Hits Ignore Enemy Monster Lightning Resistance
Trigger Lightning Bolt Skill on Critical Hit"""
   if case=='top':am.text=am.text.replace('Level 18 Lightning','Level 20 Lightning')
   belt=it.find("Item[@id='44']")
   belt.text=belt.text.replace('+38% to Lightning Resistance','+33% to Fire Resistance')
   if name=='MM-02A':belt.text=belt.text.replace('+26 to Strength','+34 to Strength')
  d.write(w/f'{name}-{case}.xml',encoding='utf-8')
