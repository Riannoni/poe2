#!/usr/bin/env python3
"""Package v0.4 native results, final PoB builds and explicitly endgame-only client drafts."""
import base64,csv,hashlib,html,json,pathlib,re,sys,xml.etree.ElementTree as ET,zipfile,zlib,shutil
P=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);root=pathlib.Path(__file__).resolve().parent.parent
dest=root/'lab/results/v0.4';dest.mkdir(parents=True,exist_ok=True)
builddir=root/'builds/v0.4';builddir.mkdir(parents=True,exist_ok=True)
pobdir=root/'pob/v0.4';pobdir.mkdir(parents=True,exist_ok=True)
load=lambda f:json.loads((out/f).read_text())
spirit=load('spirit-v04.json');audit=load('audit-v04.json')
compare=load('compare-v04.json');offence=load('offence-sweep-v04.json');attrs=load('attributes-v04.json');passives=load('phantom-passives-v04.json')
support=[j for p in sorted(out.glob('support-v04-*.json')) for j in json.loads(p.read_text())['jobs']]
assert len(support)==8 and len(spirit['picks'])==6 and len(audit['variants'])==6
def write_csv(name,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (dest/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
nodes={}
s=(P/'src/TreeData/1_0/tree.lua').read_text()
for m in re.finditer(r'^\t\t\[(\d+)\]=\{\n(.*?)^\t\t\},',s,re.M|re.S):
    block=m[2]; sid=re.search(r'\bstringId="([^"]+)"',block);n=re.search(r'\bname="([^"]+)"',block)
    if sid:nodes[m[1]]=(sid[1],n[1] if n else sid[1],'isAscendancyStart=true' in block)
labels={'MM-01B':'Shadowblade Lich — кинжалы','MM-02A':'Phantom Chronomancer — кинжалы','MM-03A':'Stormblade Chronomancer — двуручный меч','MM-03B':'Stormblade Chronomancer — два меча','MM-06':'Stormweaver — двуручный меч','MM-06B':'Stormweaver — два меча'}
trees={i:json.loads((root/'trees'/f'{i}.json').read_text()) for i in ['MM-01','MM-02','MM-03']}
rot=list(csv.DictReader((out/'rotation-v04.csv').open()))
summary=[];codes={};detail={};effects=[]
for v in audit['variants']:
    id=v['id'];pick=spirit['picks'][id];m=pick['zero'];full=pick['full']
    assert abs(m['TotalDPS']-v['pinned']['TotalDPS'])<.01
    assert all(m[k]>=75 for k in ['FireResist','ColdResist','LightningResist','ChaosResist'])
    assert m['netNoLeech']>=20 and m['SpiritUnreserved']==10
    p=out/pick['file'];raw=p.read_bytes()
    assert not any(x in raw for x in [b'/home/infraops',b'192.168.',b'Xavok'])
    (pobdir/f'{id}.xml').write_bytes(raw)
    code=base64.urlsafe_b64encode(zlib.compress(raw,9)).decode().rstrip('=')
    assert zlib.decompress(base64.urlsafe_b64decode(code+'='*(-len(code)%4)))==raw
    codes[id]=code
    xml=ET.fromstring(raw);spec=xml.find('.//Spec');hashes=spec.attrib['nodes'].split(',')
    tree=trees['MM-01' if id=='MM-01B' else 'MM-02' if id=='MM-02A' else 'MM-03']
    hashes=[h for h in hashes if h!=str(tree['root']['hash']) and not nodes[h][2]]
    assert len(hashes)==118,(id,len(hashes),tree['root'])
    override=spec.find('Overrides/AttributeOverride');attrs_by_hash={}
    if override is not None:
        for key,label in [('dexNodes','Ловкость'),('intNodes','Интеллект'),('strNodes','Сила')]:
            attrs_by_hash.update({h:label for h in override.attrib.get(key,'').split(',') if h})
    # Retain known path order; this is a final-only tree, not a levelling plan.
    order={str(n['hash']):i for i,n in enumerate(tree['order']+tree['ascendancy'])}
    hashes.sort(key=lambda h:(order.get(h,10000),int(h)))
    passes=[]
    for h in hashes:
        sid,n,_=nodes[h]
        passes.append({'id':sid,'level_interval':[90,100],'additional_text':n+(' — '+attrs_by_hash[h] if h in attrs_by_hash else '')})
    assert len(set(x['id'] for x in passes))==118,(id,'duplicate passive string IDs')
    oldid='MM-06' if id=='MM-06B' else id
    old=json.loads((root/'builds/v0.2'/f'{oldid}.build').read_text())
    oldskills={x['id']:x for x in old['skills']}
    skills=[];groups=[]
    for sg in xml.findall('.//SkillSet/Skill'):
        if sg.attrib.get('source') or sg.attrib.get('enabled')=='false':continue
        gems=sg.findall('Gem')
        if not gems:continue
        gem=gems[0];gid=gem.attrib['gemId'];name=gem.attrib['nameSpec']
        supports=[{'id':g.attrib['gemId'],'additional_text':g.attrib['nameSpec']+' — конечная связка PoB.'} for g in gems[1:] if g.attrib.get('enabled')!='false']
        skills.append({'id':gid,'level_interval':[90,100],'additional_text':name+' (ур. '+gem.attrib['level']+') — конечная связка PoB.','support_skills':supports})
        groups.append({'name':name,'level':gem.attrib['level'],'supports':[g['additional_text'].split(' — ')[0] for g in supports]})
    if id in ['MM-03B','MM-06B']:assert 'Blade Plunge' not in [g['name'] for g in groups]
    assert len(groups[0]['supports'])==5,(id,groups[0])
    items=xml.find('Items');iset=items.find("ItemSet[@id='"+items.attrib['activeItemSet']+"']")
    byid={it.attrib['id']:it.text.strip().replace('\\n','\n') for it in items.findall('Item')}
    gear={sl.attrib['name']:byid[sl.attrib['itemId']] for sl in iset.findall('Slot') if sl.attrib.get('itemId') in byid and sl.attrib['itemId']!='0' and 'Swap' not in sl.attrib['name'] and 'Set 3' not in sl.attrib['name']}
    known={'Weapon 1':'Weapon1','Weapon 2':'Offhand1','Body Armour':'BodyArmour1','Helmet':'Helm1','Gloves':'Gloves1','Boots':'Boots1'}
    inv=[{'inventory_id':known[k],'additional_text':val} for k,val in gear.items() if k in known]
    draft={'name':id+' · '+labels[id]+' [0.4]','author':'Melee Mage Lab','link':'https://github.com/Riannoni/poe2','description':'Конечный профиль P3 (90/110+8), не план прокачки. Нативный PoB v0.26.0, импорт в клиент не проверен. Атрибуты выбрать вручную по пометкам. Дух 90/100. Все предметы и точные камни — в XML/планировщике. Навыки Восхождения получаются из дерева, не покупаются.','ascendancy':spec.attrib['ascendancyInternalId'],'passives':passes,'skills':skills,'inventory_slots':inv}
    (builddir/f'{id}.build').write_text(json.dumps(draft,ensure_ascii=False,indent=2)+'\n')
    r=next(r for r in rot if r['variant']==id and r['scenario']=='utility_20pct_move')
    summary.append({'variant':id,'build':labels[id],'dps':m['TotalDPS'],'net_mana_no_leech':m['netNoLeech'],'ehp_zero_wind':m['TotalEHP'],'ehp_three_wind':full['TotalEHP'],'physical_max_hit':m['PhysicalMaximumHitTaken'],'life':m['Life'],'es':m['EnergyShield'],'evade':m.get('EvadeChance'),'res_fire':m['FireResist'],'res_cold':m['ColdResist'],'res_lightning':m['LightningResist'],'res_chaos':m['ChaosResist'],'spirit_unreserved':m['SpiritUnreserved'],'supports':' + '.join(groups[0]['supports']),'rotation_primary_only_dps':r['primary_dps_only'],'rotation_min_mana_pct':r['min_mana_pct'],'rotation_stalls':r['resource_stalls']})
    detail[id]={'label':labels[id],'groups':groups,'gear':gear,'passives':passes,'metrics':m,'code':code}
    for a in v['actions']:
        if a['effect'] in ['Grasp of Darkness','Backstab','Shade Dash','Buried Blade','Gale Force']:
            for n in [0,1,2,3]:
                effects.append({'variant':id,'group':a['group'],'effect':a['effect'],'stat_index':a['statIndex'],'label':a.get('requestedLabel'),'native_average_damage':a.get('AverageDamage',0),'assumed_events_per_10s':n,'isolated_contribution_per_s':a.get('AverageDamage',0)*n/10})
write_csv('final-summary.csv',summary)
write_csv('comparison.csv',[{'variant':r['variant'],'case':r['case'],'tier':r['tier'],'valid':r['valid'],'warnings':len(r['warnings']),'normal_dps':r['normal']['TotalDPS'],'alternate_dps':r['alternate']['TotalDPS'],'net_no_leech':r['normal']['netNoLeech'],'ehp':r['normal']['TotalEHP'],'physical_max_hit':r['normal']['PhysicalMaximumHitTaken']} for r in compare['results']])
write_csv('support-best.csv',[{'variant':j['variant'],'skill':j['skill'],'tests':len(j['rows']),'base_dps':j['base']['metrics']['TotalDPS'],'selected_dps':j['selected']['metrics']['TotalDPS'],'net_no_leech':j['selected']['metrics']['netNoLeech'],'supports':' + '.join(j['selected']['supports'])} for j in support])
write_csv('offence-summary.csv',[{'variant':r['variant'],'case':r['case'],'eligible':r['eligible'],'dps':r['metrics']['TotalDPS'],'net_no_leech':r['metrics']['netNoLeech'],'physical_max_hit':r['metrics']['PhysicalMaximumHitTaken'],'ehp':r['metrics']['TotalEHP']} for r in offence['results']])
write_csv('spirit-summary.csv',[{'variant':r['variant'],'case':r['case'],'eligible':r['eligible'],'spirit_unreserved':r['zero']['SpiritUnreserved'],'ehp_zero_wind':r['zero']['TotalEHP'],'ehp_three_wind':r['full']['TotalEHP'],'physical_max_hit':r['zero']['PhysicalMaximumHitTaken']} for r in spirit['rows']])
write_csv('effect-sensitivity.csv',effects)
shutil.copyfile(out/'rotation-v04.csv',dest/'rotation.csv')
(dest/'pob-codes.json').write_text(json.dumps(codes,indent=2)+'\n')
# Full raw test reports, intermediate native fixtures, exact affix manifests and bounded logs.
patterns=['*v04*.json','V04-*.xml','rotation-v04.csv','compare-v04.log','support-*.log','offence-sweep.log','attributes.log','phantom-passives.log','spirit.log','audit-v04.log']
files=sorted({p for pat in patterns for p in out.glob(pat) if p.is_file()})
with zipfile.ZipFile(dest/'native-fixtures.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in files:
        b=p.read_bytes()
        if p.suffix=='.log':
            b=re.sub(rb'/home/[^\s"\']+',b'[local-path]',b)
        assert not any(x in b for x in [b'/home/infraops',b'192.168.',b'Xavok']),p.name
        z.writestr(zipfile.ZipInfo(p.name,date_time=(2026,12,14,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with zipfile.ZipFile(dest/'native-fixtures.zip') as z:assert z.testzip() is None
# Standalone offline planner; real comparison data, no network dependencies.
data=json.dumps({'summary':summary,'detail':detail},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Melee Mage Lab 0.4</title>
<style>body{margin:0;background:#10151d;color:#e6edf6;font:15px system-ui,sans-serif}main{max-width:1180px;margin:auto;padding:28px}h1{font-size:30px}h2{font-size:21px}p,small{color:#b4c3d6}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:10px;border-bottom:1px solid #354354}th:first-child,td:first-child{text-align:left}th{cursor:pointer;color:#a6c8ff}button,select{background:#24384e;border:1px solid #57718e;color:#eef6ff;border-radius:6px;padding:8px;cursor:pointer}pre,textarea{white-space:pre-wrap;overflow-wrap:anywhere;background:#192330;border:1px solid #344356;border-radius:6px;padding:12px;color:#e6edf6}textarea{width:94%;height:100px}details{margin:8px 0}a{color:#99c6ff}.scroll{overflow-x:auto}.panel{background:#192330;border:1px solid #344356;border-radius:10px;padding:16px;margin-top:16px}</style>
<main><h1>PoE 2 — Melee Mage Lab / 0.4</h1><p>P3 / уровень 90 / 110 + 8 очков / Pinnacle 82. Нативный PoB 0.26.0. Не игровой замер; равенство цен не подтверждено.</p>
<div class="scroll"><table><thead><tr id="head"></tr></thead><tbody id="rows"></tbody></table></div>
<p>Клик по заголовку — сортировка. EHP без накопленных стадий Wind Dancer; с 3 стадиями — условный сценарий.</p>
<div class="panel"><h2>Сборка</h2><select id="choice"></select><div id="view"></div><h3>Код импорта PoB</h3><textarea readonly id="code"></textarea><p><button id="copy">Копировать код</button> <a id="xml">XML на GitHub</a> · <a id="game">Игровой черновик .build</a></p></div>
<p><a href="https://github.com/Riannoni/poe2/tree/main/lab/results/v0.4">Все отчёты и исходные тесты</a></p></main>
<script>const D=__DATA__;const cols=[["build","Сборка"],["dps","DPS"],["net_mana_no_leech","Мана/с"],["ehp_zero_wind","EHP"],["ehp_three_wind","EHP 3 стадии"],["physical_max_hit","Физ. max hit"],["rotation_min_mana_pct","Мин. мана %"]];let sort="dps",desc=true;const el=id=>document.getElementById(id),fmt=n=>typeof n==="number"?Math.round(n*10)/10:n;function td(tr,value){let c=document.createElement("td");c.textContent=fmt(value);tr.append(c)};function draw(){el("rows").replaceChildren();[...D.summary].sort((a,b)=>{let x=a[sort],y=b[sort];return (typeof x==="number"?x-y:String(x).localeCompare(y))*(desc?-1:1)}).forEach(r=>{let tr=document.createElement("tr");cols.forEach(c=>td(tr,r[c[0]]));tr.onclick=()=>{el("choice").value=r.variant;show()};el("rows").append(tr)})}cols.forEach(c=>{let th=document.createElement("th");th.textContent=c[1];th.onclick=()=>{desc=sort===c[0]?!desc:true;sort=c[0];draw()};el("head").append(th)});Object.entries(D.detail).forEach(([id,b])=>{let o=document.createElement("option");o.value=id;o.textContent=id+" "+b.label;el("choice").append(o)});function section(title,text){let d=document.createElement("details"),s=document.createElement("summary"),p=document.createElement("pre");s.textContent=title;p.textContent=text;d.append(s,p);el("view").append(d)}function show(){let id=el("choice").value,b=D.detail[id];el("view").replaceChildren();section("Камни",b.groups.map(g=>g.name+" (ур. "+g.level+") — "+g.supports.join(" + ")).join("\\n"));section("Экипировка",Object.entries(b.gear).map(([k,v])=>k+"\\n"+v).join("\\n\\n"));section("Дерево: конечный профиль",b.passives.map(p=>p.id+" — "+p.additional_text).join("\\n"));el("code").value=b.code;el("xml").href="https://github.com/Riannoni/poe2/blob/main/pob/v0.4/"+id+".xml";el("game").href="https://github.com/Riannoni/poe2/blob/main/builds/v0.4/"+id+".build"}el("choice").onchange=show;el("copy").onclick=async()=>{el("code").select();try{await navigator.clipboard.writeText(el("code").value)}catch(e){document.execCommand("copy")}};draw();show();</script></html>'''
(root/'planner-v0.4.html').write_text(page.replace('__DATA__',data))
(dest/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in sorted(dest.iterdir()) if p.is_file() and p.name not in ['README.md','SHA256SUMS']))
print('PACK_OK',len(summary),len(codes),len(files),len(effects),len(nodes))
