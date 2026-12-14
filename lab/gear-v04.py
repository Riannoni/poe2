#!/usr/bin/env python3
"""Build v0.4 ordinary affix fixtures from v0.3 generator; all cases use same G2 armour tier.
Usage: python3 lab/gear-v04.py POB_DIR OUT_DIR
"""
import sys,pathlib,runpy,json,copy
pob,out=map(pathlib.Path,sys.argv[1:]); out.mkdir(parents=True,exist_ok=True)
sys.argv=[sys.argv[0],str(pob),str(out/'gear-v03.json')]
g=runpy.run_path(str(pathlib.Path(__file__).with_name('gear-v03.py')))
item,profile=g['item'],g['profile']
W=['LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance']
cases=[]
# Use same per-item affix quality; two weapons are NOT the same market budget as one.
for tier,cap in [('G1',58),('G2',70),('G3',85)]:
    for base in (['Sabre','Messer','Machete','Imperial Sword'] if tier=='G2' else ['Messer']):
        cases.append(dict(case=f'dual-{base}-{tier}',tier=tier,weapon='dual',items=[item(slot,base,W,cap) for slot in ['Weapon 1','Weapon 2']]+profile('sword',cap)[1:]))
for base in ['Honed Dagger','Crescent Dagger','Ornate Knife','Plate Piercer','Spectral Kris','Midnight Dirk']:
    cases.append(dict(case='dagger-'+base,tier='G2',weapon='dagger',items=[item(slot,base,W,70) for slot in ['Weapon 1','Weapon 2']]+profile('dagger',70)[2:]))
# Lower per-item weapon quality proxy (not a price conversion).
for base in ['Messer','Sabre']:
    cases.append(dict(case='dual-'+base+'-G1weapon-G2rest',tier='G2',weapon='dual',items=[item(slot,base,W,58) for slot in ['Weapon 1','Weapon 2']]+profile('sword',70)[1:]))
# Armour-only replacements: same affix cap, preserve suffix distribution.
life='IncreasedLife'; fire='FireResistance';cold='ColdResistance';light='LightningResistance';chaos='ChaosResistance'
for label,cap in [('armourES-G2',70),('armourES-G3',85)]:
    items=[]
    for i,(slot,base) in enumerate(zip(['Body Armour','Helmet','Gloves','Boots'],['Zenith Vestments','Divine Crown','Gleaming Cuffs','Warlock Leggings'])):
        pref=['LocalArmourAndEnergyShield',life]
        if i==3:pref+=['MovementVelocity']
        elif i==0:pref+=['LocalIncreasedArmourAndEnergyShieldAndBase']
        else:pref+=['LocalBaseArmourAndEnergyShield']
        suf=[fire,cold,light] if i<2 else ([fire,light,chaos] if i==2 else [cold,light,chaos])
        items.append(item(slot,base,pref+suf,cap))
    cases.append(dict(case=label,tier=label[-2:],weapon='defence',items=items))
# Remove unsupported special multiline implicit ambiguity: retain only ordinary bases above.
(out/'gear-v04.json').write_text(json.dumps({'cases':cases},indent=2)+'\n')
print('V04_GEAR_OK',len(cases),sum(len(x['items']) for x in cases))
