#!/usr/bin/env python3
"""Life leech ring fixtures from the v0.3 affix generator, with explicit decimal range rolls."""
import sys,pathlib,runpy,json,re,decimal
pob,out=map(pathlib.Path,sys.argv[1:]);sys.argv=[sys.argv[0],str(pob),str(out/'gear-v03.json')]
g=runpy.run_path(str(pathlib.Path(__file__).with_name('gear-v03.py')))
def leechRing(slot,base,groups):
    x=g['item'](slot,base,groups,70)
    for m in x['affixes']:
        for j,s in enumerate(m['rolls']):
            if '(' in s:
                n=re.fullmatch(r'Leech \((\d+)-(\d+\.\d+)\)% of Physical Attack Damage as Life',s)
                assert n,(slot,m)
                roll=(decimal.Decimal(n[1])+decimal.Decimal(n[2]))/2
                val=roll.quantize(decimal.Decimal('.1'),rounding=decimal.ROUND_DOWN)
                line=f'Leech {val}% of Physical Attack Damage as Life'
                x['raw']=x['raw'].replace(s,line);m['rolls'][j]=line
    assert '(' not in x['raw']
    return x
P=['IncreasedLife','IncreasedMana','PhysicalDamage']
a=leechRing('Ring 1','Ruby Ring',P+['Dexterity','ManaRegeneration','LifeLeechPermyriad'])
b=leechRing('Ring 2','Sapphire Ring',P+['ChaosResistance','ManaRegeneration','LifeLeechPermyriad'])
(out/'gear-v05.json').write_text(json.dumps({'rings':[a,b]},indent=2)+'\n')
print('LEECH_FIXTURES_OK',a['raw'],b['raw'],sep='\n')
