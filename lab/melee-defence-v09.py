"""Generate ordinary ES/hybrid fixtures and preserve equal affix-group budgets."""
import sys,pathlib,runpy,json
pob,out=map(pathlib.Path,sys.argv[1:]);sys.argv=[sys.argv[0],str(pob),str(out/'gear-v03.json')]
g=runpy.run_path(str(pathlib.Path(__file__).with_name('gear-v03.py')))
fire,cold,light,chaos='FireResistance','ColdResistance','LightningResistance','ChaosResistance'
cases=[]
for cap in [70,85]:
 for mode,bases in [('es',['Sacramental Robe','Kamasan Tiara','Vaal Gloves','Sandsworn Sandals']),('hybrid',['Assassin Garb','Soaring Mask','Vaal Wraps','Quickslip Shoes'])]:
  items=[]
  for j,(slot,base) in enumerate(zip(['Body Armour','Helmet','Gloves','Boots'],bases)):
   if mode=='es':
    p=['LocalEnergyShieldPercent','LocalEnergyShield','IncreasedLife'] if j<3 else ['LocalEnergyShieldPercent','IncreasedLife','MovementVelocity']
   else:
    p=['LocalEvasionAndEnergyShield','IncreasedLife','LocalIncreasedEvasionAndEnergyShieldAndBase' if j==0 else 'LocalBaseEvasionRatingAndEnergyShield'] if j<3 else ['LocalEvasionAndEnergyShield','IncreasedLife','MovementVelocity']
   s=[fire,cold,light] if j<2 else ([fire,light,chaos] if j==2 else [cold,light,chaos])
   x=g['item'](slot,base,p+s,cap)
   # 20% armour quality in every new candidate; not equivalent to baseline cost.
   x['raw']=x['raw'].replace('Quality: 0','Quality: 20')
   items.append(x)
  cases.append({'mode':mode,'cap':cap,'items':items})
(out/'melee-defence-v09.json').write_text(json.dumps({'cases':cases},indent=2)+'\n')
print('DEFENCE09_FIXTURES',len(cases))
