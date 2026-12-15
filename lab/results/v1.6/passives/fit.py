import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
src=Path(sys.argv[1])
out=Path(sys.argv[2])
files={'MM-07B':src/'lab/results/v1.5/swords/focus/MM-07B-focus-rage.xml','MM-01B':src/'lab/results/v1.5/cycle/MM-01B-focus18.xml'}
def item(t,name):
 slot=t.find('Items/ItemSet/Slot[@name="'+name+'"]')
 return t.find('Items/Item[@id="'+slot.get('itemId')+'"]')
def disable(t,name):
 for g in t.findall('Skills/SkillSet/Skill'):
  if g.find('Gem').get('nameSpec')==name:
   g.set('enabled','false')
   return
 raise ValueError(name)
def choir(t):
 item(t,'Amulet').text="""
Rarity: UNIQUE
Choir of the Storm
Jade Amulet
Item Level: 80
Quality: 0
LevelReq: 55
Implicits: 2
Grants Skill: Level 18 Lightning Bolt
+12 to Dexterity
+75% to Lightning Resistance
Critical Hits Ignore Enemy Monster Lightning Resistance
Trigger Lightning Bolt Skill on Critical Hit
"""
def repair(t,id):
 b=item(t,'Belt')
 assert '+38% to Lightning Resistance' in b.text
 b.text=b.text.replace('+38% to Lightning Resistance','+38% to Fire Resistance')
 for n in ['Time of Need']:
  disable(t,n)
def jewel(t,id,k):
 donor=ET.parse(src/f'lab/results/v1.4/auto/{id}-practical90-aura.xml')
 s=donor.find('Tree/Spec/Sockets/Socket')
 node=s.get('nodeId')
 assert node in t.find('Tree/Spec').get('nodes').split(',') and len(t.find('Tree/Spec/Sockets'))==0
 idx=1+max(int(i.get('id')) for i in t.findall('Items/Item'))
 item=donor.find('Items/Item[@id="'+s.get('itemId')+'"]')
 item.set('id',str(idx));s.set('itemId',str(idx))
 if k!='legacy':
  item.clear()
  item.set('id',str(idx))
  em=k=='quick'
  base='Emerald' if em else 'Sapphire'
  mods={
   'quick':['10% increased Attack Damage','3% increased Attack Speed'],
   'safe':['15% increased maximum Energy Shield','15% increased Critical Damage Bonus'],
   'energy':['15% increased maximum Energy Shield','Meta Skills gain 6% increased Energy'],
   'mix':['15% increased maximum Energy Shield','10% increased Spell Damage','10% increased Mana Regeneration Rate','15% increased Critical Damage Bonus'],
   'sustain':['15% increased maximum Energy Shield','10% increased Mana Regeneration Rate'],
  }[k]
  item.text='\n'+'\n'.join((['Rarity: RARE','Field Jewel'] if k=='mix' else ['Rarity: MAGIC'])+[base,'Item Level: 80','LevelReq: 0','Implicits: 0']+mods)+'\n'
 t.find('Tree/Spec/Sockets').append(s)
 t.find('Items').insert(0,item)
def generate():
 rows=[]
 for id,src in files.items():
  for case in ['base','choir','repair','legacy','quick','safe','sustain','energy','mix']:
   t=ET.parse(src)
   if case in ('choir','repair'):choir(t)
   elif case!='base':jewel(t,id,case)
   if case=='repair':repair(t,id)
   name=f'{id}-{case}.xml'
   t.write(out/name,encoding='utf-8')
   rows.append(dict(id=id,case=case,file=name))
 (out/'cases.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':generate()
