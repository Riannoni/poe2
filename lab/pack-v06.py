#!/usr/bin/env python3
"""Aggregate the immutable v0.6 native output and conditional model CSVs."""
import csv,json,sys,pathlib,zipfile,hashlib,shutil,re,statistics
root=pathlib.Path(__file__).resolve().parents[1]
src=pathlib.Path(sys.argv[1]).resolve();out=root/'lab/results/v0.6';out.mkdir(parents=True,exist_ok=True)
def load(stem):
 return [r for p in sorted(src.glob(stem+'-v06-*.json')) for r in json.loads(p.read_text())['results']]
audit={r['id']:r for r in load('audit')};special={r['id']:r for r in load('special')};sweep=load('sweep')
assert len(audit)==len(special)==7 and len(sweep)==123
def write(name,rows):
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with (out/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def readcsv(p):return list(csv.DictReader(p.open()))
rot=readcsv(src/'rotation-v06.csv');defence={r['id']:r for r in readcsv(src/'defence-v06.csv')}
assert len(rot)==88
def metrics(m):
 keys=['TotalDPS','CombinedDPS','AverageDamage','AverageBurstDamage','Speed','HitChance','CritChance','CritMultiplier','ManaUnreserved','ManaCost','ManaPerSecondCost','ManaRegenRecovery','netNoLeech','ManaLeechRateTotal','Life','EnergyShield','EnergyShieldRecharge','EnergyShieldRechargeDelay','TotalEHP','PhysicalMaximumHitTaken','FireMaximumHitTaken','ColdMaximumHitTaken','LightningMaximumHitTaken','ChaosMaximumHitTaken','Armour','Evasion','EvadeChance','SpiritUnreserved','ShockEffect','ShockChance','Cooldown','Duration','AreaOfEffectRadius','PhysicalTakenDotMult','FireTakenDotMult','ChaosTakenDotMult','Str','Dex','Int','ReqStr','ReqDex','ReqInt','ReqLevel']
 return {k:m[k] for k in keys if k in m}
conditions=[];actions=[];extras=[];secondary=[];spec=[];gear=[];summary=[]
names={'MM-01B':'Shadowblade Lich / daggers','MM-02A':'Phantom Chronomancer / daggers','MM-03A':'Chronomancer / 2H sword','MM-03B':'Chronomancer / dual swords','MM-06B':'Stormweaver / dual swords','MM-07A':'Stormlich / 2H sword','MM-07B':'Stormlich / dual swords'}
for i,r in audit.items():
 for k,m in {'original':r['original'],'base':r['base'],**r['states'],**{k:r[k] for k in ('ambush','ambushBlind') if k in r}}.items():
  conditions.append(dict(id=i,state=k,**metrics(m)))
 for a in r['actions']:
  actions.append(dict(id=i,group=a['group'],effect=a['effect'],label=a['label'],supports=' + '.join(a.get('supports',[])),gem_level=a.get('gemLevel'),error=a.get('error'),**metrics(a.get('metrics') or {})))
 for k,v in r['extras'].items():extras.append(dict(id=i,test=k,compatible=v.get('compatible'),valid=v.get('valid'),error=v.get('error'),**metrics(v.get('main') or {})))
 for k,v in special[i]['tests'].items():spec.append(dict(id=i,test=k,compatible=v.get('compatible'),valid=v.get('valid'),error=v.get('error'),supports=' + '.join(v.get('supports',[])),**metrics(v.get('main') or {})))
 for row in special[i]['optimized']:
  a=row.get('result') or {}
  secondary.append(dict(id=i,skill=row['skill'],compatible=a.get('compatible'),valid=a.get('valid'),eligible=a.get('eligible'),supports=' + '.join(a.get('supports',[])),proxy=a.get('proxy'),trigger_hit=(a.get('trigger') or {}).get('AverageDamage'),error=row.get('error'),**metrics(a.get('main') or {})))
for r in sweep:
 gear.append(dict(id=r['id'],case=r['case'],valid=r['valid'],sustainable=r['sustainable'],warnings=len((r.get('extra') or {}).get('warnings',[])),raw_dps=(r.get('raw') or {}).get('TotalDPS'),supports=' + '.join(r.get('supports',[])),attribute_changes=r.get('changes'),**metrics(r['tuned'])))
def pick(i,case):return next(r for r in gear if r['id']==i and r['case']==case)
def rp(i,mode,move=20,grim=False,optimized=False,alert=True,eclipse=True):
 return next(r for r in rot if r['id']==i and r['scenario']==mode and r['move_pct']==str(move) and r['grim']==str(grim) and r['optimized_secondaries']==str(optimized) and r['high_alert']==str(alert) and r['eclipse_enabled']==str(eclipse))
for i,r in audit.items():
 b=r['base'];ss=special[i]['tests'];dg='ambush' in r
 top=[x for x in gear if x['id']==i and x['case'].startswith('top-') and x['valid'] and x['sustainable'] and not x['warnings']]
 best=max(top,key=lambda x:x['TotalDPS'])
 speedmean=(ss['sands-1']['main']['TotalDPS']+ss['sands-60']['main']['TotalDPS'])/2 if 'sands-1' in ss else None
 row=dict(id=i,name=names[i],original_dps=r['original']['TotalDPS'],pinnacle_dps=b['TotalDPS'],uber_dps=r['states']['uber']['TotalDPS'],map_dps=r['states']['map']['TotalDPS'],blind_dps=r['states']['blind']['TotalDPS'],ambush_dps=r.get('ambush',{}).get('TotalDPS'),ambush_blind_dps=r.get('ambushBlind',{}).get('TotalDPS'),shock15_dps=r['states']['shock15']['TotalDPS'],parry_dps=r['states']['parry']['TotalDPS'],sands_mean_proxy=speedmean,net_mana=b['netNoLeech'],clarity_net_mana=ss['clarity']['main']['netNoLeech'],ehp=b['TotalEHP'],phys_hit=b['PhysicalMaximumHitTaken'],delayed_phys_low=float(defence[i]['delayed_no_rift_low']),delayed_phys_high=float(defence[i]['delayed_no_rift_high']),entry_weapon_dps=pick(i,'entry')['TotalDPS'],common_weapon_dps=pick(i,'common')['TotalDPS'],top_sustainable_case=best['case'],top_sustainable_dps=best['TotalDPS'],top_sustainable_mana=best['netNoLeech'],two_support_dps=pick(i,'sockets-2')['TotalDPS'],gem16_dps=pick(i,'gem-16')['TotalDPS'],quality20_dps=pick(i,'gem-quality20')['TotalDPS'],direct20=float(rp(i,'direct')['dps']),direct40=float(rp(i,'direct',40)['dps']),rotation_mid20=float(rp(i,'utility-mid')['dps']),rotation_mid40=float(rp(i,'utility-mid',40)['dps']),rotation_high20=float(rp(i,'utility-high')['dps']),rotation_high40=float(rp(i,'utility-high',40)['dps']),dagger_grim_optimized_mid20=float(rp(i,'utility-mid',grim=True,optimized=True)['dps']) if dg else None,dagger_grim_optimized_high20=float(rp(i,'utility-high',grim=True,optimized=True)['dps']) if dg else None)
 summary.append(row)
summary.sort(key=lambda x:-x['pinnacle_dps'])
write('summary.csv',summary);write('conditions.csv',conditions);write('action-audit.csv',actions);write('extra-skills.csv',extras);write('special-summary.csv',spec);write('secondary-supports.csv',secondary);write('gear-sensitivity.csv',gear)
for name,new in [('rotation-v06.csv','rotation.csv'),('dagger-crossover.csv','dagger-crossover.csv'),('defence-v06.csv','defence.csv')]:shutil.copyfile(src/name,out/new)
# Separate archives so each can be retrieved individually. Preserve raw JSON and compact
# diagnostic logs (non-repetitive lines; path redaction); raw headless logs stay on lab host.
for family in ('audit','sweep','special'):
 with zipfile.ZipFile(out/f'native-{family}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in sorted(src.glob(f'{family}-v06-*.json')):z.write(p,p.name)
  if family=='sweep':
   for name in ('gear-v06.json','gear-v03.json'):z.write(src/name,name)
  if family=='audit':z.writestr('probe.log',(src/'probe.log').read_text(errors='replace').replace(str(root),'<repo>'))
  for p in sorted(src.glob(f'{family}-*.log')):
   lines=p.read_text(errors='replace').splitlines()
   unique=list(dict.fromkeys(x for x in lines if x.strip()))
   safe=re.sub(r'/home/[^/\s]+/projects/[^/\s]+','<lab>', '\n'.join(unique))
   z.writestr(p.stem+'-unique-lines.log',safe+'\n')
# Small offline comparison page with sortable columns and original PoB XML links.
data=json.dumps(summary,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PoE2 — ревизия 0.6</title><style>
:root{color-scheme:light dark;font:15px system-ui}body{max-width:1450px;margin:36px auto;padding:0 20px}h1{font-size:26px}p{line-height:1.55;max-width:1100px}.wrap{overflow:auto}table{border-collapse:collapse;min-width:1050px;width:100%;font-variant-numeric:tabular-nums}th,td{padding:10px 12px;border-bottom:1px solid #8885;text-align:right}th{cursor:pointer;white-space:nowrap}th:first-child,td:first-child{text-align:left;position:sticky;left:0;background:Canvas}a{color:LinkText}small{opacity:.75}nav{display:flex;gap:14px;flex-wrap:wrap;margin:20px 0}
</style><h1>Семь кандидатов — ревизия 0.6</h1><p>Нативный PoB P3 и отдельные сценарные расчёты. Нажмите на заголовок для сортировки. Все колонки DPS — без выдуманного равного рыночного бюджета. У кинжалов Grim/Eclipse — чувствительность, не гарантированный результат. У Хрономанта физический max hit — немедленная фаза, не полное поглощение отложенного урона.</p>
<nav><a href="lab/results/v0.6/README.md">Методика и выводы</a><a href="lab/results/v0.6/summary.csv">CSV</a><a href="planner-v0.5.html">Исходные билды и коды PoB</a></nav><div class="wrap"><table><thead id="head"></thead><tbody id="body"></tbody></table></div><p><small>Верхний тир = лучший из проверенных вариантов с запасом маны не менее 20/с и без предупреждений аффиксов. Entry = только более слабое оружие на том же дереве P3. Mid = модель 60 с, 20% движения, с условной ротацией. Grim mid = отдельное сочетание проверенных поддержек и гипотезы о Darkness/Glory.</small></p><script>const rows=DATA;
const cols=[['name','Билд'],['pinnacle_dps','Pinnacle'],['uber_dps','Uber'],['entry_weapon_dps','Entry'],['top_sustainable_dps','Top'],['direct20','Только атака 20%'],['rotation_mid20','Mid 20%'],['dagger_grim_optimized_mid20','Grim mid'],['phys_hit','Физ. hit'],['delayed_phys_low','Hit с задержкой (низ)'],['net_mana','Мана/с'],['clarity_net_mana','+Clarity']];
let key='pinnacle_dps',descending=true;const fmt=x=>typeof x==='number'?Math.round(x).toLocaleString('ru-RU'):x??'—';
function render(){const head=document.getElementById('head'),body=document.getElementById('body');head.replaceChildren();body.replaceChildren();const h=document.createElement('tr');for(const [k,l] of cols){const c=document.createElement('th');c.textContent=l+(k===key?(descending?' ↓':' ↑'):'');c.onclick=()=>{descending=key===k?!descending:true;key=k;render()};h.append(c)}head.append(h);const sorted=[...rows].sort((a,b)=>{const x=a[key],y=b[key];if(x==null)return 1;if(y==null)return -1;const d=typeof x==='number'?x-y:String(x).localeCompare(String(y));return descending?-d:d});for(const r of sorted){const tr=document.createElement('tr');for(const [k] of cols){const td=document.createElement('td');if(k==='name'){const a=document.createElement('a');a.textContent=r.name;a.href='pob/v0.'+(r.id.startsWith('MM-07')?'5':'4')+'/'+r.id+'.xml';td.append(a)}else td.textContent=fmt(r[k]);tr.append(td)}body.append(tr)}}render();</script>'''
(root/'planner-v0.6.html').write_text(page.replace('DATA',data))
# Checksums cover all generated result files except the checksum itself and the narrative.
files=sorted(p for p in out.iterdir() if p.is_file() and p.name not in ('SHA256SUMS','README.md'))
(out/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n' for p in files))
print('PACK06',len(summary),len(conditions),len(actions),len(extras),len(spec),len(secondary),len(gear),len(rot))
for r in summary:print(r['id'],round(r['pinnacle_dps']),round(r['entry_weapon_dps']),r['top_sustainable_case'],round(r['top_sustainable_dps']),r['rotation_mid20'],r['rotation_mid40'],r['dagger_grim_optimized_mid20'])
