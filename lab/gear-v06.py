#!/usr/bin/env python3
"""Weapon-tier sensitivity, not market prices. Use pinned ordinary affix generator."""
import json,sys,pathlib,runpy
pob,out=map(pathlib.Path,sys.argv[1:]);sys.argv=[sys.argv[0],str(pob),str(out/'gear-v03.json')]
g=runpy.run_path(str(pathlib.Path(__file__).with_name('gear-v03.py')))
W=['LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance']
cases=[]
for kind,base in [('dagger','Honed Dagger'),('dual','Messer'),('sword','Greatsword')]:
 slots=['Weapon 1'] if kind=='sword' else ['Weapon 1','Weapon 2']
 for label,cap,groups,quality in [('entry',58,W,0),('common',70,W,0),('crit',70,W+['LocalCriticalStrikeMultiplier'],0),('top-crit',85,W+['LocalCriticalStrikeMultiplier'],20)] + ([] if kind=='sword' else [('level',70,W+['GlobalIncreaseMeleeSkillGemLevel'],0),('top-level',85,W+['GlobalIncreaseMeleeSkillGemLevel'],20),('asymmetric',70,W+['GlobalIncreaseMeleeSkillGemLevel'],0)]):
  items=[]
  for j,slot in enumerate(slots):
   usecap=58 if label=='asymmetric' and j else cap
   usegroups=W if label=='asymmetric' and j else groups
   item=g['item'](slot,base,usegroups,usecap)
   item['raw']=item['raw'].replace('Quality: 0',f'Quality: {quality}');item['quality']=quality
   items.append(item)
  cases.append({'kind':kind,'case':label,'items':items})
for base in ['Honed Dagger','Spectral Kris','Midnight Dirk','Ornate Knife','Plate Piercer','Crescent Dagger']:
 for suffix in ['MaximumDarkness','GlobalIncreaseMeleeSkillGemLevel']:
  items=[g['item'](slot,base,W+[suffix],70) for slot in ['Weapon 1','Weapon 2']]
  cases.append({'kind':'dagger','case':'darkness-'+base+'-'+suffix,'items':items})
(out/'gear-v06.json').write_text(json.dumps({'cases':cases},indent=2)+'\n')
print('GEAR06',len(cases),sum(len(c['items']) for c in cases))
