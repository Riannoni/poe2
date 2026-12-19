"""Verify the assembled site and optionally compare every deployed file over HTTPS."""
from pathlib import Path
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import hashlib
import http.client
import json
from urllib.parse import urlsplit, quote
from xml.etree import ElementTree as ET
import zipfile


def digest(body):
    return hashlib.sha256(body).hexdigest()


def validate(folder):
    assert not any(p.is_symlink() for p in folder.rglob('*'))
    files = {f.relative_to(folder).as_posix():digest(f.read_bytes()) for f in folder.rglob('*') if f.is_file()}
    data = json.loads((folder/'data.json').read_bytes())
    assert len(files)==602 and data['meta']['revision']=='1.7'
    assert len(data['builds'])==5 and len(data['research17'])==132
    assert sum(len(b['variants'])+len(b['campaignProfiles']) for b in data['builds'])==200
    for b in data['builds']:
        for p in b['variants']+b['campaignProfiles']:
            assert p['download'] in files and 'downloads/game/'+p['game']['file'] in files
    for f in folder.rglob('*.xml'):
        assert ET.parse(f).getroot().tag=='PathOfBuilding2', f
    for f in folder.rglob('*.zip'):
        with zipfile.ZipFile(f) as z:
            assert not z.testzip() and len(set(z.namelist()))==len(z.namelist())
    with zipfile.ZipFile(folder/'downloads/v1.7/all-132.zip') as z:
        assert set(z.namelist())==set(data['research17'])
        for name in z.namelist():
            assert digest(z.read(name))==files['downloads/v1.7/'+name]
    assert sum('model' in v for v in data['research17'].values())==85
    assert data['research17']['MM-07B-budget-arc.xml']['model']['move']==29403
    page=(folder/'index.html').read_text()
    assert 'data-jump="latest"' in page and 'quickstart.zip' in page
    assert all(f+'?v=113' in page for f in ('styles.css','app.js'))
    assert 'href="./witch/"' in page and 'href="./guide/"' in page
    from check_lich19 import verify
    verify(folder)
    from check_dual110 import verify as verify_dual
    verify_dual(folder)
    page = (folder/'witch/index.html').read_text()
    plans, _ = json.JSONDecoder().raw_decode(page.split('const data=', 1)[1])
    expected = dict(swords='MM-07B', daggers='MM-01B', chrono='MM-03B', storm='MM-06B', ghost='MM-02A')
    assert set(plans) == set(expected) | {'chaos', 'rupture'}
    with zipfile.ZipFile(folder/'witch/paths.zip') as archive:
        orders = json.loads(archive.read('reports/orders.json'))
        rows = list(csv.DictReader(io.StringIO(archive.read('reports/comparison.csv').decode())))
        audit = list(csv.DictReader(io.StringIO(archive.read('reports/reimport.csv').decode())))
        assert len(rows) == len(audit) == 59 and sum(bool(r['TotalDPS_old']) for r in rows) == 54
        assert {r['hero'] for r in rows} == set(expected.values())
        for r in rows:
            assert float(r['HitChance']) == 100 and float(r['netNoLeech']) > 0 and float(r['SpiritUnreserved']) >= 0
            assert all(float(r[a]) >= float(r['Req'+a]) for a in ('Str', 'Dex', 'Int'))
            if r['TotalDPS_old']:
                for metric in ('TotalDPS', 'PhysicalMaximumHitTaken', 'TotalEHP', 'Speed'):
                    assert float(r[metric]) >= float(r[metric+'_old'])
        for r in audit:
            hero = r['id'][:6]
            assert hero in expected.values() and r['status'] == 'pass' and int(r['warnings']) == 0
            xml = archive.read(hero+'/'+r['id']+'.xml')
            assert digest(xml) == r['sha256']
            tree = ET.fromstring(xml).find('Tree/Spec')
            nodes = set(map(int, tree.get('nodes').split(',')))
            steps = orders[hero]['ordinary']
            asc = orders[hero]['ascendancy']
            for seq in (steps, asc):
                selected = set(seq) & nodes
                assert selected == set(seq[:len(selected)])
            for name, title in [('intNodes', 'Интеллект'), ('strNodes', 'Сила'), ('dexNodes', 'Ловкость')]:
                values = tree.find('Overrides/AttributeOverride').get(name, '')
                assert {int(x) for x in values.split(',') if x} == {int(x) for x, v in orders[hero]['attributes'].items() if v == title and int(x) in nodes}
    from check_chaos111 import verify as verify_chaos
    original = verify_chaos(folder, plans)
    from check_chaos112 import verify as verify_growth
    orders['MM-08B'] = verify_growth(folder, plans, original)
    expected['chaos'] = 'MM-08B'
    from check_lich113 import verify as verify_plans
    orders['MM-08R'] = verify_plans(folder, plans, orders['MM-08B'])
    expected['rupture'] = 'MM-08R'
    import jewel_routes
    for hero in ('MM-07B','MM-08B','MM-08R'):
        orders[hero]['ordinary'] = jewel_routes.updated(orders[hero]['ordinary'],storm=hero=='MM-07B')
    for key, hero in expected.items():
        file = hero+'.build'
        assert [x['id'] for x in plans[key]['steps']] == orders[hero]['ordinary']
        assert [x['id'] for x in plans[key]['asc']] == orders[hero]['ascendancy']
        guide = plans[key]
        build = json.loads((folder/'witch'/file).read_bytes())
        assert guide['file'] == file and guide['name'] == build['name']
        nodes = build['passives']
        ordinary = 123 if key in ('chaos','rupture') else 110
        assert len(nodes) == len({x['id'] for x in nodes}) == ordinary + 8
        assert all('level_interval' not in x and x['weapon_set'] == 0 for x in nodes)
        for group, offset, length, prefix in [('steps', 0, ordinary, 'Шаг '), ('asc', ordinary, 8, 'В')]:
            assert len(guide[group]) == length
            for i, step in enumerate(guide[group], 1):
                assert step['n'] == i and 0 <= step['from'] < i
                assert step['from'] or i == 1 or group == 'asc'
                expected = f"{prefix}{i} · {step['name']}"
                assert nodes[offset+i-1]['additional_text'].splitlines()[0] == expected
    print('Local files verified:',len(files),flush=True)
    return files


def online(url, files):
    root=urlsplit(url)
    assert root.scheme=='https' and root.hostname and root.path.endswith('/')
    assert not root.query and not root.fragment and not root.username
    checks=list(files.items())+[('',files['index.html']), ('witch/',files['witch/index.html']), ('guide/',files['guide/index.html'])]
    checks+=[(k+'?v=113',files[k]) for k in ('app.js','styles.css','data.json')]
    def worker(part):
        connection=http.client.HTTPSConnection(root.hostname, root.port, timeout=16)
        try:
            for name,sha in part:
                for attempt in range(3):
                    try:
                        connection.request('GET',root.path+quote(name,safe='/?='),headers={'Cache-Control':'no-cache','Accept-Encoding':'identity'})
                        response=connection.getresponse()
                        body=response.read()
                        assert response.status==200 and digest(body)==sha,(name,response.status,len(body))
                        break
                    except (OSError,http.client.HTTPException,AssertionError):
                        connection.close()
                        if attempt==2:
                            raise
        finally:
            connection.close()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(worker,[checks[i::4] for i in range(4)]))
    print('HTTPS 200, SHA-256 matches:',len(checks))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--url')
    args=parser.parse_args()
    manifest=validate(args.folder)
    if args.url:
        online(args.url,manifest)
