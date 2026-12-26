"""Build the player guides. Legacy downloads are optional and kept at their original URLs."""
import argparse
import zipfile
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'web/guides'
PLANS = ROOT / 'builds/witch'
sys.path.insert(0, str(UI))
from export_daggers import revise
from export_chaos import revise_chaos
from chaos_routes import extra_plans
from eviscerate import add_hybrid
from equipment24 import recommend, targets
from maximum import maximum
from handbook import catalog
from campaign_refresh import refresh
from jewel_endgame import variant

NAMES = ['Грозовой лич', 'Лич теневых клинков', 'Хрономант с мечами',
         'Ткач бурь с мечами', 'Призрачный хрономант', 'Лич хаоса', 'Лич хаоса']
ORDER = ['01','02','03','04','05','06','06R']
SLUGS = ['swords','daggers','chrono','storm','ghost','chaos','rupture']
LEVELS = [15,31,45,53,60,65,75,90]
SLOTS = ['Weapon1','Offhand1','BodyArmour1','Helm1','Gloves1','Boots1','Belt1','Amulet1','Ring1','Ring2']

def read(file):
    return json.loads(file.read_bytes())

def use_storm_campaign(guide, original, site):
    """Match the installed 01J by passive id. Keep the 2.1 graph for migration and the map variant."""
    src = UI/'01j'/'01J.build'
    main = read(src)
    prior = guide['nodes']
    assert main['ascendancy'] == original['ascendancy'] == 'Witch3'
    assert main['passives'][-8:] == original['passives'][-8:]
    # Gear advice changes independently from historical item examples.
    def layout(plan):
        return [(s['inventory_id'],s['level_interval']) for s in plan['inventory_slots']]
    assert layout(main)==layout(original)
    # The archived 01 has a shorter LB window and a different action bar hint.
    def other_skills(build):
        return [{k:v for k,v in s.items() if k!='additional_text'} for s in build['skills']
                if not s['id'].endswith(('/SkillGemSkewer','/SkillGemChargedSlash'))]
    assert other_skills(main) == other_skills(original)
    ids = {p['id']:n for n,p in enumerate(original['passives'][:-8],1)}
    ordinary = main['passives'][:-8]
    translation = {0:0, **{ids[p['id']]:n for n,p in enumerate(ordinary,1)}}
    assert len(ordinary) == len(prior) == len(ids) == len(translation)-1 == 110
    nodes = []
    for n,p in enumerate(ordinary,1):
        previous = ids[p['id']]
        oldname, parent, x, y, major, node_id = prior[previous-1]
        step, name = p['additional_text'].splitlines()[0].split(' · ',1)
        assert step == f'Шаг {n}' and translation[parent] < n
        if name != oldname:
            assert {name,oldname} <= {'Сила','Ловкость','Интеллект'}
        nodes.append([name,translation[parent],x,y,major,node_id])
    edges = sorted(sorted([translation[a],translation[b]]) for a,b in guide['edges'])
    sockets = [n for n,p in enumerate(ordinary,1) if p['id'].startswith('jewel_slot')]
    assert sockets == [49,68]
    guide.update(file=src.name, campaign='01J', previous=prior, nodes=nodes, edges=edges)
    for folder in ('plans','witch'):
        shutil.copyfile(src,site/folder/src.name)
    # Regenerate the data on the old-to-new switch page from the same game plan.
    info = site/'01j'/'index.html'
    steps = [[n,ids[p['id']],*nodes[n-1][:-1]] for n,p in enumerate(ordinary,1)]
    text, count = re.subn(r'const steps=\[.*?\], el=id',lambda _: 'const steps='+json.dumps(steps,ensure_ascii=False,separators=(',',':'))+', el=id',info.read_text(encoding='utf-8'))
    assert count == 1
    info.write_text(text,encoding='utf-8')
    for stage in guide['stages']:
        stage['goal'] = stage['goal'].replace('{firstSocket}',str(sockets[0])).replace('{secondSocket}',str(sockets[1]))
    return main


def make_data(site, assets):
    paths = json.loads(re.search(r'^const data=(.+);$',(PLANS/'index.html').read_text(), re.M)[1])
    trees = read(UI/'tree.json')
    heroes = {}
    for key, name, slug in zip(ORDER, NAMES, SLUGS):
        path = paths[slug]
        src = PLANS / path['file']
        plan = read(src)
        guide = read(UI/(key+'.json'))
        assert plan['name'].startswith(key+' · ') and len(guide['stages'])==len(LEVELS)
        assert len(guide['asc'])==4 and len(guide['priority'])==3
        assert len(plan['passives']) == len(path['steps'])+8
        for s,p in zip(path['steps'],plan['passives']):
            assert p['additional_text'].splitlines()[0]==f"Шаг {s['n']} · {s['name']}"
        if key in ('06','06R'):
            storm = read(UI/'01j'/'01J.build')
            plan = revise_chaos(key, plan, storm)
            recommend(plan, key)
            assert plan['passives'] == read(src)['passives']
            for folder in ('plans','witch'):
                (site/folder/src.name).write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
        elif key in ['02','05']:
            plan = revise(plan)
            for field in ('passives','ascendancy','name'):
                assert plan[field]==read(src)[field]
            (site/'plans'/src.name).write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
        else:
            shutil.copyfile(src,site/'plans'/src.name)
        guide.update(name=name,slug=slug,file=src.name,ascName=path['ascName'],
                     origin=path['className'].capitalize().replace('Ведьмы','Ведьма').replace('Волшебницы','Волшебница'),
                     trials=[s['name'] for s in path['asc']])
        alt = variant(key,path,plan)
        if alt:
            build, steps = alt
            if key == '01':
                build['skills'] = read(UI/'01j'/'01J.build')['skills']
            guide['respec'] = src.stem+'-jewels.build'
            (site/'plans'/guide['respec']).write_text(json.dumps(build,ensure_ascii=False,separators=(',',':')))
            g = trees['maps'][key]
            guide['maps'] = dict(nodes=[[s['name'],s['from'],*pos,s['id']] for s,pos in zip(steps,g['nodes'])],
                                 edges=g['edges'])
        if key in ('06','06R'):
            extra_plans(key, plan, path, guide, UI, site, storm)
        graph = trees[key]
        if isinstance(graph,str):
            graph=trees[graph]
        assert len(graph['nodes'])==len(path['steps'])
        guide['nodes']=[[s['name'],s['from'],*pos,s['id']] for s,pos in zip(path['steps'],graph['nodes'])]
        guide['edges']=graph['edges']
        if key == '01':
            plan = use_storm_campaign(guide, plan, site)
        if 'late' in path:
            index={s['id']:s['n'] for s in path['steps']}
            guide['late']=[[index[s['id']],s['from']] for s in path['late']]
        if key=='06R':
            for field in ('nodes','edges','late','maps'):
                assert heroes['06'][field]==guide.pop(field)
        for stage,level in zip(guide['stages'],LEVELS):
            assert all(stage[f] for f in ('goal','boss','clear'))
            gear={i['inventory_id']:i['additional_text'].splitlines()[0] for i in plan['inventory_slots']
                  if i['level_interval'][0]<=level<=i['level_interval'][1]}
            stage['items']=[gear.get(k,'') for k in SLOTS]
            assert all(stage['items']), (key,level,gear)
            assert all('фокус' not in s.lower() for s in stage['items'])
            for skill in stage['skills']:
                assert skill['id']+'.webp' in assets and skill['name']
        heroes[key]=guide
    for key in ('01','06'):
        heroes[key]['upgrade']={n:targets(n,key=='01') for n in (65,75,90)}
    add_hybrid(heroes,site,assets)
    refresh(site,heroes)
    from lich_loadout import campaign
    campaign(site,heroes['07'])
    return json.dumps(heroes,ensure_ascii=False,separators=(',',':')).encode()

def current_pack(site):
    # Include the selectable progressions only. Keep the original URLs for old bookmarks.
    catalog = read(site/'v2/catalog.json')
    names = []
    for code in catalog['order']:
        guide = read(site/'v2'/f'guide-{code}.json')
        names.append(guide['file'])
        if guide['file']=='10.build':
            names.extend(s['file'] for s in guide['stages'][1:])
        if 'respec' in guide:
            names.append(guide['respec'])
        for key in ('budget','peak'):
            if key in guide:
                names.append(guide[key]['file'])
    assert len(names)==len(set(names))
    with zipfile.ZipFile(site/'plans/current.zip','w') as archive:
        for name in names:
            assert Path(name).name==name and name.endswith('.build')
            item = zipfile.ZipInfo(name,(2026,12,21,0,0,0))
            item.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(item,(site/'plans'/name).read_bytes())
    with zipfile.ZipFile(site/'plans/current.zip') as source, zipfile.ZipFile(site/'plans/liches.zip','w') as archive:
        for item in source.infolist():
            if item.filename.startswith(('06RJ','07','10')):
                archive.writestr(item,source.read(item))
    print(len(names),'current plans')
    return len(catalog['order']),sum(len(read(site/'v2'/f'guide-{k}.json')['stages']) for k in catalog['order'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--prefix',default='/poe2/',help='URL path with a trailing slash')
    parser.add_argument('--assets',type=Path,help='Offline source of checked webp files')
    parser.add_argument('--legacy',type=Path,help='Earlier public directory, to preserve its download URLs')
    args=parser.parse_args()
    if not re.fullmatch(r'/(?:[A-Za-z0-9_-]+/)*', args.prefix):
        parser.error('Invalid URL prefix, e.g. /poe2/ or /')
    site=args.destination.resolve()
    site.mkdir(exist_ok=True,parents=True)
    if any(site.iterdir()):
        raise ValueError('Destination must be empty')
    for folder in ['plans','v2','v2/art','guide','witch']:
        (site/folder).mkdir()
    if args.legacy:
        for folder in ('downloads','witch'):
            for f in (args.legacy/folder).rglob('*'):
                if f.is_file() and not f.is_symlink() and f.suffix in ('.xml','.build','.zip'):
                    to=site/f.relative_to(args.legacy)
                    to.parent.mkdir(exist_ok=True,parents=True)
                    shutil.copyfile(f,to)
    for f in PLANS.glob('*.build'):
        shutil.copyfile(f,site/'witch'/f.name)
    assets=read(UI/'assets.json')
    def art(k):
        url, digest=assets[k]
        assert re.fullmatch(r'[A-Za-z0-9]+\.webp',k) and url.startswith('https://cdn.poe2db.tw/image/')
        if args.assets:
            data=(args.assets/k).read_bytes()
        else:
            with urllib.request.urlopen(url,timeout=20) as res:
                data=res.read(1000000)
        if data[8:12]!=b'WEBP' or hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError(k)
        (site/'v2/art'/k).write_bytes(data)
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(art,assets))
    # Keep the migration guide and downloadable PoB profiles at their original URLs.
    shutil.copytree(UI/'01j',site/'01j')
    payload=make_data(site,assets)
    heroes=json.loads(payload)
    # Keep the older graph while reconstructing the archived endgame profiles.
    # The published jewel alias now follows the same progression as 07.build.
    published = json.loads(payload)
    published['07M']['maps'] = published['07']['maps']
    published['07']['maps'] = {k:published['07'][k] for k in ('nodes','edges')}
    payload = json.dumps(published,ensure_ascii=False,separators=(',',':')).encode()
    summary=maximum(site, heroes)
    resources={'guide.js':(UI/'guide.js').read_bytes(), 'guide.css':(UI/'guide.css').read_bytes(),
               'heroes.json':payload, 'catalog.json':catalog(site, heroes, summary)}
    html=(UI/'index.html').read_text().replace('__GUIDE_ROOT__',args.prefix)
    for name,b in resources.items():
        html=html.replace(name+'?rev',name+'?'+hashlib.sha256(b).hexdigest()[:10])
        (site/'v2'/name).write_bytes(b)
    assert '?rev' not in html
    (site/'index.html').write_text(html)
    # Use the same native exports as the guide. Keep the v2.5 research archive intact.
    current = ROOT/'lab/results/v3.4'
    storm = current.parent/'v3.5/storm'
    edition = current.parent/'v3.6'
    hybrid = current.parent/'v3.8'
    for name in ('07-budget','07-Prism-90','07-act6','07-65','07-66','07-76'):
        shutil.copyfile(hybrid/(name+'.xml'),site/'v2/budget'/(name+'.xml'))
    shutil.copyfile(hybrid/'07-66.xml',site/'v2/budget/07-Atlas-66.xml')
    for path in edition.glob('Storm-*.xml'):
        shutil.copyfile(path,site/'v2/budget'/path.name)
    for path in storm.glob('Storm-*.xml'):
        content=path.read_text().replace('07 · Расчёт на 90-м','10 · Расчёт на 90-м')
        (site/'v2/budget'/path.name).write_text(content)
    for path in hybrid.glob('07-*-ma-*.xml'):
        shutil.copyfile(path,site/'v2/maximum'/path.name)
    for level in (85, 90, 95):
        filename = f'Storm-{level}.xml'
        shutil.copyfile(current.parent/'v4.1'/filename, site/'v2/budget'/filename)
    comparison = ROOT/'lab/results/v2.8'
    from comparison import render_comparison
    shutil.copytree(UI/'compare', site/'compare')
    shutil.copyfile(site/'v2/budget/Storm-90.xml',site/'compare/10.xml')
    render_comparison(site, comparison)
    for key in ('01', '06', '07', '08', '09'):
        profile = site/'v2/budget'/(key+'-budget.xml') if key in ('06','07') else comparison/(key+'.xml')
        if key == '08':
            from witch90 import blood_profile
            blood_profile(profile, site/'compare/08.xml')
        else:
            shutil.copyfile(profile, site/'compare'/(key+'.xml'))
    for file in ('07-66-thunder.xml','07-66-chain.xml'):
        shutil.copyfile(current/file,site/'v2/budget'/file)
    # Stable links to the official searches. Only fixed trade URLs are accepted.
    (site/'go').mkdir(exist_ok=True)
    for offer in read(UI/'market32.json'):
        key, url = offer['slot'], offer['url']
        assert re.fullmatch(r'[a-z0-9_]+', key)
        assert re.fullmatch(r'https://www\.pathofexile\.com/trade2/search/poe2/Conquerors%20of%20Wraeclast/[a-zA-Z0-9_-]+', url)
        (site/'go'/(key+'.html')).write_text(
            '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="referrer" content="no-referrer">'
            '<meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="refresh" content="0;url={url}"><title>Торговля · PoE 2</title>'
            f'<body style="color-scheme:dark;background:#151526;padding:2rem;font:18px system-ui">'
            f'<a style="color:#ffcb60" href="{url}">Открыть поиск на официальной торговой площадке PoE 2 ↗</a></body></html>')
    guides, stages = current_pack(site)
    for sub in ('guide','witch'):
        (site/sub/'index.html').write_text((UI/'legacy.html').read_text().replace('OLD_PATH',sub).replace('__GUIDE_ROOT__',args.prefix))
    print(guides,'guides,',stages,'stages,',len(assets),'images,',len(resources['catalog.json']),'bytes in catalog')
if __name__=='__main__':
    main()
