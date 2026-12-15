"""Offline integrity checks for a clean build. Run from the repository root."""
import json, hashlib, zipfile, re, base64, zlib, xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote
web=Path('web')
out=Path('dist')
def read(p):return json.loads(Path(p).read_text())
d=read(web/'data.json')
ids=read('lab/game-ids-v15.json')
assert d==read(out/'data.json')
assert d['meta']['revision']=='1.5'
assert len(d['builds'])==5
for p in ['index.html','styles.css','app.js']:
    assert (web/p).read_bytes()==(out/p).read_bytes()
docs=[Path('README.md'),Path('web/README.md'),Path('docs/START-v1.5.md'),Path('docs/GAME-v1.5.md'),*Path('docs/roadmaps-v1.5').glob('*.md'),*Path('lab/results/v1.5').rglob('*.md')]
broken=[]
for p in docs:
    for s in re.findall(r'\]\(([^)\n]+)\)',p.read_text()):
        if s.startswith(('http://','https://','mailto:')):continue
        rel,_,anchor=unquote(s).partition('#')
        target=p.parent/rel if rel else p
        if not target.exists():broken.append((p,s))
        elif anchor and anchor.startswith(('lvl-','route','kits','upgrade')) and 'id="'+anchor+'"' not in target.read_text():broken.append((p,s))
assert not broken,broken[:8]
def inflate(code):return zlib.decompress(base64.urlsafe_b64decode(code+'==='))
def checked_set(x,k):
    elem=x.find(k)
    tag=k[:-1]+'Set'
    return elem.find(f"{tag}[@id='{elem.get('active'+tag,'1')}']")
download=out/'downloads'
total=manual=source=0
sha=[]
with zipfile.ZipFile('poe2-game-v1.5.zip') as ar:
    assert not ar.testzip() and len(ar.namelist())==179
    assert (download/'poe2-game-v1.5.zip').read_bytes()==Path('poe2-game-v1.5.zip').read_bytes()
    for b in d['builds']:
        assert len(b['campaignProfiles'])==8
        vv=b['campaignProfiles']+b['variants']
        assert len({v['id'] for v in vv})==len(vv)
        assert {v['step'] for v in vv}==set(range(10))
        for v in vv:
            raw=(out/v['download']).read_bytes()
            assert raw==inflate(v['code'])
            if v.get('origin'):
                assert raw==Path(v['origin']).read_bytes()
                source+=1
            x=ET.fromstring(raw)
            assert int(x.find('Build').get('level'))==v['level']
            g=v['game']
            content=(download/'game'/g['file']).read_bytes()
            assert ar.read(b['id']+'/'+g['file'])==content==inflate(g['code'])
            game=json.loads(content)
            assert game['ascendancy'] and game['name'] and game['description']
            assert game['link']==b['guideUrl']
            meta=[]
            expect=[]
            for group in checked_set(x,'Skills').findall('Skill'):
                if group.get('source') or group.get('enabled')=='false':continue
                gs=[z.get('gemId') for z in group.findall('Gem') if z.get('enabled')!='false']
                if not gs:continue
                if any(ids['gems'][z]['meta'] for z in gs):meta.append(gs)
                else:expect.append(gs)
            assert len(g['manual'])==len(meta)
            assert [[skill['id']]+[s['id'] for s in skill.get('support_skills',[])] for skill in game['skills']]==expect
            assert all(s in game['description'] for s in g['manual'])
            expected={(ids['passives'][str(n['id'])],int(n.get('allocMode') or 0)) for n in v['tree']['nodes'] if n['type'] not in ('ClassStart','AscendClassStart')}
            assert expected=={(n['id'],n['weapon_set']) for n in game['passives']}
            enabled=[i for i in v['items'] if not i['slot'].startswith('Самоцвет')]
            assert len(enabled)==len(game['inventory_slots'])
            assert all(i['additional_text'].startswith(item['name']) for i,item in zip(game['inventory_slots'],enabled))
            assert v['buttons']==len(v['actions'])
            assert any(s['enabled'] and s['name'].split(' ·')[0]==v['mainSkill'] for s in v['skills'])
            assert v['spirit']['unreserved']>=0
            manual+=bool(meta)
            total+=1
            sha.append([b['id'],v['id'],v['level'],hashlib.sha256(raw).hexdigest(),hashlib.sha256(content).hexdigest()])
assert (total,source)==(179,61)
for f,n in [('campaign-profiles.zip',40),('verified-profiles.zip',139)]:
    with zipfile.ZipFile(download/f) as z:
        assert not z.testzip() and len(set(z.namelist()))==n
        assert {hashlib.sha256(z.read(p)).hexdigest() for p in z.namelist()}=={q[3] for q in sha if (q[2]<90)==(n==40)}
with zipfile.ZipFile('offline-guide-v1.5.zip') as z:
    raw=z.read('planner-v1.5.html').decode()
    assert '<script src=' not in raw and 'window.OFFLINE=' in raw
    assert raw==Path('planner-v1.5.html').read_text()
    assert json.JSONDecoder().raw_decode(raw.split('window.OFFLINE=',1)[1])[0]==d
assert len(list(out.rglob('*.xml')))==len(list(out.rglob('*.build')))==total
dest=Path('lab/results/v1.5/checksums.csv')
dest.write_text('build,profile,level,xml_sha256,game_sha256\n'+''.join(','.join(map(str,row))+'\n' for row in sha))
print(f'OK · {len(docs)} guides & reports, {total} XML, {source} updated profiles, {total} game files, {manual} manual meta groups, ZIP and offline HTML')
