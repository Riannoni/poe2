"""Export audited profiles and verify the evidence used by the shade comparison."""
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
SRC=HERE.parents[1]/'v1.5'
scratch=Path(sys.argv[1])
expected={'MM-01B-strong','MM-01B-explode','MM-01B-fast','MM-02A-strong','MM-02A-explode'}
subprocess.run([sys.executable,str(LAB/'validate-reimport-audit-v11.py'),str(scratch/'audit.json'),
                '--ids',','.join(sorted(expected))],check=True)
results=json.loads((scratch/'audit.json').read_bytes())['results']
assert all(r['warnings']==0 for r in results)
for name in ('probe','finalstats','audit'):
    raw=(scratch/(name+'.json')).read_bytes()
    assert str(scratch.resolve()).encode() not in raw
    (HERE/(name+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
trials={(r['id'],r['pair']):r for r in json.loads((scratch/'probe.json').read_bytes())}
assert len(trials)==34
summary=[]
for rec in json.loads((scratch/'finalstats.json').read_bytes()):
    k=rec['id']
    m=rec['metrics']
    c=rec['resource']
    lich=k=='MM-01B'
    tag=rec['profile']
    pair='fast-double' if tag=='fast' else ('double-' if lich else 'fast-')+tag
    selected=trials[k,pair]
    assert selected['valid'] and c['valid'] and c['netAfterUtility']>=20
    assert abs(m['TotalDPS']-selected['dps'])<.001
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
    assert len(gems)==6 and gems[0].get('level')=='18'
    assert [g.get('nameSpec') for g in gems[1:]]==rec['supports']
    assert [g.get('level') for g in active['Blasphemy'].findall('Gem')][:2]==['18','18']
    # Preserve the exact gear in the baseline, including rune lines.
    def items(e):
        t=e.find('Items')
        mapping={x.get('id'):x.text.strip() for x in t.findall('Item')}
        return {s.get('name'):mapping[s.get('itemId')] for s in t.findall('.//Slot') if s.get('itemId') in mapping}
    original=ET.parse(SRC/('cycle/'+k+'-focus18.xml'))
    changed={s for s,t in items(w).items() if items(original)[s]!=t}
    if not lich and tag=='explode':
        assert changed=={'Helmet','Gloves'}
        assert all('Rune: Greater Inspiration Rune' in items(w)[s] for s in changed)
    else:
        assert not changed
    assert set(w.find('.//Spec').get('nodes').split(','))==set(original.find('.//Spec').get('nodes').split(','))
    label={'fast':'Ускоренная серия с повтором','strong':'Стойкие тени','explode':'Взрыв при гибели тени'}[tag]
    notes='Пятое гнездо «Нападения из тени». Оставьте '+('«Крещендо II»' if lich else '«Быстрые атаки II»')+' и добавьте '
    if tag=='fast':
        notes+='«Быстрые атаки II». Серия ускоряется, завершающий удар повторяется. Рывки могут не успевать за повтором.'
    elif tag=='strong':
        notes+='«Стойкие тени II». Тени получают на 50% больше здоровья и +30% ко всем сопротивлениям стихиям. Герой этого бонуса не получает.'
    else:
        notes+='«Нестабильные тени». При гибели тени возможен взрыв в радиусе 1,6 м. При замещении и истечении времени он не подтверждён.'
        if not lich:
            notes+=' В шлем и перчатки поставьте по одной «Большой руне вдохновения».'
    v=dict(buildId=k,baseId='focus90',variant=tag,level=90,file=path.name,label=label,dps=m['TotalDPS'],es=m['EnergyShield'],
           life=m['Life'],mana=m['Mana'],physMaxHit=m['PhysicalMaximumHitTaken'],
           eleMaxHit=min(m[e+'MaximumHitTaken'] for e in ('Fire','Cold','Lightning')),
           netMana=c['netAfterUtility'],hitChance=m['HitChance'],
           resists={e.lower():m[e+'Resist'] for e in ('Fire','Cold','Lightning','Chaos')},
           spirit=dict(total=m['Spirit'],unreserved=m['SpiritUnreserved']),
           sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
           openingMana=c['manaAfterZeroRecoveryBurst'],manaCost=m['ManaCost'],
           manaPerSecond=m['ManaPerSecondCost'],manaRegen=m['ManaRegenRecovery'],
           attributes={key.lower():[m[key],m['Req'+key]] for key in ('Str','Dex','Int')},
           notes=notes+' На цели действует «Отчаяние». В цифру основной атаки не входят рывки и взрывы теней.',
           buttons=len(c['boundActions']))
    summary.append(v)
    shutil.copyfile(path,HERE/path.name)
assert len(summary)==5 and {Path(r['file']).stem for r in summary}==expected
(HERE/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
