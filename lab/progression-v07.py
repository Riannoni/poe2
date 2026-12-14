#!/usr/bin/env python3
"""Level-constrained ordinary gear and gem-tier fixtures; not a trade basket."""
import json,sys,pathlib,re,runpy,xml.etree.ElementTree as ET
pob,out=map(pathlib.Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
sys.argv=[sys.argv[0],str(pob),str(out/'gear-v03.json')]
g=runpy.run_path(str(pathlib.Path(__file__).with_name('gear-v03.py')))
baseinfo={}
for f in (pob/'src/Data/Bases').glob('*.lua'):
 for b in re.findall(r'itemBases\[.*?\] = \{(.*?)\n\}',f.read_text(),re.S):
  n=re.search('name = "([^"]+)"',b); req=re.search(r'req = \{(.*?)\}',b)
  if n:
   baseinfo[n[1]]=int((re.search(r'level = (\d+)',req[1]) or [0,1])[1]) if req else 1
# Stage ends, completed permanent rewards; conservative skill/uncut support tiers.
stages=[
 dict(id='start',act=1,level=5,points=4,asc=0,gem=2,supportTier=1,slots=2,cap=5,penalty=0,enemy=5,weapon=['Crone Knife','Broadsword','Bastard Sword'],armour=['Hermit Garb','Hewn Mask','Gauze Wraps','Frayed Shoes']),
 dict(id='A1',act=1,level=15,points=18,asc=0,gem=5,supportTier=1,slots=2,cap=12,penalty=0,enemy=15,weapon=['Simple Dagger','Sanctuary Sword','Vampiric Longsword'],armour=['Waxed Jacket','Face Mask','Gauze Wraps','Frayed Shoes']),
 dict(id='A2',act=2,level=31,points=38,asc=2,gem=8,supportTier=2,slots=2,cap=27,penalty=-10,enemy=31,weapon=['Engraved Knife','Sickle Sword','Arced Blade'],armour=['Wayfarer Jacket','Veiled Mask','Linen Wraps','Threaded Shoes']),
 dict(id='A3',act=3,level=45,points=56,asc=4,gem=11,supportTier=3,slots=3,cap=41,penalty=-20,enemy=45,weapon=['Bloodletting Dagger','Treasured Blade','Saw Blade'],armour=["Scalper's Jacket",'Tribal Mask','Spiral Wraps','Hunting Shoes']),
 dict(id='A4',act=4,level=53,points=68,asc=4,gem=13,supportTier=4,slots=3,cap=48,penalty=-30,enemy=53,weapon=['Phantom Kris','Kopis','Claymore'],armour=['Ascetic Garb','Solid Mask','Buckled Wraps','Steelpoint Shoes']),
 dict(id='A5',act=5,level=60,points=79,asc=4,gem=14,supportTier=5,slots=3,cap=55,penalty=-40,enemy=60,weapon=['Charged Dirk','Falchion','Regalia Longsword'],armour=['Monastic Garb','Shaded Mask','Furtive Wraps','Velour Shoes']),
 dict(id='A6',act=6,level=65,points=86,asc=4,gem=15,supportTier=5,slots=3,cap=60,penalty=-60,enemy=64,weapon=['Cinquedea','Dark Blade','Dread Longsword'],armour=['Reckoner Jacket','Death Mask','Utility Wraps','Bladed Shoes']),
 dict(id='M75',act=7,level=75,points=96,asc=6,gem=17,supportTier=5,slots=4,cap=70,penalty=-60,enemy=75,weapon=['Honed Dagger','Machete','Greatsword'],armour=['Assassin Garb','Soaring Mask','Vaal Wraps','Quickslip Shoes']),
]
def item(slot,base,groups,cap,level):
 allowed=[k for k in groups if any(m['group']==k and m['level']<=cap and g['weight'](m,base)>0 for m in g['mods'])]
 x=g['item'](slot,base,allowed,cap)
 assert baseinfo[base]<=level,(slot,base,level,baseinfo[base])
 x['ilvl']=level;x['raw']=x['raw'].replace('Item Level: 85',f'Item Level: {level}')
 # legal required mod level; unsupported decimal ranges aren't submitted.
 assert all(m['level']<=level for m in x['affixes'])
 x['omittedGroups']=[k for k in groups if k not in allowed]
 return x
W=['LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedAttackSpeed']
extra=['LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalCriticalStrikeChance']
life='IncreasedLife';mana='IncreasedMana'; fire='FireResistance';cold='ColdResistance';light='LightningResistance';chaos='ChaosResistance'
for s in stages:
 lv=s['level'];cap=s['cap'];add=lambda slot,b,gr:item(slot,b,gr,cap,lv)
 armour=[]
 for slot,b,res in zip(['Body Armour','Helmet','Gloves','Boots'],s['armour'],[[fire,cold],[cold,light],[fire,light],[fire,light]]):
  pre=['LocalEvasionAndEnergyShield',life] if slot!='Boots' else ['MovementVelocity',life]
  if lv>=45:res=res+[chaos] if slot=='Gloves' or slot=='Boots' else res+[light if slot=='Body Armour' else fire]
  armour.append(add(slot,b,pre+res))
 for j,b in enumerate(['Ruby Ring','Sapphire Ring'] if lv>=15 else ['Iron Ring']):
  gr=[life,mana,'Dexterity','ManaRegeneration']
  if lv>=31:gr+=['Intelligence'] if j==0 else [chaos]
  if lv>=65:gr+=['PhysicalDamage']
  armour.append(add('Ring '+str(j+1),b,gr))
 armour.append(add('Belt','Linen Belt',[life,mana,'Strength',chaos,light] if lv>=31 else [life,mana,fire]))
 s['cases']=[]
 for k,b in zip(['dagger','dual','sword'],s['weapon']):
  for mode in ['entry','improved']:
   wg=W if mode=='entry' else W+extra
   if mode=='improved' and lv>=65 and k!='sword':wg+=['GlobalIncreaseMeleeSkillGemLevel']
   if mode=='improved' and lv>=65 and k=='sword':wg+=['LocalCriticalStrikeMultiplier']
   items=[add(slot,b,wg) for slot in (['Weapon 1'] if k=='sword' else ['Weapon 1','Weapon 2'])]
   if lv>=8:
    amulet=add('Amulet','Jade Amulet' if k=='dagger' else 'Amber Amulet',[life,mana,'Strength','Dexterity','Intelligence'] if lv<45 else [life,mana,'Strength','Dexterity','ManaRegeneration'])
    items+=armour+[amulet]
   else:items+=armour
   s['cases'].append(dict(kind=k,mode=mode,items=items))
# Build connected progression from native final node sets; original tree order is priority.
root=pathlib.Path(__file__).resolve().parents[1]
variants=[]
ids=['MM-01B','MM-02A','MM-03A','MM-03B','MM-06B','MM-07A','MM-07B']
for id in ids:
 rev=5 if id.startswith('MM-07') else 4
 t=ET.parse(root/f'pob/v0.{rev}/{id}.xml')
 spec=t.find('.//Spec')
 asc='Lich' if id in ['MM-01B','MM-07A','MM-07B'] else 'Stormweaver' if id=='MM-06B' else 'Chronomancer'
 ascids=([33141,33570,51142,26085,36696,28431,20772,2877] if asc=='Lich' else [49759,2857,7998,39640,64789,8867,7246,39204] if asc=='Stormweaver' else [43128,10731,18678,28153,63002,26638,27990,49049])
 kind='dagger' if id in ('MM-01B','MM-02A') else 'sword' if id in ('MM-03A','MM-07A') else 'dual'
 tree=json.load(open(root/f'trees/{("MM-01" if id=="MM-01B" else "MM-02" if id=="MM-02A" else "MM-03")}.json'))
 final=set(map(int,spec.attrib['nodes'].split(',')))-set(ascids)-{23710,22147,40721,54447}
 assert len(final)==110,(id,len(final))
 order=[int(n['hash']) for n in tree['order'] if int(n['hash']) in final]
 order+=sorted(final-set(order))
 variants.append(dict(id=id,asc=asc,kind=kind,ascids=ascids,order=order))
gems={}
for b in re.split(r'^\t\["',(pob/'src/Data/Gems.lua').read_text(),flags=re.M):
 n=re.search('name = "([^"]+)"',b);tier=re.search(r'\bTier = (\d+)',b);typ=re.search('gemType = "([^"]+)"',b);family=re.search('gemFamily = "([^"]+)"',b)
 if n and tier and typ:gems[n[1]]={'tier':int(tier[1]),'type':typ[1],'family':family[1] if family else n[1]}
(out/'progression-fixtures.json').write_text(json.dumps(dict(stages=stages,variants=variants,gems=gems),ensure_ascii=False,indent=2)+'\n')
print('FIXTURES07',len(stages),len(variants),sum(len(s['cases']) for s in stages))
