"""Run from the repository root after lab/build-site-v16.py --release."""
import base64
import csv
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path
from urllib.parse import unquote

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
web = Path('web')
out = Path('dist')
root = Path('lab/results/v1.6')
download = out/'downloads'
guide_dir = Path('docs/roadmaps-v1.6')


def read(path):
    return json.loads(Path(path).read_bytes())


def inflate(code):
    return zlib.decompress(base64.urlsafe_b64decode(code+'==='))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def active_set(x, k):
    elem = x.find(k)
    tag = k[:-1]+'Set'
    return elem.find(f"{tag}[@id='{elem.get('active'+tag,'1')}']")


def check_docs():
    docs = [Path('README.md'), web/'README.md', Path('docs/START-v1.6.md'),
            Path('docs/GAME-v1.6.md'), Path('docs/AUTOMATION-v1.6.md'),
            guide_dir/'README.md', *(guide_dir/(b['id']+'.md') for b in data['builds']),
            *root.rglob('*.md')]
    broken = []
    for p in docs:
        for link in re.findall(r'\]\(([^)\n]+)\)', p.read_text()):
            url = re.sub(r'^https://github.com/Riannoni/poe2/(?:blob|tree|raw)/main/', '', link)
            if url.startswith(('http://', 'https://', 'mailto:')):
                continue
            rel, _, anchor = unquote(url).partition('#')
            base = p.parent if url == link else Path()
            target = base/rel if rel else p
            if not target.exists():
                broken.append((p, link))
            elif anchor.startswith(('lvl-', 'route', 'kits', 'upgrade')) and 'id="'+anchor+'"' not in target.read_text():
                broken.append((p, link))
    assert not broken, broken[:8]
    return len(docs)


def check_stats(x, v):
    stats = {s.get('stat'): s.get('value') for s in x.findall('Build/PlayerStat')}
    expected = dict(TotalDPS=v['dps'], EnergyShield=v['es'], Life=v['life'],
                    Mana=v['mana'], HitChance=v['hitChance'], PhysicalMaximumHitTaken=v['physMaxHit'],
                    Spirit=v['spirit']['total'], SpiritUnreserved=v['spirit']['unreserved'])
    expected.update({k.capitalize()+'Resist': n for k, n in v['resists'].items()})
    for key, n in expected.items():
        assert math.isclose(n, float(stats[key]), abs_tol=0.01), (v['download'], key, n, stats[key])
    assert min(float(stats[k+'MaximumHitTaken']) for k in ('Fire','Cold','Lightning')) == v['eleMaxHit']
    assert v['spirit']['unreserved'] >= 0
    assert int(x.find('Build').get('level')) == v['level']


def check_game(x, b, v, game):
    assert game['ascendancy'] and game['name'] and game['description']
    assert game['link'] == b['guideUrl']
    spec = x.find('Tree').findall('Spec')[int(x.find('Tree').get('activeSpec','1'))-1]
    if spec.get('ascendancyInternalId'):
        assert game['ascendancy'] == spec.get('ascendancyInternalId')
    expected_nodes = {(ids['passives'][str(n['id'])], int(n.get('allocMode') or 0))
                      for n in v['tree']['nodes'] if n['type'] not in ('ClassStart', 'AscendClassStart')}
    assert expected_nodes == {(n['id'], n['weapon_set']) for n in game['passives']}
    assert len(expected_nodes) == len(game['passives'])
    cards = [s for s in v['skills'] if s['enabled'] and not s.get('granted')]
    meta, regular = [], []
    for group in active_set(x, 'Skills').findall('Skill'):
        if group.get('source') or group.get('enabled') == 'false':
            continue
        gems = [z.get('gemId') for z in group.findall('Gem') if z.get('enabled') != 'false']
        if not gems:
            continue
        card = cards.pop(0)
        labels = [card['name'], *card['supports']]
        assert len(gems) == len(labels)
        if any(ids['gems'][z]['meta'] for z in gems):
            meta.append(' → '.join(labels))
        else:
            regular.append(list(zip(gems, labels)))
    assert not cards
    assert v['game']['manual'] == meta and all(s in game['description'] for s in meta)
    assert [[(g['id'], g['additional_text']) for g in [s, *s.get('support_skills', [])]] for s in game['skills']] == regular
    items = [i for i in v['items'] if not i['slot'].startswith('Самоцвет')]
    inv = game['inventory_slots']
    assert len(items) == len(inv) == len({(i['inventory_id'], i['slot_x']) for i in inv})
    assert all(i['additional_text'].startswith(item['name']) for i, item in zip(inv, items))
    return len(meta)


data = read(web/'data.json')
ids = read('lab/game-ids-v16.json')
assert data == read(out/'data.json')
assert data['meta']['revision'] == '1.6'
assert len(data['builds']) == 5
for p in ['index.html', 'styles.css', 'app.js']:
    assert (web/p).read_bytes() == (out/p).read_bytes()

old = {(b['id'], v['id']): v['code'] for b in read(web/'base-v15.json')['builds']
       for v in b['campaignProfiles']+b['variants']}
assert len(old) == 179
new = {}
for group in ('control', 'hybrid', 'spells', 'passives', 'shadows', 'engine'):
    for row in read(root/group/'summary.json'):
        path = root/group/row['file']
        assert digest(path.read_bytes()) == row['sha256']
        new[path] = row
assert len(new) == 21
sha = []
source = manual = 0
pack = Path('poe2-game-v1.6.zip')
with zipfile.ZipFile(pack) as ar:
    assert not ar.testzip() and len(ar.namelist()) == len(set(ar.namelist())) == 200
    assert (download/pack).read_bytes() == pack.read_bytes()
    for b in data['builds']:
        assert len(b['campaignProfiles']) == 8
        assert b['guideUrl'] == 'https://github.com/Riannoni/poe2/blob/main/docs/roadmaps-v1.6/'+b['id']+'.md'
        profiles = b['campaignProfiles']+b['variants']
        assert len({v['id'] for v in profiles}) == len(profiles)
        assert {v['step'] for v in profiles} == set(range(10))
        for v in profiles:
            key = b['id'], v['id']
            raw = (out/v['download']).read_bytes()
            assert raw == inflate(v['code']), key
            if v.get('origin'):
                assert raw == Path(v['origin']).read_bytes(), key
                source += 1
            if key in old:
                assert raw == inflate(old.pop(key)), key
            else:
                row = new.pop(Path(v['origin']))
                assert row['buildId'] == b['id'] and row['level'] == v['level']
                assert math.isclose(row['netMana'], v['netMana'], abs_tol=0.01), key
            x = ET.fromstring(raw)
            check_stats(x, v)
            g = v['game']
            content = (download/'game'/g['file']).read_bytes()
            assert ar.read(b['id']+'/'+g['file']) == content == inflate(g['code']), key
            manual += check_game(x, b, v, json.loads(content))
            sha.append([*key, str(v['level']), digest(raw), digest(content)])

assert not old and not new
assert (len(sha), source, manual) == (200, 82, 60), (len(sha), source, manual)
for f, n in [('campaign-profiles.zip', 40), ('verified-profiles.zip', 160)]:
    with zipfile.ZipFile(download/f) as z:
        assert not z.testzip() and len(z.namelist()) == len(set(z.namelist())) == n
        assert sorted(digest(z.read(p)) for p in z.namelist()) == sorted(q[3] for q in sha if (int(q[2]) < 90) == (n == 40))
with zipfile.ZipFile('offline-guide-v1.6.zip') as z:
    raw = z.read('planner-v1.6.html').decode()
    assert '<script src=' not in raw and 'window.OFFLINE=' in raw
    assert raw == Path('planner-v1.6.html').read_text()
    assert json.JSONDecoder().raw_decode(raw.split('window.OFFLINE=', 1)[1])[0] == data
assert len(list(out.rglob('*.xml'))) == len(list(out.rglob('*.build'))) == len(sha)
with (root/'checksums.csv').open(newline='') as f:
    rows = csv.reader(f)
    assert next(rows) == ['build', 'profile', 'level', 'xml_sha256', 'game_sha256']
    assert sorted(rows) == sorted(sha)

print(f'OK · {len(sha)} XML and game files, {source} linked to source XML, {manual} manual groups, checksums, archives and offline HTML')
print(f'OK · links in {check_docs()} guides and reports')
