#!/usr/bin/env python3
"""Compare ordinary sword bases on identical G2 affix groups."""
import sys,pathlib,runpy,json
pob,out=map(pathlib.Path,sys.argv[1:]);sys.argv=[sys.argv[0],str(pob),str(out/'gear-v03.json')]
g=runpy.run_path(str(pathlib.Path(__file__).with_name('gear-v03.py')))
W=['LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance']
cases=[]
for kind,names in [('dual',['Messer','Machete','Imperial Sword','Sabre','Kalguuran Shortsword','Vampiric Sword']),('sword',['Lithe Blade','Greatsword','Balanced Longsword','Holy Longsword','Khanda','Flamberge','Hungering Longsword','Tyrant Blade','Ancestral Sword'])]:
 for name in names:
  affix='GlobalIncreaseMeleeSkillGemLevel' if kind=='dual' else 'LocalCriticalStrikeMultiplier'
  slots=['Weapon 1','Weapon 2'] if kind=='dual' else ['Weapon 1']
  cases.append({'kind':kind,'base':name,'items':[g['item'](slot,name,W+[affix],70) for slot in slots]})
(out/'witch-bases-v05.json').write_text(json.dumps({'cases':cases},indent=2)+'\n')
print('BASE_FIXTURES_OK',len(cases))
