"""Run from repository root with python3 -B lab/results/v1.7/check.py"""
from pathlib import Path
import csv,gzip,hashlib,json,re,zipfile,sys
import xml.etree.ElementTree as ET
from urllib.parse import unquote
root=Path(__file__).resolve().parent
repo=root.parents[2]
profiles={}
checks=[]
def verify_file(name,data):
 assert name not in profiles,name
 r=ET.fromstring(data)
 assert r.tag=='PathOfBuilding2'
 profiles[name]=(data,r)
def readstr(path):
 return (root/path).read_text()
def rows(path):
 return list(csv.DictReader(readstr(path).splitlines()))
for path in root.rglob('*.zip'):
 if path.name=='quickstart.zip':continue
 with zipfile.ZipFile(path) as a:
  assert not a.testzip() and len(set(a.namelist()))==len(a.namelist()),path
  for n in a.namelist():
   if n.endswith('audit.json'):
    data=json.loads(a.read(n))
    assert not data['errors']
    checks+=data['results']
   if n.endswith('.xml') and path.name in ['profiles.zip','MM-07B-endgame.zip']:
    verify_file(n,a.read(n))
for report in json.loads(gzip.decompress((root/'endgame/audits.json.gz').read_bytes())):
 assert not report['errors']
 checks+=report['results']
verify_file('MM-06B-pair.xml',(root/'storm/MM-06B-pair.xml').read_bytes())
assert len(profiles)==len(checks)==132,(len(profiles),len(checks))
names=set()
for v in checks:
 name=Path(v['path']).name
 assert name in profiles and name not in names,name
 names.add(name)
 assert v['status']=='pass' and not v['failed'] and not v['warnings'],name
 stats={x.get('stat'):x.get('value') for x in profiles[name][1].findall('Build/PlayerStat')}
 assert abs(float(stats['TotalDPS'])-v['metrics']['TotalDPS'])<.01,name
print(len(checks),'audited exports,',sum(len(x['checks']) for x in checks),'checks, 0 warnings')
money=rows('core/limits.csv')
table=rows('core/combat.csv')
alts=rows('core/sensitivity.csv')
am=rows('core/amulets.csv')
assert len(am)==949 and sum(r['status']=='pass' for r in am)==945
assert am[0]['name']=='Jack of all Trades'
assert len(money)==85 and {r['tag'] for r in table}=={r['tag'] for r in money}
assert len(table)==len({(r['tag'],r['scene']) for r in table})==627
for r in table:
 assert int(r['n'])==25000
 assert abs(float(r['total'])-float(r['main'])-float(r['extra']))<.002
 if r['tag'].endswith(('arc','arc18','arc19','lean','burst','both')):assert r['firstP50']==r['hitP50']
 if r['tag'].endswith('burst'):
  assert r['total']==next(q['total'] for q in table if q['tag']==r['tag'][:-5]+'lean' and q['scene']==r['scene'])
scores={(r['tag'],r['scene']):round(float(r['total']))for r in table}
for t,a,b in [('jack',26980,26980),('budget',28175,28175),('budget-arc',29403,29403),('budget-both',30192,28990),('exact-both',32185,30891),('dual-pair-lean',224497,224497)]:
 assert (scores[t,'still'],scores[t,'move'])==(a,b)
for r in alts:
 if r['rule']=='immune':assert float(r['extra'])==0 and float(r['risk'])>=0
 else:assert float(r['total'])+.001>=scores[r['tag'],r['scene']]-.51
for a in [root/'core/evidence.zip']:
 with zipfile.ZipFile(a) as z:
  for f in ('study.py','combat.cpp'):assert z.read(f)==(root/'core'/f).read_bytes()
print(len(table),'scenarios,',sum(int(r['n'])for r in table),'trials,',len(alts),'additional cases')
guides=list(root.rglob('*.md'))+[repo/'docs/FINAL-v1.7.md',repo/'README.md',repo/'docs/START-v1.6.md',repo/'docs/AUTOMATION-v1.6.md',*(repo/'docs/roadmaps-v1.6').glob('*.md')]
for p in guides:
 for link in re.findall(r'\]\(([^)\n]+)\)',p.read_text()):
  rel=unquote(link).split('#',1)[0]
  if not rel or '://' in rel:continue
  assert (p.parent/rel).exists(),(p,link)
with zipfile.ZipFile(root/'quickstart.zip') as ar:
 assert len(ar.namelist())==17
 for n in ar.namelist():
  if n.endswith('.xml'):
   ref=profiles[n][0] if n in profiles else (root.parent/('v1.4/auto' if n.startswith('MM-03B') else 'v1.6/spells')/n).read_bytes()
   assert ref==ar.read(n),n
assert len(list((repo/'docs/roadmaps-v1.6').glob('MM*.md')))==5
print('Quickstart and',len(guides),'guides OK')
