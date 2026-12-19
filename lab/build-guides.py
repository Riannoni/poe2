"""Build the player guides. Legacy downloads are optional and kept at their original URLs."""
import argparse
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
from jewel_endgame import variant

NAMES = ['Грозовой лич', 'Лич теневых клинков', 'Хрономант с мечами',
         'Ткач бурь с мечами', 'Призрачный хрономант', 'Лич хаоса', 'Лич хаоса']
ORDER = ['01','02','03','04','05','06','06R']
SLUGS = ['swords','daggers','chrono','storm','ghost','chaos','rupture']
LEVELS = [15,31,45,53,65,75,90]
SLOTS = ['Weapon1','Offhand1','BodyArmour1','Helm1','Gloves1','Boots1','Belt1','Amulet1','Ring1','Ring2']

def read(file):
    return json.loads(file.read_bytes())

def make_data(site, assets):
    paths = json.loads(re.search(r'^const data=(.+);$',(PLANS/'index.html').read_text(), re.M)[1])
    trees = read(UI/'tree.json')
    heroes = {}
    for key, name, slug in zip(ORDER, NAMES, SLUGS):
        path = paths[slug]
        src = PLANS / path['file']
        plan = read(src)
        guide = read(UI/(key+'.json'))
        assert plan['name'].startswith(key+' · ') and len(guide['stages'])==7
        assert len(guide['asc'])==4 and len(guide['priority'])==3
        assert len(plan['passives']) == len(path['steps'])+8
        for s,p in zip(path['steps'],plan['passives']):
            assert p['additional_text'].splitlines()[0]==f"Шаг {s['n']} · {s['name']}"
        if key in ['02','05']:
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
            guide['respec'] = src.stem+'-jewels.build'
            (site/'plans'/guide['respec']).write_text(json.dumps(build,ensure_ascii=False,separators=(',',':')))
            g = trees['maps'][key]
            guide['maps'] = dict(nodes=[[s['name'],s['from'],*pos,s['id']] for s,pos in zip(steps,g['nodes'])],
                                 edges=g['edges'])
        graph = trees[key]
        if isinstance(graph,str):
            graph=trees[graph]
        assert len(graph['nodes'])==len(path['steps'])
        guide['nodes']=[[s['name'],s['from'],*pos,s['id']] for s,pos in zip(path['steps'],graph['nodes'])]
        guide['edges']=graph['edges']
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
    return json.dumps(heroes,ensure_ascii=False,separators=(',',':')).encode()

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
    # Keep the optional campaign switch independent of the main guide and saved progress.
    shutil.copytree(UI/'01j',site/'01j')
    payload=make_data(site,assets)
    resources={'guide.js':(UI/'guide.js').read_bytes(),'guide.css':(UI/'guide.css').read_bytes(),'heroes.json':payload}
    html=(UI/'index.html').read_text().replace('__GUIDE_ROOT__',args.prefix)
    for name,b in resources.items():
        html=html.replace(name+'?rev',name+'?'+hashlib.sha256(b).hexdigest()[:10])
        (site/'v2'/name).write_bytes(b)
    assert '?rev' not in html
    (site/'index.html').write_text(html)
    for sub in ('guide','witch'):
        (site/sub/'index.html').write_text((UI/'legacy.html').read_text().replace('OLD_PATH',sub).replace('__GUIDE_ROOT__',args.prefix))
    print('6 builds, 7 paths, 49 stages,',len(assets),'images,',len(payload),'bytes of guide data')
if __name__=='__main__':
    main()
