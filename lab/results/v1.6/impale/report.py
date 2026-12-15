"""Reproduce the two tables with Python 3.10+ and the attached native evidence."""
import csv
import gzip
import json
import math
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
SHADES = HERE.parent / 'shadows'
IDS = ('MM-01B-impale-rapid', 'MM-01B-impale-repeat', 'MM-02A-impale-rapid')
if len(sys.argv) > 1:
    path = Path(sys.argv[1])
    subprocess.run([sys.executable, str(HERE.parents[2]/'validate-reimport-audit-v11.py'),
                    str(path/'audit.json'), '--ids', ','.join(IDS)], check=True)
    with zipfile.ZipFile(HERE/'evidence.zip', 'w') as archive:
        for name in ['probe.json', 'audit.json'] + [i+'.xml' for i in IDS]:
            raw = (path/name).read_bytes()
            assert str(path.resolve()).encode() not in raw
            archive.writestr(zipfile.ZipInfo(name), raw, compress_type=zipfile.ZIP_DEFLATED)

with zipfile.ZipFile(HERE/'evidence.zip') as archive:
    assert archive.testzip() is None
    tests = json.loads(archive.read('probe.json'))
    audit = json.loads(archive.read('audit.json'))
    assert {r['id'] for r in audit['results']} == set(IDS)
    assert all(not r['warnings'] and not r['failed'] for r in audit['results'])
    assert audit['status']=='pass' and len(tests)==10
with (SHADES/'cycle.csv').open() as f:
    cycles = {(r['build'],r['variant'],int(r['contact']),int(r['connectedLimit']),r['overlap']):r
              for r in csv.DictReader(f) if r['pulse']=='0'}
with gzip.open(SHADES/'probe.json.gz') as f:
    finish = next(r['attackSpeed'] for r in json.load(f)
                  if r['id']=='MM-01B' and r['pair']=='strong')


def write(name, rows):
    with (HERE/name).open('w', newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def blades(row, contact):
    """Only player attacks can trigger. Waiting for the first eligible hit after cooldown."""
    skills = row['skills']
    repeat = row['style']=='repeat'
    speed = skills['Shadow Assault']['speed']
    cooldown = skills['Impaling Blade']['cooldown']
    times = []
    hits = 0
    for start in range(0,30,5):
        seq, now = 0, start
        while True:
            now += 1/(finish if repeat and seq>=2 else speed)
            if now > start+contact+1e-8:
                break
            hits += 1
            if not times or now >= times[-1]+cooldown-1e-8:
                times.append(now)
            seq = (seq+1) % (4 if repeat else 3)
    return hits, times


def damage(cycle, trial):
    hit = trial['skills']['Shadow Assault']['avg']
    dash = trial['skills']['Shade Dash']['avg']
    dps = (int(cycle['strikes'])*hit + int(cycle['dashes'])*dash)/30
    assert abs(dps-float(cycle['withoutBlast'])) <= .050001
    return dps


comparison = []
for r in tests:
    assert r['linked'] and r['valid'] and r['spirit']==1 and r['res']==[75]*4
    if r['count']==4:
        continue
    blade = r['skills']['Impaling Blade']
    assert blade['id']=='TriggeredImpalingBladePlayerThree' and blade['mana']==0
    assert blade['level']==18 and blade['hit']==100
    variant = 'stock' if r['style']=='rapid' else 'repeat'
    base = next(a for a in tests if all(a[k]==r[k] for k in ('id','style','runes')) and a['count']==4)
    for skill in ('Shadow Assault','Shade Dash'):
        for metric in ('speed','avg','hit'):
            assert r['skills'][skill][metric]==base['skills'][skill][metric]
    for contact in (3,4,5):
        count, times = blades(r,contact)
        assert len(times)==6
        for limit in (1,3,5):
            for mode in (('all','fresh','locked') if variant=='repeat' else ('all',)):
                cycle = cycles[r['id'],variant,contact,limit,mode]
                assert int(cycle['strikes'])==count
                stock = damage(cycle,r)
                comparison.append(dict(build=r['id'],fourth=r['style'],runes=r['runes'],
                    mana=r['skills']['Shadow Assault']['mana'],net=round(r['net'],2),
                    accepted=r['manaOK'],contact=contact,limit=limit,mode=mode,
                    cooldown=blade['cooldown'],opportunities=' '.join(f'{t:.3f}' for t in times),
                    bladeAverage=round(blade['avg'],2),control=round(stock,1),
                    threeHits=round(stock+blade['avg']/10,1),sixHits=round(stock+blade['avg']/5,1)))
assert len(comparison)==63
write('comparison.csv',comparison)

rapid = next(r for r in tests if r['id']=='MM-01B' and r['count']==5 and r['style']=='rapid')
dash = rapid['skills']['Shade Dash']['avg']
blade = rapid['skills']['Impaling Blade']['avg']
thresholds = []
for contact in (3,4,5):
    for limit in (1,3,5):
        control = cycles['MM-01B','stock',contact,limit,'all']
        for variant in ('repeat','fast'):
            low,new,high = [cycles['MM-01B',variant,contact,limit,m] for m in ('locked','fresh','all')]
            possible = int(high['dashes'])-int(low['dashes'])
            newhits = int(new['dashes'])-int(low['dashes'])
            assert low['strikes']==new['strikes']==high['strikes']
            start = damage(low,rapid)
            ref = damage(control,rapid)
            assert abs(damage(high,rapid)-start-possible*dash/30)<1e-6
            # Only rapid+blade has a free fifth socket relative to fast.
            for hits in (0,3,6):
                target = ref+hits*blade/30
                need = max(0,math.floor((target-start)*30/dash)+1)
                thresholds.append(dict(contact=contact,limit=limit,variant=variant,controlBladeHits=hits,
                    control=round(target,1),lost=round(start,1),newOnly=round(damage(new,rapid),1),
                    all=round(damage(high,rapid),1),newHits=newhits,possible=possible,
                    needed=need,reachable=need<=possible))
assert len(thresholds)==54
write('thresholds.csv',thresholds)
