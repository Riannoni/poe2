"""Verify the bundled evidence and update the optional single-weapon table."""
import csv
import gzip
import json
import hashlib
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
from model import HERE, DATA, DELAYS, simulate, export

final = HERE/'final'
reports = json.loads(gzip.decompress((final/'audit.json.gz').read_bytes()))
assert reports['status']=='pass' and len(reports['results'])==6
summary = json.loads((final/'summary.json').read_text())
assert len(summary)==6
assert {Path(v['file']).stem for v in summary} == {v['id'] for v in reports['results']}
for r in summary:
    xml = final/r['file']
    assert hashlib.sha256(xml.read_bytes()).hexdigest() == r['sha256']
    b = DATA[r['profile']+'-final'][r['buildId']]['boss']
    assert abs(b['strike']['TotalDPS'] - r['dps'])<.001
    assert b['strike']['Speed']>DATA['original'][r['buildId']]['boss']['strike']['Speed']
    assert r['netMana'] > 20 and r['spirit']['unreserved']>=0
    assert r['buttons']==6+(r['profile']=='manual')
    assert all(v>=75 for v in r['resists'].values())
    assert {'5207','19206'} <= set(ET.parse(xml).find('.//Spec').get('nodes').split(','))
    if r['profile']=='manual':
        assert DELAYS['manual-final'][r['buildId']]['delay']==.759

with (HERE/'scenarios.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==4110
seen={}
for r in rows:
    key=r['tier'],r['build'],r['seconds'],r['movePct'],r['regenPct']
    assert abs(float(r['damage'])-sum(float(r[k]) for k in ('main','shade','lightning','other')))<=2
    assert abs(float(r['dps'])-float(r['damage'])/int(r['seconds']))<=.31
    assert float(r['minMana'])>=0
    if r['regenPct']=='100':
        assert float(r['wait'])==0
    if r['route']=='native':
        assert int(r['shade'])==0 and int(r['lightning'])==0
    d=seen.setdefault(key,{})
    assert r['route'] not in d
    d[r['route']]=float(r['dps'])
for key,d in seen.items():
    if 'five' in d:
        assert d['hands']<=d['pair']<=d['three']<=d['five']
        assert d['locked']<=d['fresh']<=d['three']
    if 'self' in d and 'native' in d:
        assert d['native']<=d['self']
for id in ('MM-01B','MM-02A'):
    pre,post=(seen[t,id,'30','20','100'] for t in ('aura14','aura-final'))
    print(id,'second wave break-even',round(100*(pre['three']-post['locked'])/(post['three']-post['locked']),1))

single=[]
for case, profiles in json.loads(gzip.decompress((final/'solo.json.gz').read_bytes())).items():
    for ident,panel in profiles.items():
        xml = HERE.parent/'solo'/f'{ident}-{case}.xml'
        saved={s.get('stat'):s.get('value') for s in ET.parse(xml).findall('Build/PlayerStat')}
        dag='strike' in panel['boss']
        base=panel['boss']['strike' if dag else 'base']
        assert abs(float(saved['TotalDPS'])-base['TotalDPS'])<.001
        assert 'OffHandAverageDamage' not in base
        if case!='great':
            gems=[g for g in ET.parse(xml).findall('.//Gem') if g.get('nameSpec') in {
                'Blasphemy','Enfeeble','Despair','Elemental Weakness'}]
            assert len(gems)==2 and all(int(g.get('level'))>=18 for g in gems),xml
        for route in (('hands','pair','three','five') if dag else ('native','self')):
            control = {'boss': dict(panel['boss'],limit=3)} if route=='three' else panel
            single.append(simulate(case,ident,route,30,1,custom=control))
assert len(single)==64
assert next(x['dps'] for x in single if x['tier']=='lightAura' and x['build']=='MM-01B' and x['route']=='three') == seen['light','MM-01B','30','20','100']['three']
for r in single:
    if r['route']=='three':
        assert r['dps'] < next(x['dps'] for x in single if x['tier']==r['tier'] and x['build']==r['build'] and x['route']=='five')
export(single,'solo.csv')
for link in re.findall(r'\]\(([^)]+)\)',(HERE/'README.md').read_text()):
    if not link.startswith('https://'):
        assert (HERE/link).exists(), link
print(len(rows),'scenarios,',len(single),'single-weapon variants, 6 imports OK')
