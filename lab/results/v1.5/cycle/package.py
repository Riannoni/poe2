"""Export audited profiles and verify the evidence used by the cycle comparison."""
from pathlib import Path
import gzip
import json
import hashlib
import shutil
import xml.etree.ElementTree as ET
import sys
import subprocess

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
SRC=HERE.parents[1]/'v1.4'
scratch=Path(sys.argv[1])
expected={'MM-01B','MM-02A'}
subprocess.run([sys.executable,str(LAB/'validate-reimport-audit-v11.py'),str(scratch/'audit.json'),
                '--ids',','.join(sorted(expected))],check=True)
results=json.loads((scratch/'audit.json').read_bytes())['results']
assert all(r['warnings']==0 for r in results)
for name in ('trials','finalstats','audit','rage'):
    raw=(scratch/(name+'.json')).read_bytes()
    assert str(scratch.resolve()).encode() not in raw
    (HERE/(name+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
trials=json.loads((scratch/'trials.json').read_bytes())
summary=[]
for rec in json.loads((scratch/'finalstats.json').read_bytes()):
    k=rec['id']
    m=rec['metrics']
    c=rec['resource']
    selected=trials[k+'-focus']['trials'][rec['profile']]
    assert selected['valid'] and c['valid'] and selected['net']>=20
    assert abs(m['TotalDPS']-selected['strike']['TotalDPS'])<.001
    assert abs(m['SpiritUnreserved']-1)<.001
    path=scratch/rec['file']
    w=ET.parse(path)
    saved={s.get('stat'):s.get('value') for s in w.findall('Build/PlayerStat')}
    assert float(saved['TotalDPS'])==m['TotalDPS']
    assert all(m[key+'Resist']==75 for key in ['Fire','Cold','Lightning','Chaos'])
    assert m['HitChance']>=99
    active={g.find('Gem').get('nameSpec'):g for g in w.findall('.//Skill')
            if g.get('enabled')!='false' and g.find('Gem') is not None}
    gems=active['Shadow Assault'].findall('Gem')
    assert len(gems)==5 and gems[0].get('level')=='18'
    assert [g.get('nameSpec') for g in gems[1:]]==rec['supports']
    assert [g.get('level') for g in active['Blasphemy'].findall('Gem')][:2]==['18','18']
    # Preserve the exact gear in the baseline, including rune lines.
    def items(e):
        t=e.find('Items')
        mapping={x.get('id'):x.text.strip() for x in t.findall('Item')}
        return {s.get('name'):mapping[s.get('itemId')] for s in t.findall('.//Slot') if s.get('itemId') in mapping}
    assert items(w)==items(ET.parse(SRC/'solo/MM-01B-better18.xml'))
    assert set(w.find('.//Spec').get('nodes').split(','))==set(ET.parse(SRC/('gear/entry/'+k+'-90.xml')).find('.//Spec').get('nodes').split(','))
    lich=k=='MM-01B'
    label='Фокус и повторный удар' if lich else 'Фокус и быстрые атаки'
    notes=('«Крещендо II» вместо «Быстрых атак II». Если вторая волна не попадает, верните «Быстрые атаки II».'
           if lich else '«Быстрые атаки II» вместо «Эффективности II». Верните «Эффективность II», если не хватает маны.')
    v=dict(buildId=k,level=90,file=path.name,label=label,dps=m['TotalDPS'],es=m['EnergyShield'],
           life=m['Life'],mana=m['Mana'],physMaxHit=m['PhysicalMaximumHitTaken'],
           eleMaxHit=min(m[e+'MaximumHitTaken'] for e in ('Fire','Cold','Lightning')),
           netMana=c['netAfterUtility'],hitChance=m['HitChance'],
           resists={e.lower():m[e+'Resist'] for e in ('Fire','Cold','Lightning','Chaos')},
           spirit=dict(total=m['Spirit'],unreserved=m['SpiritUnreserved']),
           sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
           openingMana=c['manaAfterZeroRecoveryBurst'],manaCost=m['ManaCost'],
           manaPerSecond=m['ManaPerSecondCost'],manaRegen=m['ManaRegenRecovery'],
           attributes={key.lower():[m[key],m['Req'+key]] for key in ('Str','Dex','Int')},
           notes=notes+' На цели действует «Отчаяние». В цифру основной атаки не входят рывки теней.',
           buttons=len(c['boundActions']))
    summary.append(v)
    shutil.copyfile(path,HERE/path.name)
assert len(summary)==2 and {r['buildId'] for r in summary}==expected
(HERE/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
subprocess.run([sys.executable,str(HERE/'compare.py')],check=True)
subprocess.run([sys.executable,str(HERE/'rage.py')],check=True)
