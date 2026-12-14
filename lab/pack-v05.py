#!/usr/bin/env python3
"""Package Witch sword research, preserve explicitly selected prior pool."""
import base64,csv,hashlib,json,pathlib,re,sys,xml.etree.ElementTree as ET,zipfile,zlib,shutil
P=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);root=pathlib.Path(__file__).resolve().parent.parent
dest=root/'lab/results/v0.5';dest.mkdir(parents=True,exist_ok=True)
builddir=root/'builds/v0.5';builddir.mkdir(parents=True,exist_ok=True)
pobdir=root/'pob/v0.5';pobdir.mkdir(parents=True,exist_ok=True)
load=lambda f:json.loads((out/f).read_text())
d=load('witch-final-v05.json');baseline=load('witch-baseline-v05.json')
opts=[r for k in ['dual','sword'] for r in load(f'witch-opt-v05-{k}.json')['results']]
skills=[r for k in ['dual','sword'] for r in load(f'witch-skills-v05-{k}.json')['results']]
trees=[r for k in ['dual','sword'] for r in load(f'witch-tree-v05-{k}.json')['results']]
bases=load('witch-bases-sweep-v05-all.json')['results']
rot=list(csv.DictReader((out/'rotation-v05.csv').open()))
def write_csv(name,rows):
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with (dest/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
nodes={}
s=(P/'src/TreeData/1_0/tree.lua').read_text()
for m in re.finditer(r'^\t\t\[(\d+)\]=\{\n(.*?)^\t\t\},',s,re.M|re.S):
 block=m[2]; sid=re.search(r'\bstringId="([^"]+)"',block);n=re.search(r'\bname="([^"]+)"',block)
 if sid:nodes[m[1]]=(sid[1],n[1] if n else sid[1],'isAscendancyStart=true' in block)
oldhtml=(root/'planner-v0.4.html').read_text()
old=json.loads(oldhtml.split('const D=',1)[1].split(';const cols=',1)[0])
selected=['MM-02A','MM-01B','MM-03B','MM-03A','MM-06B']
scope={'selected':selected,'archived':['MM-06'],'research':['MM-07A','MM-07B'],'notes':'Five selected by user; new Witch sword candidates remain research until explicitly chosen.'}
(root/'lab/active-pool.json').write_text(json.dumps(scope,indent=2)+'\n')
summary=[];detail={};codes={}
for id in selected:
 row=next(x for x in old['summary'] if x['variant']==id);row['status']='Выбран';summary.append(row)
 detail[id]=old['detail'][id];detail[id]['revision']='0.4'
for r in d['results']:
 kind=r['kind'];id='MM-07B' if kind=='dual' else 'MM-07A'
 name='Stormlich — два меча' if kind=='dual' else 'Stormlich — двуручный меч'
 m=r['normal'];assert m['netNoLeech']>=20 and m['SpiritUnreserved']==10
 assert all(m[k]>=75 for k in ['FireResist','ColdResist','LightningResist','ChaosResist'])
 p=out/r['file'];raw=p.read_bytes()
 assert not any(x in raw for x in [b'/home/infraops',b'192.168.',b'Xavok'])
 (pobdir/f'{id}.xml').write_bytes(raw)
 code=base64.urlsafe_b64encode(zlib.compress(raw,9)).decode().rstrip('=')
 assert zlib.decompress(base64.urlsafe_b64decode(code+'='*(-len(code)%4)))==raw
 codes[id]=code
 xml=ET.fromstring(raw);spec=xml.find('.//Spec');hashes=spec.attrib['nodes'].split(',')
 assert spec.attrib['ascendancyInternalId']=='Witch3'
 hashes=[h for h in hashes if h!='54447' and not nodes[h][2]]
 assert len(hashes)==118,(id,len(hashes))
 override=spec.find('Overrides/AttributeOverride');attrmap={}
 if override is not None:
  for key,label in [('dexNodes','Ловкость'),('intNodes','Интеллект'),('strNodes','Сила')]:
   attrmap.update({h:label for h in override.attrib.get(key,'').split(',') if h})
 tree=json.loads((root/'trees/MM-03.json').read_text())
 order={str(n['hash']):i for i,n in enumerate(tree['order'])}
 hashes.sort(key=lambda h:(order.get(h,10000),int(h)))
 passes=[]
 for h in hashes:
  sid,n,_=nodes[h];passes.append({'id':sid,'level_interval':[90,100],'additional_text':n+(' — '+attrmap[h] if h in attrmap else '')})
 assert len({x['id'] for x in passes})==118
 skillsout=[];groups=[]
 for sg in xml.findall('.//SkillSet/Skill'):
  if sg.attrib.get('source'):continue
  gems=sg.findall('Gem')
  if not gems:continue
  gem=gems[0];gid=gem.attrib['gemId'];skill=gem.attrib['nameSpec']
  optional=sg.attrib.get('enabled')=='false'
  if optional and skill!=r.get('chosenCurse',{}).get('name'):continue
  suffix=' — вручную, условный эффект; отключён в контрольном PoB.' if optional else ' — конечная связка PoB.'
  sups=[{'id':g.attrib['gemId'],'additional_text':g.attrib['nameSpec']+' — конечная связка PoB.'} for g in gems[1:] if g.attrib.get('enabled')!='false']
  skillsout.append({'id':gid,'level_interval':[90,100],'additional_text':skill+' (ур. '+gem.attrib['level']+')'+suffix,'support_skills':sups})
  groups.append({'name':skill+(' (вручную)' if optional else ''),'level':gem.attrib['level'],'supports':[g['additional_text'].split(' — ')[0] for g in sups]})
 assert len(groups[0]['supports'])==5
 if kind=='dual':assert not any('Blade Plunge' in g['name'] for g in groups)
 items=xml.find('Items');iset=items.find("ItemSet[@id='"+items.attrib['activeItemSet']+"']")
 byid={it.attrib['id']:it.text.strip().replace('\\n','\n') for it in items.findall('Item')}
 gear={sl.attrib['name']:byid[sl.attrib['itemId']] for sl in iset.findall('Slot') if sl.attrib.get('itemId') in byid and sl.attrib['itemId']!='0' and 'Swap' not in sl.attrib['name'] and 'Set 3' not in sl.attrib['name']}
 known={'Weapon 1':'Weapon1','Weapon 2':'Offhand1','Body Armour':'BodyArmour1','Helmet':'Helm1','Gloves':'Gloves1','Boots':'Boots1'}
 inv=[{'inventory_id':known[k],'additional_text':val} for k,val in gear.items() if k in known]
 draft={'name':id+' · '+name+' [0.5]','author':'Melee Mage Lab','link':'https://github.com/Riannoni/poe2','description':'Исследовательский конечный профиль Witch/Lich, P3 90/110+8, не план прокачки. Нативный PoB v0.26.0, импорт в клиент не проверен. Мечи: '+r['base']+'. Дух 90/100. Despair вручную; выключено для базового DPS. Атрибуты выбрать вручную по пометкам. Полные предметы в XML/планировщике.','ascendancy':spec.attrib['ascendancyInternalId'],'passives':passes,'skills':skillsout,'inventory_slots':inv}
 (builddir/f'{id}.build').write_text(json.dumps(draft,ensure_ascii=False,indent=2)+'\n')
 rr=next(x for x in rot if x['kind']==kind and x['scenario']=='utility_20pct_move')
 row={'variant':id,'build':name,'status':'Исследование','dps':m['TotalDPS'],'net_mana_no_leech':m['netNoLeech'],'ehp_zero_wind':m['TotalEHP'],'ehp_three_wind':r['states']['wind3']['TotalEHP'],'physical_max_hit':m['PhysicalMaximumHitTaken'],'life':m['Life'],'es':m['EnergyShield'],'evade':m.get('EvadeChance'),'res_fire':m['FireResist'],'res_cold':m['ColdResist'],'res_lightning':m['LightningResist'],'res_chaos':m['ChaosResist'],'spirit_unreserved':m['SpiritUnreserved'],'supports':' + '.join(groups[0]['supports']),'rotation_primary_only_dps':float(rr['primary_dps_only']),'rotation_min_mana_pct':float(rr['min_mana_pct']),'rotation_stalls':int(rr['resource_stalls'])}
 summary.append(row);detail[id]={'label':name,'groups':groups,'gear':gear,'passives':passes,'metrics':m,'code':code,'revision':'0.5'}
write_csv('final-summary.csv',summary)
write_csv('ascendancy-comparison.csv',[{'kind':r['kind'],'tag':r['tag'],'asc':r['asc'],'valid':r.get('valid',False),'dps':r.get('normal',{}).get('TotalDPS'),'net_mana_no_leech':r.get('normal',{}).get('netNoLeech'),'net_life_no_leech':r.get('normal',{}).get('netLifeNoLeech'),'ehp':r.get('normal',{}).get('TotalEHP'),'physical_max_hit':r.get('normal',{}).get('PhysicalMaximumHitTaken'),'low_mana_dps':r.get('lowMana',{}).get('TotalDPS')} for r in baseline['results']])
write_csv('skills-screen.csv',[{'kind':r['kind'],'tag':r['tag'],'skill':r['skill'],'label':r.get('label'),'compatible':r.get('compatible',False),'valid':r.get('valid',False),'dps':r.get('metrics',{}).get('TotalDPS'),'net_mana_no_leech':r.get('metrics',{}).get('netNoLeech'),'net_life':r.get('metrics',{}).get('netLife'),'error':r.get('error','').split('\n')[0]} for r in skills])
write_csv('optimization.csv',[{'kind':r['kind'],'tag':r['tag'],'gear':r['gear'],'stage':r['stage'],'eligible':r['eligible'],'dps':r['metrics']['TotalDPS'],'net_mana_no_leech':r['metrics']['netNoLeech'],'net_life':r['metrics']['netLife'],'physical_max_hit':r['metrics']['PhysicalMaximumHitTaken'],'supports':' + '.join(r['supports'])} for r in opts])
write_csv('base-comparison.csv',[{'kind':r['kind'],'base':r['base'],'valid':r['valid'],'dps':r['metrics']['TotalDPS'],'net_mana_no_leech':r['metrics']['netNoLeech'],'physical_max_hit':r['metrics']['PhysicalMaximumHitTaken']} for r in bases])
write_csv('tree-comparison.csv',[{'kind':r['kind'],'target':r['target'],'path':r['path'],'valid':r['valid'],'native_leaf_tests':r['tested'],'dps':r['metrics']['TotalDPS'],'net_mana_no_leech':r['metrics']['netNoLeech'],'physical_max_hit':r['metrics']['PhysicalMaximumHitTaken'],'removed':' + '.join(x['name'] for x in r['removed'])} for r in trees])
write_csv('matched-weapon-controls.csv',[{'id':r['id'],'kind':r['kind'],'base':r['base'],'valid':r['valid'],'dps':r['metrics']['TotalDPS'],'net_mana_no_leech':r['metrics']['netNoLeech'],'physical_max_hit':r['metrics']['PhysicalMaximumHitTaken']} for r in d['controls']])
write_csv('defence.csv',[{'kind':r['kind'],'case':a['case'],'valid':a['valid'],'dps':a['metrics']['TotalDPS'],'ehp':a['metrics']['TotalEHP'],'physical_max_hit':a['metrics']['PhysicalMaximumHitTaken'],'armour':a['metrics']['Armour'],'es':a['metrics']['EnergyShield']} for r in d['results'] for a in r['armour']])
write_csv('curse-states.csv',[{'kind':r['kind'],'case':a['name'],'valid':a['valid'],'dps':a['metrics']['TotalDPS'],'cast_mana':a['cast']['ManaCost'],'physical_max_hit':a['metrics']['PhysicalMaximumHitTaken']} for r in d['results'] for a in r['curses']])
shutil.copyfile(out/'rotation-v05.csv',dest/'rotation.csv')
(dest/'pob-codes.json').write_text(json.dumps(codes,indent=2)+'\n')
patterns=['witch-*.json','witch-*.log','V05-*.xml','gear-v05.json','rotation-v05.csv']
files=sorted({p for pat in patterns for p in out.glob(pat) if p.is_file()})
with zipfile.ZipFile(dest/'native-fixtures.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:
  b=p.read_bytes()
  if p.suffix=='.log':b=re.sub(rb'/home/[^\s"\']+',b'[local-path]',b)
  assert not any(x in b for x in [b'/home/infraops',b'192.168.',b'Xavok']),p.name
  z.writestr(zipfile.ZipInfo(p.name,date_time=(2026,12,14,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with zipfile.ZipFile(dest/'native-fixtures.zip') as z:assert z.testzip() is None
newdata=json.dumps({'summary':summary,'detail':detail},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
page=oldhtml.split('const D=',1)[0]+'const D='+newdata+';const cols='+oldhtml.split(';const cols=',1)[1]
page=page.replace('Melee Mage Lab 0.4','Melee Mage Lab 0.5').replace('Melee Mage Lab / 0.4','Melee Mage Lab / 0.5')
page=page.replace('["build","Сборка"],["dps","DPS"]','["build","Сборка"],["status","Статус"],["dps","DPS"]')
page=page.replace('pob/v0.4/"+id','pob/v"+b.revision+"/"+id').replace('builds/v0.4/"+id','builds/v"+b.revision+"/"+id').replace('lab/results/v0.4','lab/results/v0.5')
page=page.replace('P3 / уровень 90','5 выбранных билдов + 2 исследовательских кандидата Witch/Lich. P3 / уровень 90')
(root/'planner-v0.5.html').write_text(page)
(dest/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in sorted(dest.iterdir()) if p.is_file() and p.name not in ['README.md','SHA256SUMS']))
print('PACK_V05_OK',len(summary),len(codes),len(files),len(baseline['results']),len(skills),len(opts),len(bases),sum(x['tested'] for x in trees))
