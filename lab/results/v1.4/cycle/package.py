"""Package only exports which pass the separate full-engine fresh load."""
import gzip
import json
import hashlib
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRATCH = Path(sys.argv[1])
OUT = HERE / 'final'
OUT.mkdir(exist_ok=True)
audit = json.loads((SCRATCH / 'audit.json').read_text())
assert audit['status'] == 'pass' and len(audit['results']) == 6
for k in ('audit','finalstats','focus','solo'):
    (OUT/(k+'.json.gz')).write_bytes(gzip.compress((SCRATCH/(k+'.json')).read_bytes(), mtime=0))

delays=json.loads((SCRATCH/'delays.json').read_bytes())
for group in delays.values():
    assert len(group)==2 and all(.0<r['delay']<r['base'] for r in group.values())
(HERE / 'delays.json').write_text(json.dumps(delays,indent=2)+'\n')
summary = []
for r in json.loads((SCRATCH / 'finalstats.json').read_text()):
    ident, profile, m, c = r['id'], r['profile'], r['metrics'], r['resource']
    name = f'{ident}-{profile}.xml'
    path = SCRATCH / name
    tree = ET.parse(path)
    saved = {s.get('stat'):s.get('value') for s in tree.findall('Build/PlayerStat')}
    assert float(saved['TotalDPS']) == m['TotalDPS']
    assert {'5207','19206'} <= set(tree.find('.//Spec').get('nodes').split(','))
    assert all(m[key+'Resist']==75 for key in ['Fire','Cold','Lightning','Chaos'])
    assert m['HitChance']>=99 and c['valid'] and c['netAfterUtility']>=20
    assert min(m[k]-m['Req'+k] for k in ('Str','Dex','Int'))>=0 and m['SpiritUnreserved']>=0
    assert path.read_text().count('nameSpec="Crescendo II"') == 1
    assert not any(str(folder.resolve()) in path.read_text() for folder in (SCRATCH, HERE))
    note = {'simple':'Без проклятия и без смены нагрудника.',
            'manual':'«Отчаяние» вручную перед долгой фазой. На короткой фазе пропустите.',
            'aura':'«Отчаяние» через «Богохульство». Нагрудник отдаёт 237 здоровья за 59 Духа.'}[profile]
    v = dict(buildId=ident, profile=profile, file=name, level=90, dps=m['TotalDPS'],
             es=m['EnergyShield'], life=m['Life'], mana=m['Mana'],
             physMaxHit=m['PhysicalMaximumHitTaken'],
             eleMaxHit=min(m[e+'MaximumHitTaken'] for e in ('Fire','Cold','Lightning')),
             netMana=c['netAfterUtility'], hitChance=m['HitChance'],
             resists={e.lower():m[e+'Resist'] for e in ('Fire','Cold','Lightning','Chaos')},
             spirit=dict(total=m['Spirit'],unreserved=m['SpiritUnreserved']),
             sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
             openingMana=c['manaAfterZeroRecoveryBurst'],manaCost=m['ManaCost'],
             manaPerSecond=m['ManaPerSecondCost'],manaRegen=m['ManaRegenRecovery'],
             attributes={k.lower():[m[k],m['Req'+k]] for k in ('Str','Dex','Int')},
             buttons=len(c['boundActions']), notes='«Крещендо II» даёт второй завершающий удар. '+note+
             ' Число урона в PoB относится к незавершающему удару. Рывки теней рассчитаны отдельно.')
    summary.append(v)
    shutil.copyfile(path,OUT/name)
assert len({r['file'] for r in summary}) == 6
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')

for path in SCRATCH.glob('final-*.json'):
    data=json.loads(path.read_bytes())
    name=path.stem.removeprefix('final-')
    expected=1 if name.startswith(('crown','light')) else 5 if name in ('medium','original') else 2
    assert len(data)==expected, name
    (HERE/(name+'.json.gz')).write_bytes(gzip.compress(path.read_bytes(),mtime=0))
for v in summary:
    tier = v['profile']+'-final'
    data=json.loads(gzip.decompress((HERE/(tier+'.json.gz')).read_bytes()))
    assert abs(data[v['buildId']]['boss']['strike']['TotalDPS']-v['dps'])<.001
print('6 profiles checked')
