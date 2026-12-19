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
    assert list(data) == ['01','02','03','04','05','06','06R']
    assert len({hero['file'] for hero in data.values()}) == 7
    art = json.loads((Path(__file__).resolve().parents[1]/'web/guides/assets.json').read_bytes())
    for name, (_, sha) in art.items():
        assert files['v2/art/'+name] == sha, name
    for code, hero in data.items():
        plan = json.loads((folder/'plans'/hero['file']).read_bytes())
        assert plan['name'].startswith(code+' · ')
        route = data[code[:2]]
        length = 123 if code.startswith('06') else 110
        assert len(route['nodes']) == length
        assert len(plan['passives']) == len({p['id'] for p in plan['passives']}) == length+8
        edges = {tuple(sorted(e)) for e in route['edges']}
        assert all(1 <= a < b <= length for a,b in edges)
        for i,(name,prev,x,y,major) in enumerate(route['nodes'],1):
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
        assert len(hero['trials']) == 8 and len(hero['stages']) == 7
        for s in hero['stages']:
            assert len(s['items']) == 10 and all(s['items'])
            assert all(s[k] for k in ('clear','boss','goal','skills'))
            for gem in s['skills']:
                assert gem['id']+'.webp' in art and len(gem['supports']) <= 5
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
