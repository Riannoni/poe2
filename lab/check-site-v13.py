"""Run from the root after build-site-v13.py. No external dependencies."""
import base64, json, re, zlib, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
web = Path('web')
doc = json.loads((web/'data.json').read_text())
assert len(doc['builds']) == 5 and doc['meta']['revision'] == '1.3'
paths = set()
for b in doc['builds']:
    profiles = b['campaignProfiles'] + b['variants']
    assert len(b['roadmap']) == 10 and {v['step'] for v in profiles} == set(range(10))
    assert len({v['id'] for v in profiles}) == len(profiles)
    assert [v['level'] for v in b['campaignProfiles']] == [5,15,31,45,53,60,65,75]
    for v in profiles:
        file = web/v['download']
        assert file not in paths
        paths.add(file)
        xml = zlib.decompress(base64.urlsafe_b64decode(v['code']+'==='))
        assert file.read_bytes() == xml and ET.fromstring(xml).tag == 'PathOfBuilding2'
        assert v['buttons'] == len(v['actions']) and v['spirit']['unreserved'] >= 0
        active = {s['name'].split(' ·')[0] for s in v['skills'] if s['enabled']}
        assert v['mainSkill'] in active and set(v['actions']) <= active, (file, set(v['actions'])-active)
        for group in v['skills']:
            for name in [group['name'],*group['supports']]:
                assert not re.search(r'[a-zA-Z]{3,}',re.sub(r'\b[IVX]+\b','',name)),name
        assert v['tree']['nodes'] and v['items']
        xp = Path('lab/results/v1.3/profiles')/file.name
        if xp.exists():
            assert xp.read_bytes() == xml
    for e in b['experiments']:
        ET.parse('lab/results/v1.3/experiments/'+e['xml'])
assert len(paths) == 70 and sum(len(b['experiments']) for b in doc['builds']) == 4
for archive, count in [('campaign-profiles.zip',40),('verified-profiles.zip',30)]:
    with zipfile.ZipFile(web/'downloads'/archive) as z:
        assert z.testzip() is None
        folder = web/'downloads'
        if count == 40:
            folder /= 'campaign'
        xmls = [n for n in z.namelist() if n.endswith('.xml')]
        assert len(set(xmls)) == len(xmls) == count
        for name in xmls:
            assert z.read(name) == (folder/name).read_bytes(), name
with zipfile.ZipFile('offline-guide-v1.3.zip') as z:
    html = z.read('planner-v1.3.html')
    assert html == Path('planner-v1.3.html').read_bytes() and z.testzip() is None
    assert json.loads(html.decode().split('window.OFFLINE=',1)[1].split(';</script>',1)[0]) == doc
    assert b'<script src=' not in html and b'<link rel="stylesheet"' not in html
print('OK: 5 builds, 70 distinct XML and codes, 4 experiments, 3 archives, offline data')
