"""Preserve joint native results and verified profiles; generate compact comparison tables."""
import base64,csv,hashlib,json,pathlib,re,sys,xml.etree.ElementTree as ET,zipfile,zlib
root=pathlib.Path(__file__).resolve().parents[1]
src=pathlib.Path(sys.argv[1]);dst=root/'lab/results/v1.0';dst.mkdir(parents=True,exist_ok=True)
ids=['MM-07B','MM-01B','MM-03B','MM-02A','MM-06B']
names=dict(zip(ids,['Stormlich dual','Shadowblade Lich','Chronomancer dual','Phantom Chronomancer','Stormweaver dual']))
integrated=[];picks={}
for f in sorted(src.glob('integrate-v10-*.json')):
 d=json.loads(f.read_text());assert not d['errors'];integrated+=d['results'];picks.update(d['picks'])
assert len(integrated)==60 and set(picks)==set(ids)
final={}
for f in sorted(src.glob('final-v10-*.json')):
 d=json.loads(f.read_text());assert not d['errors'];final.update({r['id']:r for r in d['results']})
fix=json.loads((src/'recheck-v10-MM-03B.json').read_text());assert not fix['errors']
for r in fix['results']:final[r['id']]['profiles']['standard']=r['profiles']['standard']
g2rep=json.loads((src/'g2-repair-v10.json').read_text());assert not g2rep['errors'] and len(g2rep['results'])==4 and all(r['valid'] for r in g2rep['results'])
g2={r['id']:r for r in g2rep['results'] if r['case']=='G2-es'}
for i in ids:
 if i not in g2:g2[i]=picks[i]['G2-es']
verify=json.loads((src/'verify-v10-all.json').read_text())['results'];assert len(verify)==10
assert {(r['id'],r['mode']) for r in verify}=={(i,s) for i in ids for s in ('standard','boss')}
rotation=list(csv.DictReader((src/'rotation-v10.csv').open()));assert len(rotation)==28
assert all(int(x['stalls'])==0 for x in rotation)
def csvout(n,rows):
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with (dst/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def rot(i,move,utility):
 return next(x for x in rotation if x['id']==i and x['movement_pct']==str(move) and x['utility']==str(utility) and x['sands_proxy']==str(i in ('MM-03B','MM-02A')))
summary=[];codes={};condition=[];actions=[]
for i in ids:
 r=final[i];p=r['profiles']['boss'];m=p['base'];standard=r['profiles']['standard'];assert p['valid'] and standard['valid']
 row=dict(id=i,name=names[i],g2_dps=g2[i]['metrics']['TotalDPS'],g2_phys=g2[i]['metrics']['PhysicalMaximumHitTaken'],g2_mana=g2[i]['metrics']['netNoLeech'],boss_primary=m['TotalDPS'],zone_primary=standard['zone']['TotalDPS'],map_normal_dps=standard.get('map',standard['base'])['TotalDPS'],uber=p['uber']['TotalDPS'],base_mana=m['netNoLeech'],standard_mana=standard['base']['netNoLeech'],ehp=m['TotalEHP'],phys_hit=m['PhysicalMaximumHitTaken'],phys_no_rift_low=m['PhysicalMaximumHitTaken']*(.7 if i in ('MM-03B','MM-02A') else 1),es=m['EnergyShield'],es_recharge=m['EnergyShieldRecharge'],life=m['Life'],chaos_res=m['ChaosResist'],spirit_free=m['SpiritUnreserved'],rage30=p['rage30']['TotalDPS'],conditional_mid=p['mid']['TotalDPS'],conditional_peak=p['peak']['TotalDPS'],direct20=rot(i,20,False)['dps'],utility20=rot(i,20,True)['dps'],utility40=rot(i,40,True)['dps'],min_mana_utility20=rot(i,20,True)['min_mana_pct'],sands_peak_dps=p.get('sands60',{}).get('TotalDPS',''),sands_peak_mana=p.get('sands60',{}).get('netNoLeech',''))
 summary.append(row);codes[i]={}
 for mode,q in r['profiles'].items():
  b=(src/q['file']).read_bytes();assert ET.fromstring(b).tag=='PathOfBuilding2'
  assert b'/home/infraops' not in b
  code=base64.urlsafe_b64encode(zlib.compress(b,9)).decode().rstrip('=')
  assert zlib.decompress(base64.urlsafe_b64decode(code+'='*(-len(code)%4)))==b
  codes[i][mode]=code
  for state,v in q.items():
   if isinstance(v,dict) and 'TotalDPS' in v:
    condition.append(dict(id=i,mode=mode,state=state,**v))
  for sk,aa in q['skills'].items():
   for a in aa:
    actions.append(dict(a['metrics'],id=i,mode=mode,skill=sk,label=a['label']))
csvout('summary.csv',summary)
csvout('integrated-gear.csv',[dict(id=r['id'],valid=r['valid'],**r['gear'],supports=' + '.join(r.get('supports',[])),**r.get('metrics',{})) for r in integrated])
csvout('conditions.csv',condition);csvout('skill-actions.csv',actions);csvout('rotation.csv',rotation)
(dst/'pob-codes.json').write_text(json.dumps(codes,indent=2)+'\n')
# Standalone final profile zip. The native archive also preserves every new XML.
with zipfile.ZipFile(dst/'verified-profiles.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for r in verify:z.write(src/r['file'],r['file'])
 z.writestr('pob-codes.json',json.dumps(codes,indent=2)+'\n')
 for i,r in g2.items():z.write(src/r['file'],r['file'])
files=[p for p in src.iterdir() if (p.name.startswith('V10-') and p.suffix=='.xml') or (p.suffix=='.json' and ('v10' in p.name or p.name in ('gear-v06.json','melee-defence-v09.json'))) or p.name=='rotation-v10.csv']
logs=[p for p in src.glob('*.log') if p.name.startswith(('integrate-','final-','recheck-v10','repair-g2-v10','verify-v10'))]
with zipfile.ZipFile(dst/'native-results.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(files):z.write(p,p.name)
 for p in sorted(logs):
  s=p.read_text(errors='replace');s=re.sub(r'/home/[^/\s]+/projects/[^/\s]+','<lab>',s)
  z.writestr(p.name,'\n'.join(dict.fromkeys(s.splitlines()))+'\n')
for p in dst.glob('*.zip'):
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  for n in z.namelist():
   b=z.read(n);assert not any(x in b for x in (b'/home/infraops',b'BEGIN OPENSSH PRIVATE KEY',b'BEGIN RSA PRIVATE KEY',b'github_pat_',b'ghp_',b'Authorization: Bearer')),(p,n)
print('PACK10',len(integrated),len(summary),len(verify),len(rotation),len(condition),len(actions),len(files),len(logs))
# A compact sortable local planner, with original import codes attached.
data=json.dumps(summary,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Melee Mage Lab 1.0</title><style>:root{color-scheme:light dark;font:15px system-ui}body{max-width:1400px;margin:32px auto;padding:0 20px}p{line-height:1.55;max-width:1000px}table{border-collapse:collapse;min-width:1050px;width:100%;font-variant-numeric:tabular-nums}th,td{padding:10px;border-bottom:1px solid #8885;text-align:right}th{cursor:pointer}th:first-child,td:first-child{text-align:left;position:sticky;left:0;background:Canvas}.wrap{overflow:auto}nav{display:flex;flex-wrap:wrap;gap:14px}small{opacity:.8}</style><h1>Пять основных мили-магов — ревизия 1.0</h1><p>Совместно проверенные оружие, экипировка, поддержки и ресурс. G2 и G3 — синтетические уровни аффиксов, не равный рыночный бюджет. Нативный DPS не равно реальному урону в игре. Пиковое окно условно; у Chronomancer физический max hit — непосредственная фаза.</p><nav><a href="lab/results/v1.0/README.md">Отчёт</a><a href="lab/results/v1.0/verified-profiles.zip">PoB XML и коды</a><a href="lab/results/v1.0/summary.csv">CSV</a><a href="lab/results/v1.0/native-results.zip">Сырые данные</a></nav><div class="wrap"><table><thead id="head"></thead><tbody id="body"></tbody></table></div><p><small>Utility20/40: сценарии 60 секунд с 20/40% движения и вспомогательными действиями; учитывается Rage по допущению одного попадания на генератор, без бонусов от Shock, Banner, Eclipse, яда и теней. Для Chrono — интерполяция скорости Sands.</small></p><script>const rows=DATA;const cols=[['name','Билд'],['g2_dps','G2 DPS'],['boss_primary','G3 DPS'],['zone_primary','Зона'],['uber','Uber'],['utility20','Utility 20%'],['utility40','Utility 40%'],['conditional_peak','Условный пик'],['base_mana','Мана/с'],['es','ES'],['phys_hit','Физ. удар'],['ehp','EHP']];let key='boss_primary',desc=true;const f=x=>typeof x==='number'?Math.round(x).toLocaleString('ru-RU'):x;function render(){const h=document.getElementById('head'),b=document.getElementById('body');h.replaceChildren();b.replaceChildren();const tr=document.createElement('tr');for(const[k,l]of cols){const c=document.createElement('th');c.textContent=l+(k===key?(desc?' ↓':' ↑'):'');c.onclick=()=>{desc=key===k?!desc:true;key=k;render()};tr.append(c)}h.append(tr);for(const r of [...rows].sort((a,b)=>{const d=typeof a[key]==='number'?a[key]-b[key]:String(a[key]).localeCompare(String(b[key]));return desc?-d:d})){const tr=document.createElement('tr');for(const[k]of cols){const c=document.createElement('td');c.textContent=f(r[k]);tr.append(c)}b.append(tr)}}render();</script>'''
(root/'planner-v1.0.html').write_text(page.replace('DATA',data))
