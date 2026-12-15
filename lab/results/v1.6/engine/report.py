"""Reproduce the 30 s comparison from archived snapshots or a fresh native run."""
from pathlib import Path
from math import floor,ceil,comb
from collections import defaultdict
import csv,gzip,sys,json,hashlib,shutil,subprocess
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here.parents[1]/'v1.4/cycle'))
from model import simulate
if len(sys.argv)>1:
    w=Path(sys.argv[1])
    subprocess.run([sys.executable,str(here.parents[2]/'validate-reimport-audit-v11.py'),str(w/'audit.json'),'--ids','MM-01B'],check=True)
    for n in ('scan','extra','audit'):
        (here/(n+'.json.gz')).write_bytes(gzip.compress((w/(n+'.json')).read_bytes(),mtime=0))
    shutil.copyfile(w/'MM-01B-choir.xml',here/'MM-01B-choir.xml')
def load(n):
    return json.loads(gzip.decompress((here/(n+'.json.gz')).read_bytes()))
data={**load('scan'),**load('extra')}
assert load('audit')['results'][0]['warnings']==0
def dump(n,rows):
    with (here/n).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def timeline(speed,final=None):
    """Match the attack-only model's sequence across 4s contact and 1s movement."""
    seq=0
    for start in range(0,30,5):
        t=start
        while True:
            t+=1/(final if final and seq>=2 else speed)
            if t>start+4+1e-8: break
            yield t
            seq=(seq+1)%(4 if final else 3)

def expected(times,prob,storage=5):
    """One charge every 0.5 s, first recharge begins when a charge is spent."""
    states={(storage,0):1.}
    successful=0.
    for t in times:
        nxt=defaultdict(float)
        for (charges,due),p in states.items():
            while charges<storage and due<=t+1e-8:
                charges+=1
                due=due+.5 if charges<storage else 0
            if charges:
                successful+=p*prob
                nxt[charges-1,due or t+.5]+=p*prob
                nxt[charges,due]+=p*(1-prob)
            else:
                nxt[charges,due]+=p
        states=nxt
        assert abs(sum(states.values())-1)<1e-7
    return successful

def budget(r):
    a=r['primary']
    extras=[(r['shroud']['ManaCost']+2*r['knives']['ManaCost'],r['shroud']['Cooldown']),(r['night']['ManaCost'],6)]
    for k in ('heal','rift'):
        if r.get(k):
            extras.append((r[k]['ManaCost'],r[k]['Cooldown']))
    return (a['netNoLeech']-sum(cost/period for cost,period in extras)-sum(r.get(k,{}).get('ManaPerSecondCost',0)for k in ('bolt','spell')),
            a['ManaUnreserved']-a['ManaCost']-sum(cost for cost,_ in extras))

def energy(m):
    # L18 meta +51%, Boundless Energy II +45%. No triggered skill recharges the meter.
    return floor(100*1.96*min(m['power'],m['power']*m['crit']/m['EnemyAilmentThreshold'])+1e-9)/100

rows=[];meta=[]
for key,r in sorted(data.items()):
    ident,case=key[:6],key[7:-14]
    a=r['primary'];dash=r['shade'];b=r.get('bolt')
    final=3.06933 if 'crescendo ii' in a['active'][0][1].lower() else None
    panel=dict(strike=a,shade=dash,limit=3)
    if final:panel['finalSpeed']=final
    times=list(timeline(a['Speed'],final))
    prob=a['CritChance']/100
    n=len(times)
    if b:
        assert b['source'].endswith(': Shadow Assault') and b['ManaCost']==0 and b['Cooldown']==.5
        bolt=expected(times,prob)*b['AverageDamage']/30
    else:bolt=0
    net,opening=budget(r)
    rec=dict(build=ident,test=case,freeSpirit=a['SpiritUnreserved'],life=a['Life'],physical=a['PhysicalMaximumHitTaken'],
             strike=round(a['TotalDPS'],2),hits=n,crit=a['CritChance'],boltHit=round(b['AverageDamage'],2) if b else 0,
             boltDPS=round(bolt,2),netExcludingEclipse=round(net,2),openingExcludingEclipse=opening)
    for route in ['hands','pair','three','fresh','locked']:
        v=simulate('v16',ident,route,30,1,custom={'boss':panel})
        assert ('strike='+str(n)) in v['events']
        rec[route]=v['dps']
        rec[route+'PlusBolt']=round(v['dps']+bolt,1)
    rows.append(rec)
    if 'spell' in r:
        s=r['spell'];cap=s['MaxEnergy']
        assert s['source'].endswith(': Shade Dash')
        assert abs(energy(dash)*dash['Speed']*dash['CritChance']/100-s['EnergyPerSecond'])<1e-6
        e=energy(a);k=ceil(cap/e)
        direct=sum(comb(n,i)*prob**i*(1-prob)**(n-i)for i in range(k,n+1))
        def chance(dashes):
            return sum(comb(n,i)*prob**i*(1-prob)**(n-i)*comb(dashes,j)*prob**j*(1-prob)**(dashes-j)
                       for i in range(n+1)for j in range(dashes+1)if i*e+j*energy(dash)>=cap-1e-8)
        meta.append(dict(build=ident,test=case,power=a['power'],threshold=a['EnemyAilmentThreshold'],cap=cap,
            energyStrike=e,energyDash=energy(dash),critsNeeded=k,firstSecNoMovement=round(k/(prob*a['Speed']),1),
            firstSecAtMeanRate=round(k*30/(prob*n),1),p30Direct=direct,p30With24Dashes=round(chance(24),5),
            p30With69Dashes=round(chance(69),5),steadyDirectRate=round(n*prob/30/(.65*k+.35*ceil(cap/2/e)),5),
            nativeShadeRate=round(s['SkillTriggerRate'],5),perCast=s['ManaCost'],initialHit=round(s['AverageDamage'],2)))
dump('comparison.csv',rows)
dump('energy.csv',meta)
r=data['MM-01B-penRepeat-Essence Drain']
m=r['primary'];net,opening=budget(r)
assert net>=20 and opening>.35*m['Mana'] and r['night']['netNoLeech']>=20
path=here/'MM-01B-choir.xml'
v=dict(buildId='MM-01B',baseId='solo-better18',level=90,file=path.name,label='Хор бури и двойной удар',dps=m['TotalDPS'],es=m['EnergyShield'],
       life=m['Life'],mana=m['Mana'],physMaxHit=m['PhysicalMaximumHitTaken'],eleMaxHit=min(m[e+'MaximumHitTaken'] for e in ('Fire','Cold','Lightning')),
       netMana=net,hitChance=m['HitChance'],resists={e.lower():m[e+'Resist'] for e in ('Fire','Cold','Lightning','Chaos')},
       spirit=dict(total=m['Spirit'],unreserved=m['SpiritUnreserved']),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
       openingMana=opening,manaCost=m['ManaCost'],manaPerSecond=m['ManaPerSecondCost'],manaRegen=m['ManaRegenRecovery'],
       attributes={key.lower():[m[key],m['Req'+key]] for key in ('Str','Dex','Int')},buttons=5,
       notes='Эксперимент. «Удар грома» 20-го уровня с амулета срабатывает от критов без маны. По пять поддержек у него и у «Нападения из тени». На поясе +33% огня вместо +38% молнии. Снимите «Мрачную сделку» и «Затмение». Потеря 132 жизни. Польза выше, если часть теней промахивается.')
(here/'summary.json').write_text(json.dumps([v],ensure_ascii=False,indent=2)+'\n')
