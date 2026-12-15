"""Read the pinned offline 1.4 archive and check the three permanent tattoo choices."""
import base64
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import zlib
import zipfile
import xml.etree.ElementTree as ET

here=Path(__file__).resolve().parent
archive=here.parents[3]/'offline-guide-v1.4.zip'
with zipfile.ZipFile(archive) as f:
    html=f.read('planner-v1.4.html').decode('utf8')
data=json.JSONDecoder().raw_decode(html.split('window.OFFLINE=',1)[1])[0]
tests=('Ngamahu','Tasalio','Tawhoa')
attributes=('+5 to Strength','+5 to Intelligence','+5 to Dexterity')
resists=('+5% to Fire Resistance','+5% to Cold Resistance','+5% to Lightning Resistance')
wanted={'Venom Draught':'25% increased Mana Regeneration Rate',
        'Tribal Medicine':'30% increased Global Armour, Evasion and Energy Shield',
        'Goddess of Justice':'30% increased Life Recovery from Flasks',
        'Medallion':'30% increased Charm Charges Gained  +1 Charm Slot'}
modes={attributes:'Характеристики',resists:'Сопротивления',(None,None,None):'До татуировок'}
rows=[]
for b in data['builds']:
    for v in b['campaignProfiles']+b['variants']:
        raw=zlib.decompress(base64.urlsafe_b64decode(v['code']+'==='))
        x=ET.fromstring(raw)
        level=int(x.find('Build').get('level'))
        args={e.get('name'):e.get('string') for e in x.findall('Config/ConfigSet/Input') if e.get('name','').startswith('quest') and e.get('string')}
        choice=tuple(args.get(f"questAct 4Halls Of The Dead{t}'s Test") for t in tests)
        other=[]
        for k,value in wanted.items():
            found=[s for name,s in args.items() if name.endswith(k)]
            assert not found or found==[value], (v['download'],k,found)
            other.append('Да' if found else '—')
        scores={p.get('stat'):float(p.get('value')) for p in x.findall('Build/PlayerStat') if p.get('stat') in ('Str','Int','Dex','ReqStr','ReqInt','ReqDex')}
        delta=[round(scores[k]-scores['Req'+k]) if k in scores and 'Req'+k in scores else '' for k in ['Str','Int','Dex']]
        if choice==resists:
            local=here.parents[1]/'v1.4'/'campaign'/Path(v['download']).name
            if not local.exists():
                local=next(a for a in (here.parents[1]/'v1.4'/'campaign').glob(f'MM-*-{level}.xml') if a.read_bytes()==raw)
            assert local.read_bytes()==raw
            path=str(local.relative_to(here.parents[3]))
        else:
            path=''
        rows.append([v['download'],level,modes[choice],*other,*delta,path,hashlib.sha256(raw).hexdigest()])
counts=Counter(r[2] for r in rows)
assert counts==Counter({'Сопротивления':20,'Характеристики':108,'До татуировок':20})
assert len(set(r[0] for r in rows))==148
assert {r[1] for r in rows if r[2]=='Сопротивления'}=={53,60,65,75}
with (here/'tattoos-v14.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['Файл выгрузки 1.4','Уровень','Татуировки','Регенерация маны','Защита','Восстановление от флакона','Заряды оберега','Запас силы','Запас интеллекта','Запас ловкости','Исходный XML с расхождением','SHA-256 XML'])
    w.writerows(rows)
print(counts)
print('Rows with any attribute margin <5:',[r[0] for r in rows if r[2]=='Характеристики' and any(v!='' and v<5 for v in r[7:10])])
print('Unknown attributes:',sum('' in r[7:10] for r in rows))
# Also check the new campaign in the same checkout if it is included.
current=here.parent/'campaign'
if current.is_dir():
    verified=0
    for build in ['MM-01B','MM-02A','MM-03B','MM-06B','MM-07B']:
        for level in (31,45,53,60,65,75):
            file=current/f'{build}-{level}.xml'
            x=ET.parse(file)
            args={e.get('name'):e.get('string') for e in x.findall('Config/ConfigSet/Input') if e.get('name','').startswith('quest') and e.get('string')}
            for key,minimum in [('Medallion',31),('Venom Draught',45),('Goddess of Justice',53),('Tribal Medicine',53)]:
                if level>=minimum:
                    assert [s for name,s in args.items() if name.endswith(key)]==[wanted[key]], (file,key)
            choice=tuple(args.get(f"questAct 4Halls Of The Dead{t}'s Test") for t in tests)
            assert choice==(attributes if level>=53 else (None,None,None)),file
            verified+=1
    print('Campaign 1.5 checks:',verified)
