import os,zlib,base64,json,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(os.environ['R'])
import gzip
vs=json.load(gzip.open("fixtures.json.gz","rt"))
def tree(k):return ET.fromstring(zlib.decompress(base64.urlsafe_b64decode(vs[k]['code']+'===')))
def active(t,x):return t.find(x+'/'+x[:-1]+'Set[@id="'+t.find(x).get('active'+x[:-1]+'Set','1')+'"]')
def slot(t,n):return t.find('Items/Item[@id="'+active(t,'Items').find('Slot[@name="'+n+'"]').get('itemId')+'"]')
def gems(t):return [g for g in active(t,'Skills').findall('Skill') if g.get('enabled')!='false']
def stats(t):return {i.get('stat'):i.get('value') for i in t.findall('Build/PlayerStat')}
from copy import deepcopy
P='auto-practical90-aura'
I='ideal100'
S='solo-strongAura'
C='campaign100'
H='recovery100'
cases=[]
def equip(t,key,where):
    old=slot(t,where)
    repl=deepcopy(slot(tree(key),where))
    repl.set('id',old.get('id'))
    t.find('Items').remove(old)
    t.find('Items').append(repl)
def change(t,key,part):
    old=t.find(part)
    t.insert(list(t).index(old),tree(key).find(part))
    t.remove(old)
def crown(t):
    equip(t,S,'Helmet')
    h=slot(t,'Helmet')
    ref=slot(tree(P),'Helmet').text
    h.text=h.text.replace('Quality: 0','Quality: 20\nSockets: S\nRune: Legacy of Greymake').replace('Implicits: 0','Implicits: 2\n'+'\n'.join(x for x in ref.splitlines() if x.startswith('{enchant}{rune}')))
def save(t,name,kind,mode='std'):
    file='gen/'+name+'.xml'
    t.find('Notes').text='MM-07B / 1.7 / '+name
    ET.ElementTree(t).write(file,encoding='unicode')
    cases.append(dict(file=file,name=name,kind=kind,mode=mode))
def profile(k,kind,weapon=I,rings='both',amulet=I,gear=P):
    t=tree(k)
    change(t,P,'Skills')
    for s in ('Helmet','Body Armour','Amulet','Ring 1','Ring 2','Belt','Gloves','Boots'):
        equip(t,gear,s)
    for s in ('Weapon 1','Weapon 2'):
        equip(t,weapon,s)
    equip(t,amulet,'Amulet')
    if rings in ['both','fire']:equip(t,H,'Ring 1')
    if rings=='both':equip(t,H,'Ring 2')
    if kind in ('focus','crownpair'):crown(t)
    if kind=='focus':equip(t,S,'Weapon 2')
    return t
Path('gen').mkdir(exist_ok=True)
for k in (P,C,I,H):
    save(tree(k),k,'pair','orig')
    for kind in ('focus','pair','crownpair'):
        t=profile(k,kind)
        save(t,k+'-'+kind,kind)
    for kind in ('focus','pair'):
        save(profile(k,kind,weapon=P),k+'-messer-'+kind,kind)
for k in (P,C,I,H):
    for kind in ('focus','crownpair'):
        save(profile(k,kind,rings='fire'),k+'-fire-'+kind,kind)
for row in cases:
    row['rage']='-messer-' not in row['name'] and '-fire-' not in row['name'] and (row['kind']!='crownpair' or row['mode']=='orig')
    row['export']=row['rage'] and row['mode']=='std' and row['name'].split('-')[0]!='recovery100'
cases.sort(key=lambda i: (not i['export'],not i['rage']))
json.dump(cases,open('cases.json','w'))
