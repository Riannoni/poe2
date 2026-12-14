#!/usr/bin/env python3
"""Discrete primary-attack contribution and mana budget; no invented combo DPS.
Usage: python3 lab/rotation-v03.py AUDIT_JSON OUTPUT_CSV
The explicitly assumed action times must be measured in the client before using
these scenarios as a DPS forecast. No leech, flasks, cooldown resets or on-kill.
"""
import csv, json, math, sys
from pathlib import Path
src=json.loads(Path(sys.argv[1]).read_text())
assert src['gearTier']=='v0.4-final'
def simulate(v,scenario,move,utility,cycles=6,cycle=10):
    a={x['group']:x for x in v['actions'] if x['effectIndex']==1 and x['statIndex']==1}
    m=v['pinned']; main=a['Blade of Night' if 'Blade of Night' in a else 'Charged Slash']
    cap=m['ManaUnreserved']; regen=m['ManaRegenRecovery']; mana=cap
    assert main['Speed']>0 and main['ManaCost']>0
    interval=1/main['Speed']; per_use=main['TotalDPS']/main['Speed']
    sequence=[]
    if utility:
        if 'Blade of Night' in a:
            if 'Despair' in a:sequence.append(('Despair',1/a['Despair']['Speed'],a['Despair']['ManaCost']))
            sequence += [('Shroud',.5,a['Shroud']['ManaCost']),('Whispers of the Damned',.8,a['Whispers of the Damned']['ManaCost']),
                         ('PRIMARY',interval,main['ManaCost']),('Shadow Extraction',1/a['Shadow Extraction']['Speed'],a['Shadow Extraction']['ManaCost']),
                         ('Shadow Assault',3/a['Shadow Assault']['Speed'],3*a['Shadow Assault']['ManaCost'])]
        else:
            sequence += [('Sand Scour',1/a['Sand Scour']['Speed'],a['Sand Scour']['ManaCost']),
                         ('Earthrend',1/a['Earthrend']['Speed'],a['Earthrend']['ManaCost']),
                         ('Rending Dash',.6,a['Rending Dash']['ManaCost']),
                         ('Blade Plunge',1.0,a['Blade Plunge']['ManaPerSecondCost'])] if 'Blade Plunge' in a else [('Sand Scour',1/a['Sand Scour']['Speed'],a['Sand Scour']['ManaCost']),('Earthrend',1/a['Earthrend']['Speed'],a['Earthrend']['ManaCost']),('Rending Dash',.6,a['Rending Dash']['ManaCost'])]
    # Primary hit event is one complete PoB primary attack, not each hand.
    # Explicitly no secondary damage credited (no stacking tooltip DPS).
    remaining=cycle-move-sum(t for _,t,_ in sequence)
    assert remaining>=0
    n=math.floor(remaining/interval+1e-10)
    idle=max(0,remaining-n*interval)
    seq=[('MOVE',move,0),*sequence,*[('PRIMARY',interval,main['ManaCost'])]*n,('IDLE',idle,0)]
    assert math.isclose(sum(t for _,t,_ in seq),cycle,abs_tol=1e-8)
    min_mana=mana; paid=0; d=0; misses=0; actions=0
    for _ in range(cycles):
        for name,t,cost in seq:
            if mana+1e-9<cost:
                misses+=1; mana=min(cap,mana+regen*t); continue
            mana-=cost; min_mana=min(min_mana,mana); paid+=cost
            if name=='PRIMARY':
                actions+=1
                d+=(v['states']['lowMana']['TotalDPS']/main['Speed'] if mana<.5*cap and v['id']=='MM-01B' else per_use)
            mana=min(cap,mana+regen*t)
            assert 0<=mana<=cap+1e-8
    return {'variant':v['id'],'scenario':scenario,'cycle_s':cycle,'cycles':cycles,'movement_s':move,
            'primary_attacks':actions,'primary_dps_only':round(d/(cycle*cycles),3),'primary_time_pct':round(100*actions*interval/(cycle*cycles),2),
            'paid_mana_s':round(paid/(cycle*cycles),3),'regen_s':round(regen,3),'nominal_net_no_leech_s':round(regen-paid/(cycle*cycles),3),
            'min_mana_pct':round(100*min_mana/cap,2),'end_mana_pct':round(100*mana/cap,2),'resource_stalls':misses,
            'schedule':json.dumps(seq[:1+len(sequence)],ensure_ascii=False,separators=(',',':'))}
rows=[]
for v in src['variants']:
    for scenario,move,utility in [('primary_only_20pct_move',2,False),('utility_20pct_move',2,True),('utility_40pct_move',4,True)]:
        rows.append(simulate(v,scenario,move,utility))
assert len(rows)==18
with open(sys.argv[2],'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for r in rows: print(r['variant'],r['scenario'],r['primary_dps_only'],r['nominal_net_no_leech_s'],r['min_mana_pct'],r['resource_stalls'])
