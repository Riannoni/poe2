from pathlib import Path
import math,json,csv,subprocess
def read(n):return json.loads(Path(n).read_bytes())
rows=read('final/data.json')+read('high/data.json')+read('tail/data.json')+read('lean/data.json')
alltags={x['tag']:x for x in rows}
assert len(rows)==len(alltags)==85
money=[]
def feed(x,writer):
 tag=x['tag'];hands=2 if tag.startswith('dual-') else 1
 b=x['budget'];m=x['m'];states=x['states']
 assert x['good'] and x['rules']['ok'] and b['valid']
 assert min(m[k+'Resist']for k in ('Fire','Cold','Lightning','Chaos'))>=75
 assert abs(m['TotalDPS']-x['adjusted']['dps'])<.01 and m['HitChance']==100
 d=states[0][0][0];ss=d['spells'] or {}
 spells=list(ss.values());rain=ss.get('Thunderstorm',{}).get('Duration',0);ember=ss.get('Ember Fusillade',{}).get('Duration',0)
 cost=sum(z['ManaCost'] for z in spells)
 assert m['EnemyAilmentThreshold']==71303 and abs(d['TotalDPS']-m['TotalDPS'])<.001
 assert abs(d['AverageDamage']*hands*d['Speed']-d['TotalDPS'])<.01
 cap=spells[0]['MaxEnergy'] if spells else 0
 energy=0
 if ss:
  assert all(q['source']=="Cast on Elemental Ailment's Trigger: Charged Slash" and q['MaxEnergy']==cap and q['actual']['Elemental Focus'] for q in spells)
  # Small fractional energy from Ignite is not carried into the event simulation.
  energy=round(spells[0]['EnergyPerSecond']*100/d['ShockChance']/d['Speed']/hands*5)/5
  assert energy in (45.8,45.6,42.8,36.8,33.8), (tag,energy)
 n=math.ceil(cap/energy) if cap else 0
 assert n==math.ceil(cap/math.floor(energy)) if n else True
 key='high-guard' if tag.startswith('high-') else tag.rsplit('-',1)[0]+'-guard' if hands==2 else None
 print(tag,n,hands,rain,ember,m['ShockDuration'],cost,b['availableMana'],m['ManaRegenRecovery'],b['addedUtilityCostPerSecond'],b['burstCost'],b['sandCost'],m['ManaCost'],file=writer)
 peak=0
 for h in range(2):
  for i,snapshot in enumerate(states[min(h,len(states)-1)]):
   for j,a in enumerate(snapshot):
    assert a['HitChance']==100 and a['Speed']==states[0][i][0]['Speed'] and a['ManaCost']==m['ManaCost']
    p=a['ShockChance']/100
    if rain:
     if key:
      dry=alltags[key]['states'][0][i][j]
      assert abs(dry['AverageDamage']-a['AverageDamage'])<.001
      p=dry['ShockChance']/100
      assert p<=a['ShockChance']/100+1e-8
     else:
      assert p<1
      p/=1.5
    wet=min(1.,p+1.2*(a['ShockChance']/100-p)) if rain else p
    if n:peak=max(peak,wet*hands*a['Speed']*cost/n)
    if hands==2:assert abs(a['MainHand']-a['OffHand'])<.001 and abs(a['MainHand']-a['ShockChance'])<.001
    # Spells are measured at 0 and 30 rage. They have no attack rage multiplier.
    dam=[]
    for name in ('Thunderstorm','Arc','Ember Fusillade'):
     dam.append((a['spells'] or {}).get(name,{}).get('AverageDamage',0))
    print(a['AverageDamage']*hands,p,wet,a['Speed'],*dam,file=writer)
 net=b['netAfterUtility']-peak
 money.append(dict(tag=tag,dps=round(m['TotalDPS'],2),spirit=m['Spirit'],free=m['SpiritUnreserved'],phys=m['PhysicalMaximumHitTaken'],inside=x['adjusted']['phys'],es=m['EnergyShield'],life=m['Life'],mana=m['Mana'],cost=cost,energy=energy,cap=cap,shocks=n,opening=b['manaAfterZeroRecoveryBurst']-cost,reserve=round(b['conduitThreshold'],2),net=round(net,2),half=round(net-.5*m['ManaRegenRecovery'],2),margin2=round(net-b['sandCost'],2)))
with open('study.in','w') as f:
 for x in rows:feed(x,f)
with open('limits.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=money[0],lineterminator='\n');w.writeheader();w.writerows(money)
subprocess.run(['g++','-std=c++17','-O3','combat.cpp','-o','combat'],check=True)
with open('study.in') as f,open('combat.csv','w') as out:
 subprocess.run(['./combat'],stdin=f,stdout=out,check=True)
