"""Verify the assembled player guides, their plans and optionally the published HTTPS files."""
from pathlib import Path
import argparse
from concurrent.futures import ThreadPoolExecutor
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
    html = (folder/'index.html').read_text(encoding='utf-8')
    data = json.loads((folder/'v2/heroes.json').read_bytes())
    for name in ('v2/guide.js', 'v2/guide.css', 'v2/heroes.json'):
        assert name+'?'+files[name][:10] in html
    assert list(data) == ['01','02','03','04','05','06','06R','07','07M']
    assert len({hero['file'] for hero in data.values()}) == 9
    art = json.loads((Path(__file__).resolve().parents[1]/'web/guides/assets.json').read_bytes())
    for name, (_, sha) in art.items():
        assert files['v2/art/'+name] == sha, name
    for code, hero in data.items():
        plan = json.loads((folder/'plans'/hero['file']).read_bytes())
        assert plan['name'].startswith(('01J' if code=='01' else code)+' · ')
        if code=='01':
            assert hero['file']=='01J.build' and hero['campaign']=='01J'
            assert files['plans/01J.build']==files['01j/01J.build']==files['witch/01J.build']
            assert len(hero['previous'])==len(hero['nodes'])==110
            assert len({n[5] for n in hero['nodes']})==110
            assert {n[5] for n in hero['previous']}=={n[5] for n in hero['nodes']}
            assert len({n[5] for n in hero['previous'][:51]} & {n[5] for n in hero['nodes'][:51]})==37
            assert [i for i,n in enumerate(hero['nodes'],1) if n[0]=='Гнездо для самоцвета']==[49,68]
            assert hero['nodes'][48][1]==47 and hero['nodes'][67][1]==67
            assert hero['trials'][:4]==['Здоровье','Бездушная форма','Мана','Проводник некромантии']
            goals=[s['goal'] for s in hero['stages']]
            assert 'шаге 49' in goals[2] and 'шаге 68' in goals[3]
            assert all('79 и 83' not in t and 'Socket}' not in t for t in goals)
            old=json.loads((folder/'plans/MM-07B.build').read_bytes())['passives']
            by_id={s[5]:p['id'] for s,p in zip(hero['previous'],old)}
            assert [by_id[n[5]] for n in hero['nodes']]==[p['id'] for p in plan['passives'][:-8]]
        if code in ('01','06','06R'):
            assert (folder/'witch'/hero['file']).read_bytes()==(folder/'plans'/hero['file']).read_bytes()
            for level in range(1,101):
                def on(obj):
                    lo,hi=obj.get('level_interval',[1,100])
                    return lo<=level<=hi
                live=[s for s in plan['skills'] if on(s)]
                ids={s['id'].split('/')[-1] for s in live}
                assert len(ids)==len(live) and len(ids)+int(code!='01' and level>=66)<=9
                if code=='01':
                    assert ('SkillGemSkewer' in ids) == (level >= 22)
                    if level>=22:
                        skewer=next(g for g in live if g['id'].endswith('/SkillGemSkewer'))
                        linked=[g['id'].split('/')[-1] for g in skewer['support_skills'] if on(g)]
                        expected=['SupportGemLightningInfusion',('SupportGemInspiration' if level<=30 else
                            'SupportGemMartialTempo' if level<=45 else 'SupportGemMartialTempoTwo')]
                        if level>=45:
                            expected.append('SupportGemInspiration' if level<76 else 'SupportGemInspirationTwo')
                        assert linked==expected,(level,linked)
                assert 'SkillGemEarthrend' not in ids
                assert ('SkillGemBladeConduit' in ids)==(level>=31)
                assert ('SkillGemRendingDash' in ids)==(level>=14)
                for gem in live:
                    ids2=[g['id'] for g in gem.get('support_skills',[]) if on(g)]
                    assert len(ids2)==len(set(ids2))<=5
            assert [i for i,p in enumerate(plan['passives'],1) if p['id'].startswith('jewel_slot')]==([49,68] if code=='01' else [65])
            assert all(g['id']!='SkillGemEarthrend' for stage in hero['stages'] for g in stage['skills'])
        if code not in ('02','05'):
            alt=json.loads((folder/'plans'/hero['respec']).read_bytes())
            assert alt['skills']==plan['skills'] and alt['passives'][-8:]==plan['passives'][-8:]
            assert len(alt['passives'])==len(plan['passives'])==len({p['id'] for p in alt['passives']})
            assert sum(p['id'].startswith('jewel_slot') for p in alt['passives'][:110])==(2 if code in ('03','04') else 3)
            maps=data[code[:2]]['maps']
            assert len(maps['nodes'])==len(alt['passives'])-8
            assert len({n[5] for n in maps['nodes']})==len(maps['nodes'])
            for i,(name,prev,x,y,major,node_id) in enumerate(maps['nodes'],1):
                assert alt['passives'][i-1]['additional_text'].splitlines()[0]==f'Шаг {i} · {name}'
                assert (i==1 and prev==0) or (0<prev<i and [prev,i] in maps['edges'])
        route = data[code[:2]]
        length = 123 if code.startswith(('06','07')) else 110
        assert len(route['nodes']) == length
        assert len(plan['passives']) == len({p['id'] for p in plan['passives']}) == length+8
        edges = {tuple(sorted(e)) for e in route['edges']}
        assert all(1 <= a < b <= length for a,b in edges)
        for i,(name,prev,x,y,major,node_id) in enumerate(route['nodes'],1):
            assert plan['passives'][i-1]['additional_text'].splitlines()[0] == f'Шаг {i} · {name}'
            assert (i == 1 and prev == 0) or (0 < prev < i and (prev,i) in edges)
        if 'late' in route:
            late = route['late']
            assert sorted(i for i,_ in late) == list(range(1,length+1))
            for i,(cur,prev) in enumerate(late,1):
                if i == 1:
                    assert prev == 0
                else:
                    assert 0 < prev < i and tuple(sorted([cur,late[prev-1][0]])) in edges
        for i,name in enumerate(hero['trials'],1):
            assert plan['passives'][length+i-1]['additional_text'].splitlines()[0] == f'В{i} · {name}'
        assert len(hero['trials']) == 8 and len(hero['stages']) == 8
        assert hero['stages'][4]['goal']!=hero['stages'][5]['goal']
        assert hero['stages'][4]['boss']!=hero['stages'][5]['boss']
        for pos,s in enumerate(hero['stages']):
            if code=='01':
                on_lb=[g for g in s['skills'] if g['key']=='LB']
                assert [g['id'] for g in on_lb]==(['SkillGemSkewer'] if pos else [])
                if pos:
                    assert 'LB' in s['boss']
                if pos>=2:
                    assert on_lb[0]['supports']==['Власть молний','Быстрые атаки I' if pos==2 else 'Быстрые атаки II',
                        'Эффективность I' if pos<7 else 'Эффективность II']
            assert len(s['items']) == 10 and all(s['items'])
            assert all(s[k] for k in ('clear','boss','goal','skills'))
            for gem in s['skills']:
                assert gem['id']+'.webp' in art and len(gem['supports']) <= 5
    # Match each chaos download to its tree and the skills shown for each checkpoint.
    route = data['06']
    for code in ('06','06R'):
        hero = data[code]
        base = json.loads((folder/'plans'/hero['file']).read_bytes())
        for key,slots in [('file',[65]),('pairFile',[49,65]),('lateFile',[76]),('respec',[61,101,106])]:
            alt = json.loads((folder/'plans'/hero[key]).read_bytes())
            assert len(alt['passives']) == len({p['id'] for p in alt['passives']}) == 131
            assert alt['passives'][-8:] == base['passives'][-8:]
            assert [i for i,p in enumerate(alt['passives'],1) if p['id'].startswith('jewel_slot')] == slots
            if key != 'lateFile':
                assert alt['skills'] == base['skills']
            if key == 'pairFile':
                tree = route['pair']
                assert len(tree['nodes']) == len({n[5] for n in tree['nodes']}) == 123
                edges = {tuple(sorted(e)) for e in tree['edges']}
                for i,(name,prev,x,y,major,node_id) in enumerate(tree['nodes'],1):
                    assert (i == 1 and prev == 0) or (0 < prev < i and (prev,i) in edges)
                    assert alt['passives'][i-1]['additional_text'].splitlines()[0] == f'Шаг {i} · {name}'
            if key == 'lateFile':
                assert [p['id'] for p in alt['passives'][:-8]] == [base['passives'][old-1]['id'] for old,_ in route['late']]
            checkpoints = [15,31,45,53,60,65,75,90]
            for level in range(1,101):
                def available(g):
                    lo,hi = g.get('level_interval',[1,100])
                    return lo <= level <= hi
                rows = [g for g in alt['skills'] if available(g)]
                active = {g['id'].split('/')[-1]:[s for s in g.get('support_skills',[]) if available(s)] for g in rows}
                assert len(active) == len(rows) and len(rows)+int(level>=66) <= 9
                assert ('SkillGemSkewer' in active) == (level >= 22)
                assert ('SkillGemBladeConduit' in active) == (level >= 31)
                assert ('SkillGemElementalWeakness' in active) == (45 <= level <= 53)
                assert 'SkillGemEarthrend' not in active
                for name,supports in active.items():
                    ids = {s['id'].split('/')[-1] for s in supports}
                    assert len(ids) == len(supports) <= 5
                    if name in ('SkillGemChargedSlash','SkillGemSkewer','SkillGemSandScour'):
                        assert ('SupportGemChaosInfusion' in ids) == (level >= (66 if key=='lateFile' else 54))
                if level in checkpoints:
                    index = checkpoints.index(level)
                    guide = data['01'] if key=='lateFile' and index in (4,5) else hero
                    shown = {g['id']:g['supports'] for g in guide['stages'][index]['skills']}
                    if level>=66:
                        assert shown.pop('SkillGemBlasphemy')[0] == 'Отчаяние'
                        shown['SkillGemDespair'] = []  # Manual insertion into Blasphemy in the client.
                    links = {k:[g['additional_text'].split(' · ')[0] for g in v] for k,v in active.items()}
                    assert links == shown, (code,key,level,links,shown)
    for code in ('07','07M'):
        hero=data[code]
        assert files['plans/'+hero['file']]==files['witch/'+hero['file']]
        for key,source in (('file','pairFile'),('respec','respec')):
            plan=json.loads((folder/'plans'/hero[key]).read_bytes())
            original=json.loads((folder/'plans'/data['06R'][source]).read_bytes())
            assert plan['passives']==original['passives']
            for level in range(1,101):
                def available(g):
                    lo,hi=g.get('level_interval',[1,100])
                    return lo <= level <= hi
                swap={i['inventory_id'] for i in plan['inventory_slots'] if available(i)} & {'Weapon2','Offhand2'}
                assert swap==({'Weapon2','Offhand2'} if code=='07' and level>=41 else set())
                rows=[g for g in plan['skills'] if available(g)]
                active={g['id'].split('/')[-1]:[s for s in g.get('support_skills',[]) if available(s)] for g in rows}
                assert len(active)==len(rows) and len(rows)+int(level>=66)<=9, (code,level,active)
                for gem,has in [('Skewer',level>=22),('BladeConduit',level>=31),('SandScour',level<41),
                                ('Eviscerate',level>=41),('Engage',level>=41 and code=='07'),
                                ('SnipersMark',level>=41 and code=='07M'),('Convalescence',False)]:
                    assert ('SkillGem'+gem in active)==has, (code,level,gem)
                for v in active.values():
                    assert len({g['id'] for g in v})==len(v)<=5
                if level in checkpoints:
                    shown={g['id']:g['supports'] for g in hero['stages'][checkpoints.index(level)]['skills']}
                    if level>=66:
                        assert shown.pop('SkillGemBlasphemy')[0]=='Отчаяние'
                        shown['SkillGemDespair']=[]
                    links={k:[g['additional_text'].split(' · ')[0] for g in v] for k,v in active.items()}
                    assert links==shown,(code,key,level,links,shown)
    for f in folder.rglob('*.xml'):
        assert ET.parse(f).getroot().tag=='PathOfBuilding2', f
    for f in folder.rglob('*.zip'):
        with zipfile.ZipFile(f) as z:
            assert not z.testzip() and len(set(z.namelist()))==len(z.namelist())
    for name in ('guide','witch'):
        text=(folder/name/'index.html').read_text(encoding='utf-8')
        assert 'OLD_PATH' not in text and 'location.replace' in text
    print('Local files verified:', len(files), flush=True)
    return files

def online(url, files):
    root=urlsplit(url)
    assert root.scheme=='https' and root.hostname and root.path.endswith('/')
    assert not root.query and not root.fragment and not root.username
    checks=list(files.items())+[('',files['index.html']), ('witch/',files['witch/index.html']), ('guide/',files['guide/index.html'])]
    checks += [(k+'?'+files[k][:10], files[k]) for k in ('v2/guide.js','v2/guide.css','v2/heroes.json')]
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
