#!/usr/bin/env python3
"""Aggregate stage fixtures and rank relative, clearly labelled decision proxies.
No live clear times, market prices, enemy HP, or measured player execution invented.
"""
import csv,json,sys,pathlib,zipfile,math,statistics
root=pathlib.Path(__file__).resolve().parents[1]
src=pathlib.Path(sys.argv[1]);out=root/'lab/results/v0.7';out.mkdir(parents=True,exist_ok=True)
ids=['MM-01B','MM-02A','MM-03A','MM-03B','MM-06B','MM-07A','MM-07B']
names={'MM-01B':'Shadowblade Lich / daggers','MM-02A':'Phantom Chronomancer / daggers','MM-03A':'Chronomancer / 2H sword','MM-03B':'Chronomancer / dual swords','MM-06B':'Stormweaver / dual swords','MM-07A':'Stormlich / 2H sword','MM-07B':'Stormlich / dual swords'}
short={'MM-01B':'Shadowblade Lich','MM-02A':'Phantom Chronomancer','MM-03A':'Chronomancer 2H','MM-03B':'Chronomancer dual','MM-06B':'Stormweaver dual','MM-07A':'Stormlich 2H','MM-07B':'Stormlich dual'}
stages=['start','A1','A2','A3','A4','A5','A6','M75','P90']
phase_weights={'early':{'start':1/12,'A1':1/4,'A2':1/3,'A3':1/3},'middle':{'A4':1/3,'A5':1/3,'A6':1/3},'endgame':{'M75':.4,'P90':.6}}
raw={}
errors=[]
for p in sorted(src.glob('progression-v07-*.json')):
 if p.name.endswith('-start.json'):continue # smoke not counted
 d=json.loads(p.read_text());errors+=d['errors']
 for r in d['results']:
  key=(r['id'],r['stage'],r['mode'])
  if key in raw:raise ValueError(('duplicate',key))
  raw[key]=r
expected={(i,s,m) for i in ids for s in stages[:-1] for m in ['entry','improved']}
assert set(raw)==expected and not errors,(len(raw),len(expected),errors[:3],sorted(expected-set(raw)))
assert all(r['valid'] and not r['warnings'] for r in raw.values()),'native warning/invalid setup'
prev={r['id']:r for r in csv.DictReader(open(root/'lab/results/v0.6/summary.csv'))}
audit={}
with zipfile.ZipFile(root/'lab/results/v0.6/native-audit.zip') as z:
 for f in z.namelist():
  if f.endswith('.json'):
   for r in json.loads(z.read(f))['results']:audit[r['id']]=r
assert set(audit)==set(ids)
clamp=lambda x: min(10,max(1,x))
def n(x,k,default=0):return float(x.get(k,default) or default)
def dag(i):return i in ['MM-01B','MM-02A']
def chrono(i):return i in ['MM-02A','MM-03A','MM-03B']
def dual(i):return i in ['MM-03B','MM-06B','MM-07B']
def wmean(rows,weights,k):return sum(r[k]*weights[r['stage']] for r in rows)/sum(weights.values())
def write(name,rows):
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with (out/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
native=[]
for (i,stage,mode),r in sorted(raw.items()):
 b=r['boss'];m=r['map']
 row=dict(id=i,name=names[i],stage=stage,level=r['level'],ordinary_points=r['points']['ordinary'],ascendancy_points=r['points']['asc'],gear=mode,weapon=r['weaponBase'],weapon_count=r['weaponCount'],affixes_per_weapon=r['weaponAffixes'],main=r['main'],supports=' + '.join(r['supports']),active=' / '.join(r['active']),raw_boss_dps=b['TotalDPS'],boss_effective=r['bossEffective'],map_dps=m['TotalDPS'],map_effective=r['mapEffective'],boss_uptime=r['bossUptime'],map_uptime=r['mapUptime'],net_mana=b['netNoLeech'],mana_regen=b.get('ManaRegenRecovery'),mana_spend=b.get('ManaPerSecondCost'),mana_pool=b.get('ManaUnreserved'),attack_speed=b.get('Speed'),move_speed=b.get('EffectiveMovementSpeedMod'),hit_chance=b.get('HitChance'),life=b.get('Life'),es=b.get('EnergyShield'),ehp=b.get('TotalEHP'),phys_hit=b.get('PhysicalMaximumHitTaken'),fire_hit=b.get('FireMaximumHitTaken'),cold_hit=b.get('ColdMaximumHitTaken'),lightning_hit=b.get('LightningMaximumHitTaken'),chaos_hit=b.get('ChaosMaximumHitTaken'),fire_res=b.get('FireResist'),cold_res=b.get('ColdResist'),lightning_res=b.get('LightningResist'),chaos_res=b.get('ChaosResist'),spirit=b.get('Spirit'),spirit_free=b.get('SpiritUnreserved'),valid=r['valid'],xml=r['file'])
 native.append(row)
write('stage-native.csv',native)
def metrics(i,s):
 if s!='P90':
  r=raw[(i,s,'entry')];u=raw[(i,s,'improved')];b=r['boss'];m=r['map']
  return dict(id=i,stage=s,level=r['level'],asc=r['points']['asc'],boss=r['bossEffective'],map=r['mapEffective'],raw_dps=b['TotalDPS'],improved=u['bossEffective'],net=b['netNoLeech'],uptime=r['bossUptime'],speed=b.get('Speed',1),move=b.get('EffectiveMovementSpeedMod',1),ehp=b['TotalEHP'],phys=b['PhysicalMaximumHitTaken'],elemental=min(b[k] for k in ['FireMaximumHitTaken','ColdMaximumHitTaken','LightningMaximumHitTaken']),chaos=b['ChaosMaximumHitTaken'],resmin=min(b[k] for k in ['FireResist','ColdResist','LightningResist']),chaos_res=b['ChaosResist'],weapons=r['weaponCount'],affixes=u['weaponAffixes'],supports=len(r['supports']),active=len(r['active']),main=r['main'],mana_pool=b.get('ManaUnreserved',0),mana_regen=b.get('ManaRegenRecovery',0),mana_spend=b.get('ManaPerSecondCost',0),special_support=0)
 p=prev[i];b=audit[i]['base'];m=audit[i]['states']['map']
 return dict(id=i,stage=s,level=90,asc=8,boss=float(p['direct20']),map=.8*m['TotalDPS'],raw_dps=b['TotalDPS'],improved=float(p['top_sustainable_dps'])*.8,net=float(p['net_mana']),uptime=.8,speed=b['Speed'],move=b.get('EffectiveMovementSpeedMod',1),ehp=b['TotalEHP'],phys=b['PhysicalMaximumHitTaken'],elemental=min(b[k] for k in ['FireMaximumHitTaken','ColdMaximumHitTaken','LightningMaximumHitTaken']),chaos=b['ChaosMaximumHitTaken'],resmin=min(b[k] for k in ['FireResist','ColdResist','LightningResist']),chaos_res=b['ChaosResist'],weapons=1 if i in ['MM-03A','MM-07A'] else 2,affixes=6,supports=5,active=5 if i not in ['MM-03A','MM-02A'] else 6,main='Blade of Night' if dag(i) else 'Charged Slash',mana_pool=b.get('ManaUnreserved',0),mana_regen=b.get('ManaRegenRecovery',0),mana_spend=b.get('ManaPerSecondCost',0),special_support=int(i=='MM-02A'),entry_weapon=float(p['entry_weapon_dps'])*.8,conditional_rotation=float(p['rotation_mid20']),optimistic_rotation=float(p['dagger_grim_optimized_high20'] or p['rotation_high20']))
rows=[]
for s in stages:
 a=[metrics(i,s) for i in ids]
 maxboss=max(r['boss'] for r in a);maxmap=max(r['map'] for r in a);maxmove=max(r['move'] for r in a);maxspeed=max(r['speed'] for r in a)
 for r in a:
  i=r['id'];delayed=.7 if chrono(i) and r['asc']>=4 else 1
  r['phys_conservative']=r['phys']*delayed;r['elemental_conservative']=r['elemental']*delayed
  r['ehp_conservative']=r['ehp']*delayed # explicit conservative rating proxy, NOT recalculated EHP
  # A1 before asc, same weapon style => same control rubric.
  eclipse=dag(i) and s in ['A4','A5','A6','M75','P90']
  shades=dag(i) and s not in ['start','A1']
  rift=chrono(i) and r['asc']>=6
  complexity=2.3+.52*max(0,r['active']-2)+(.8 if dag(i) else .55)+(.8 if shades else 0)+(.9 if eclipse else 0)+(.6 if rift else 0)
  if dual(i) and s not in ['start','A1']:complexity+=.35 # optional parry not mandatory
  if i.startswith('MM-07') and r['asc']>=4:complexity+=.25 # mana conditional
  r['complexity']=clamp(complexity)
  # Mobility from actual movement/attack speed + small explicit style rubric.
  r['dynamic']=clamp(3.0+2.0*r['speed']/maxspeed+1.5*r['move']/maxmove+.45*max(0,r['active']-2)+(.9 if dag(i) else .65)+(0.6 if rift else 0))
  dependency=1-min(1,(r.get('entry_weapon',r['boss']))/(r['boss'] if s=='P90' else max(r['improved'],1)))
  r['weapon_dependency']=dependency
  # Assembly burden, not prices: count of weapons, affix/sockets, and sensitivity to better weapon.
  r['cost']=clamp(2.0+1.6*(r['weapons']-1)+2.5*dependency+.65*max(0,r['supports']-2)+.45*max(0,r['affixes']-3)+.7*r['special_support'])
  r['mana_comfort']=clamp(10*min(1,max(0,r['mana_regen'])/max(.8*r['mana_spend'],.01)))
  # Relative map time: 40% movement floor, 60% damage-sensitive combat; no AoE hit credit.
  r['clear_time']=.4*maxmove/r['move']+.6*(maxmap/max(r['map'],.001))**.65
  # Alternate equal stage mobility/area assumptions: 20% bonus effective combat coverage for one archetype.
  r['clear_time_dagger_coverage']=.4*maxmove/r['move']+.6*(maxmap/max(r['map']*(1.2 if dag(i) else 1),.001))**.65
  r['clear_time_sword_coverage']=.4*maxmove/r['move']+.6*(maxmap/max(r['map']*(1.2 if not dag(i) else 1),.001))**.65
 for r in a:
  r['boss_score']=clamp(10*r['boss']/maxboss)
  r['clear_score']=clamp(10*min(x['clear_time'] for x in a)/r['clear_time'])
  r['clear_dagger_coverage_score']=clamp(10*min(x['clear_time_dagger_coverage'] for x in a)/r['clear_time_dagger_coverage'])
  r['clear_sword_coverage_score']=clamp(10*min(x['clear_time_sword_coverage'] for x in a)/r['clear_time_sword_coverage'])
  # Normalize against best same-level raw native defence, then discount delayed damage for no-Rift proxy.
  def survival(prefix):
   p=r['phys'+prefix]/max(x['phys'] for x in a)
   e=r['elemental'+prefix]/max(x['elemental'] for x in a)
   h=r['ehp'+prefix]/max(x['ehp'] for x in a)
   return clamp(10*(.45*p+.25*e+.30*h))
  r['survival_native']=survival('')
  r['survival']=survival('_conservative')
  r['comfort']=clamp(.65*(11-r['complexity'])+.35*r['mana_comfort'])
  r['difficulty']=clamp(.30*r['complexity']+.25*(11-r['survival'])+.20*(11-r['boss_score'])+.15*r['cost']+.10*(11-r['mana_comfort']))
  r['score']=.20*r['clear_score']+.25*r['boss_score']+.25*r['survival']+.15*r['comfort']+.10*(11-r['cost'])+.05*r['dynamic']
  rows.append(r)
write('stage-ratings.csv',rows)
phase=[]
for i in ids:
 for name,w in phase_weights.items():
  rs=[r for r in rows if r['id']==i and r['stage'] in w]
  p=dict(id=i,name=names[i],phase=name)
  for k in ['raw_dps','boss','map','clear_score','clear_dagger_coverage_score','clear_sword_coverage_score','boss_score','survival','survival_native','complexity','dynamic','cost','mana_comfort','comfort','difficulty','score','weapon_dependency']:
   p[k]=wmean(rs,w,k)
  phase.append(p)
write('phase-summary.csv',phase)
rank=[]
scenarios={'balanced':({'early':.25,'middle':.25,'endgame':.5},{'clear_score':.20,'boss_score':.25,'survival':.25,'comfort':.15,'affordable':.10,'dynamic':.05}),'campaign':({'early':.45,'middle':.40,'endgame':.15},{'clear_score':.20,'boss_score':.25,'survival':.25,'comfort':.15,'affordable':.10,'dynamic':.05}),'maps':({'early':.10,'middle':.15,'endgame':.75},{'clear_score':.30,'boss_score':.30,'survival':.20,'comfort':.10,'affordable':.05,'dynamic':.05}),'controller':({'early':.25,'middle':.25,'endgame':.50},{'clear_score':.15,'boss_score':.20,'survival':.25,'comfort':.25,'affordable':.10,'dynamic':.05}),'dynamic':({'early':.20,'middle':.25,'endgame':.55},{'clear_score':.15,'boss_score':.20,'survival':.20,'comfort':.10,'affordable':.05,'dynamic':.30})}
for name,(pw,mw) in scenarios.items():
 rr=[]
 for i in ids:
  ps=[p for p in phase if p['id']==i]
  vals={k:sum(pw[p['phase']]*(11-p['cost'] if k=='affordable' else p[k]) for p in ps) for k in mw}
  rr.append(dict(scenario=name,id=i,name=names[i],score=sum(vals[k]*v for k,v in mw.items()),**vals))
 for j,r in enumerate(sorted(rr,key=lambda r:-r['score']),1):rank.append(dict(rank=j,**r))
write('ranking.csv',rank)
# Data bindings for offline planner, sortable by any measure; scores not live results.
dataset={'stages':rows,'phase':phase,'rank':rank,'names':short,'weights':{k:{'phase':v[0],'metrics':v[1]} for k,v in scenarios.items()}}
(out/'comparison-data.json').write_text(json.dumps(dataset,ensure_ascii=False,indent=2)+'\n')
print('COMPARISON07',len(native),len(rows),len(phase),len(rank))
for s in ['start','A1','A2','A3','A4','A5','A6','M75','P90']:
 print('STAGE',s,[(r['id'],round(r['boss']),round(r['score'],2),round(r['net'],1)) for r in sorted([x for x in rows if x['stage']==s],key=lambda x:-x['score'])])
for p in ['early','middle','endgame']:
 print('PHASE',p)
 for r in sorted([x for x in phase if x['phase']==p],key=lambda x:-x['score']):
  print(r['id'],*[round(r[k],2) for k in ['boss','clear_score','boss_score','survival','survival_native','complexity','dynamic','cost','difficulty','score']])
for s in scenarios:print('RANK',s,[(r['id'],round(r['score'],2)) for r in rank if r['scenario']==s])
