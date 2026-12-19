"""Audit the PoB evidence and compare the selected trees with the downloadable plans."""
from pathlib import Path
import csv
import json
import zipfile
import xml.etree.ElementTree as ET
from jewel_endgame import variant

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'lab/results/v2.1'
GAME = ROOT/'builds/witch'
paths = json.JSONDecoder().raw_decode((GAME/'index.html').read_text().split('const data=')[1])[0]
builds = {}
for code, key in [('01','swords'),('06','chaos'),('06R','rupture')]:
    path = paths[key]
    plan = json.loads((GAME/path['file']).read_bytes())
    _, maps = variant(code,path,plan)
    builds[code] = (path,maps)

def check_route(raw, route, points, asc):
    spec = ET.fromstring(raw).find('Tree/Spec')
    ids = set(map(int,spec.get('nodes').split(',')))
    chosen = route[:points]
    assert ids == {x['id'] for x in chosen+asc} | {54447,23710}
    override = spec.find('Overrides/AttributeOverride')
    for key,name in [('strNodes','Сила'),('dexNodes','Ловкость'),('intNodes','Интеллект')]:
        vals = {int(v) for v in override.get(key,'').split(',') if v}
        assert vals == {s['id'] for s in chosen if s['name']==name}

with (REPORT/'jewels.csv').open() as stream:
    rows = {(r['series'],r['id']):r for r in csv.DictReader(stream)}
assert len(rows)==256
verified = 0
with zipfile.ZipFile(REPORT/'evidence.zip') as archive:
    assert not archive.testzip()
    for series in ['comparison','timing','second','equal']:
        jobs = json.loads(archive.read(series+'/jobs.json'))
        results = {r['id']:r for r in map(json.loads,archive.read(series+'/measured.jsonl').splitlines())}
        assert len(results)==len(jobs)
        for job in jobs:
            name = job['id']
            result = results[name]
            row = rows[series,name]
            assert result['ok'] and result['points']['ordinary']==job['pts']
            assert result['valid']==(not name.startswith('01-75-second-'))
            assert len(job['slots'])==len(result['items'])
            for k in ('hit','spin','shield','inCombatRing','skewer','sknet'):
                if k in result:
                    assert abs(float(row[k])-result[k])<.00001
            path,maps = builds[job['code']]
            route = None
            if job['level']==90 and ('-base-' in name or '-maps-' in name):
                route=maps if '-maps-' in name else path['steps']
            if series=='second' and ('-65-shield-' in name or '-75-keepES-' in name):
                route=path['steps']
            if series=='comparison' and name.startswith(('01-60-act-','06-53-act-','06-54-act-','06-60-act-','06-65-act-','06-75-act-')) and not name.endswith('-old'):
                route=path['steps']
            if series=='equal' and name.endswith('-late-now'):
                route=path['late']
            if route:
                check_route(archive.read(series+'/'+name+'.xml'),route,job['pts'],path['asc'][:job['asc']])
                verified+=1
for key in ('06','06R'):
    for stat in ['hit','spin']+(['skewer'] if key=='06R' else []):
        assert rows['comparison',key+'-90-base-voices3'][stat]==rows['comparison',key+'-90-maps-emerald'][stat]
for key in ['steps','late']:
    for n in range(1,111):
        left,right=paths['swords']['steps'][:n],paths['chaos'][key][:n]
        common={s['id'] for s in left} & {s['id'] for s in right}
        assert all(not s['from'] or r[s['from']-1]['id'] in common for r in (left,right) for s in r if s['id'] in common)
print(len(rows),'PoB scenarios,',verified,'route checks, 220 transitions verified')
