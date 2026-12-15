"""Verify the assembled site and optionally compare every deployed file over HTTPS."""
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
    data = json.loads((folder/'data.json').read_bytes())
    assert len(files)==542 and data['meta']['revision']=='1.7'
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
    assert all(f+'?v=17' in page for f in ('styles.css','app.js'))
    print('Local files verified:',len(files),flush=True)
    return files


def online(url, files):
    root=urlsplit(url)
    assert root.scheme=='https' and root.hostname and root.path.endswith('/')
    assert not root.query and not root.fragment and not root.username
    checks=list(files.items())+[('',files['index.html'])]
    checks+=[(k+'?v=17',files[k]) for k in ('app.js','styles.css','data.json')]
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
