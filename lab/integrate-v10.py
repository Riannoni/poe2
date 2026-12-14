"""Generate ordinary (no uniques, no custom mods) gear for joint v1.0 tests."""
import sys,pathlib,runpy,json
pob,out=map(pathlib.Path,sys.argv[1:]);sys.argv=[sys.argv[0],str(pob),str(out/'gear-v03.json')]
g=runpy.run_path(str(pathlib.Path(__file__).with_name('gear-v03.py')))
def item(slot,base,groups,cap):
 return g['item'](slot,base,groups,cap)
L='IncreasedLife';M='IncreasedMana';R='ManaRegeneration';C='ChaosResistance';D='Dexterity';I='Intelligence';S='Strength'
cases=[]
for cap in (70,85):
 for dmg in ('PhysicalDamage','LightningDamage'):
  for spirit in (False,True):
   items=[
    item('Ring 1','Ruby Ring',[L,M,dmg,D,I,R],cap),
    item('Ring 2','Sapphire Ring',[L,M,dmg,D,R,C],cap),
    item('Amulet','Jade Amulet',[L,M]+(['BaseSpirit'] if spirit else [])+[S,'GlobalIncreaseMeleeSkillGemLevel',R],cap),
    item('Belt','Linen Belt',[L,M,S,C,'LightningResistance'],cap),
   ]
   cases.append({'cap':cap,'dmg':dmg,'spirit':spirit,'items':items})
(out/'jewelry-v10.json').write_text(json.dumps({'cases':cases},indent=2)+'\n')
print('JEWELRY10',len(cases))
for c in cases:
 if c['cap']==85 and c['dmg']=='PhysicalDamage' and c['spirit']:
  for x in c['items']:print(x['raw'])
