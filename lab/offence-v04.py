#!/usr/bin/env python3
"""Generate controlled offensive jewellery and weapon variants from pinned ordinary affixes."""
import sys,pathlib,runpy,json,copy,re
pob,out=map(pathlib.Path,sys.argv[1:]);sys.argv=[sys.argv[0],str(pob),str(out/'gear-v03.json')]
g=runpy.run_path(str(pathlib.Path(__file__).with_name('gear-v03.py')))
item,profile=g['item'],g['profile']
W=['LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance']
life='IncreasedLife';mana='IncreasedMana';flat='PhysicalDamage';dex='Dexterity';intel='Intelligence';stren='Strength';regen='ManaRegeneration';chaos='ChaosResistance';melee='GlobalIncreaseMeleeSkillGemLevel';crit='LocalCriticalStrikeMultiplier'
def add(slot,base,groups):return item(slot,base,groups,70)
def jewelry(flat_damage=False,regen2=False,amulet=False):
    a=add('Ring 1','Ruby Ring',[life,mana]+([flat] if flat_damage else [])+[dex,intel,regen])
    b=add('Ring 2','Sapphire Ring',[life,mana]+([flat] if flat_damage else [])+[dex,regen if regen2 else intel,chaos])
    result=[a,b]
    if amulet:result.append(add('Amulet','Jade Amulet',[life,mana,stren,melee,regen]))
    return result
def rescap():
    body=copy.deepcopy(profile('dagger',70)[2])
    for m in body['affixes']:
        if m['group'] in ('FireResistance','ColdResistance'):
            old=m['rolls'][0]; new=re.sub(r'\((\d+)-(\d+)\)',lambda x:x[2],m['templates'][0])
            assert old!=new
            body['raw']=body['raw'].replace(old,new);m['rolls']=[new]
    return [body]
cases=[]
for kind,base in [('dagger','Honed Dagger'),('dual','Messer'),('sword','Lithe Blade')]:
    slots=['Weapon 1'] if kind=='sword' else ['Weapon 1','Weapon 2']
    weapons=lambda suffix:[add(slot,base,W+[suffix]) for slot in slots]
    for label,items in [
        ('rescap',rescap()),
        ('weapon-crit',weapons(crit)+rescap()),
        ('flat-rings',jewelry(True)+rescap()),
        ('flat-regen-amulet',jewelry(True,True,True)+rescap()),
        ('crit-flat-regen-amulet',weapons(crit)+jewelry(True,True,True)+rescap()),
    ]:
        cases.append(dict(kind=kind,case=label,items=items))
    if kind!='sword':
        for label,items in [('weapon-level',weapons(melee)+rescap()),('level-flat-regen-amulet',weapons(melee)+jewelry(True,True,True)+rescap())]:
            cases.append(dict(kind=kind,case=label,items=items))
(out/'offence-v04.json').write_text(json.dumps({'cases':cases},indent=2)+'\n')
print('OFFENCE_FIXTURES_OK',len(cases),sum(len(c['items']) for c in cases))
