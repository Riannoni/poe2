#!/usr/bin/env python3
"""Discrete primary-only contribution and resource model for Lich swords.
Curse, dash and channel durations/costs are model assumptions, not client measurements.
No leech, flasks, secondary damage, shock, on-kill or curse bonus counted.
"""
import csv,json,math,sys
from pathlib import Path
src=json.loads(Path(sys.argv[1]).read_text())
rows=[]
for r in src['results']:
 m=r['normal'];a={x['name']:x['metrics'] for x in r['actions']}
 cap=m['ManaUnreserved'];regen=m['ManaRegenRecovery'];interval=1/m['Speed'];per_use=m['TotalDPS']/m['Speed']
 assert cap>0 and interval>0
 for movement,utility in [(2,False),(2,True),(4,True)]:
  cycle=10;cycles=6;sequence=[]
  if utility:
   if r.get('chosenCurse'):
    q=r['chosenCurse']['cast']; sequence.append((r['chosenCurse']['name'],1/q['Speed'],q['ManaCost']))
   for skill in ['Sand Scour','Earthrend','Rending Dash','Blade Plunge']:
    if skill not in a:continue
    q=a[skill]
    if skill=='Rending Dash':t=.6;cost=q['ManaCost']
    elif skill=='Blade Plunge':t=1.;cost=q['ManaPerSecondCost']
    else:t=1/q['Speed'];cost=q['ManaCost']
    sequence.append((skill,t,cost))
  remaining=cycle-movement-sum(t for _,t,_ in sequence);assert remaining>=0
  n=math.floor(remaining/interval+1e-10)
  idle=max(0,remaining-n*interval)
  seq=[('MOVE',movement,0),*sequence,*[('PRIMARY',interval,m['ManaCost'])]*n,('IDLE',idle,0)]
  assert math.isclose(sum(t for _,t,_ in seq),cycle,abs_tol=1e-8)
  mana=cap;minimum=mana;stalls=0;damage=0.;paid=0.;uses=0
  for _ in range(cycles):
   for name,t,cost in seq:
    if mana+1e-9<cost:
     stalls+=1;mana=min(cap,mana+regen*t);continue
    mana-=cost;minimum=min(minimum,mana);paid+=cost
    if name=='PRIMARY':
     damage+=(r['states']['lowMana']['TotalDPS']/m['Speed'] if mana<.5*cap else per_use);uses+=1
    mana=min(cap,mana+regen*t)
  rows.append(dict(kind=r['kind'],scenario=f'{"utility" if utility else "primary_only"}_{int(movement*10)}pct_move',seconds=cycle*cycles,primary_attacks=uses,primary_dps_only=round(damage/(cycle*cycles),3),paid_mana_s=round(paid/(cycle*cycles),3),regen_s=round(regen,3),nominal_net_no_leech_s=round(regen-paid/(cycle*cycles),3),min_mana_pct=round(100*minimum/cap,2),end_mana_pct=round(100*mana/cap,2),resource_stalls=stalls,utility_schedule=json.dumps(sequence,separators=(',',':'))))
assert len(rows)==6
with open(sys.argv[2],'w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for r in rows: print('ROTATION_V05',r['kind'],r['scenario'],r['primary_dps_only'],r['min_mana_pct'],r['resource_stalls'])
