import os,json,gzip,zipfile,subprocess,sys,hashlib
from pathlib import Path
from summary import collect
collect()
R=Path(os.environ['R'])
reports=[]
for src,audit in [('inputs','audit'),('adjustments','audit-jack'),('endpoints','audit-stock')]:
    records=json.load(open(src+'.json'))
    p=Path(audit+'.json')
    subprocess.run([sys.executable,str(R/'lab/validate-reimport-audit-v11.py'),str(p),'--ids',','.join(row['id'] for row in records)],check=True)
    rep=json.load(p.open());assert all(r['warnings']==0 for r in rep['results'])
    for row in rep['results']:
        row['path']=Path(row['path']).name
        m=json.load(open('rows/'+row['id'].split('/')[1]+'-rage.json'))
        assert abs(row['metrics']['TotalDPS']-m['m']['TotalDPS'])<.001
        assert row['config']['effective']['enemyLevel']==82 and row['config']['effective']['enemyIsBoss']=='Pinnacle'
    rep['input']=src+'.json'
    reports.append(rep)
for f in Path('stockrows').glob('*.json'):
    reference=json.load(open('rows/'+f.name));copy=json.load(f.open())
    assert copy['samples']==reference['samples'] and copy['r']==reference['r']
files=sorted([Path(r['path']) for rep in reports for r in rep['results']])
assert len(set(files))==len(files)==19 and len(list(Path('rows').glob('*.json')))==68
with zipfile.ZipFile('MM-07B-endgame.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in files:
        assert all(t not in p.read_text() for t in ('/home/','/out/','ssh-mcp','/workdir/','/lab/'))
        z.write(p)
assert zipfile.ZipFile('MM-07B-endgame.zip').testzip() is None
def compress(name,data):
    raw=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    assert all(t.encode() not in raw for t in ('/home/','ssh-mcp','/workdir/'))
    Path(name+'.json.gz').write_bytes(gzip.compress(raw,mtime=0))
compress('audits',reports)
compress('native',[json.load(p.open()) for p in sorted(Path('rows').glob('*.json'))])
print(len(files),'exports',sum(len(r['checks']) for a in reports for r in a['results']),'checks')
