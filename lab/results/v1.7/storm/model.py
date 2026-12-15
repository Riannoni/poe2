"""MM-06B 1.7. Rebuild results using only Python 3 and PoB snapshots."""
import json, math, random, statistics, csv
from pathlib import Path
p=Path(__file__).resolve().parent
data=json.loads((p/'snap.json').read_text())
sweep=json.loads((p/'sweep.json').read_text())
N=3000
base=data['ward']['states']
speed=base['00']['sword']['Speed']
hold=base['00']['sword']['ShockDuration']
assert speed==4.032 and hold==8.8
for z in ('00','01','02'):
    b=base[z]['sword']
    assert b['HitChance']==100 and b['CurrentShock']==int(z)*25
    assert b['TotalDPS']==data['offense']['states'][z]['sword']['TotalDPS']
    for k in ('00','10','20'):
        assert b['TotalDPS']==data['triple']['states'][k[0]+z[1]]['sword']['TotalDPS']
assert all(a['req']['ok'] for a in data.values())
assert all(v['net']<0 for k,v in sweep.items() if int(k)>=18)
assert max(int(k) for k,v in sweep.items() if v['net']>=20)==12
def run(tag,case='reference',sec=30):
    assert tag!='lite', 'Level 12 curse above enemy cap 61'
    states=data[tag]['states']
    mask=1 if tag=='conduit' else 3
    x=states[str(mask)+'2']
    spells=[v for k,v in x.items() if k!='sword']
    assert abs(spells[0]['EnergyPerSecond']/(speed*2*x['sword']['ShockChance']/100)-(34.4 if tag=='conduit' else 27.8))<1e-5
    n=math.ceil(spells[0]['MaxEnergy']/(34.4 if tag=='conduit' else 27.8))
    assert n==dict(triple=15,conduit=10,utility=6,lite=6)[tag]
    assert all(v['source']=="Cast on Elemental Ailment's Trigger: Charged Slash" for v in spells)
    money=data[tag]['resources']['netAfterUtility']
    net=money-sum(v['ManaPerSecondCost'] for v in spells)
    cd=x['fb']['Cooldown']
    assert cd==6.006 and not x.get('lc',{}).get('Cooldown')
    delay=x.get('ew',{}).get('CurseDelay',0)
    duration=x.get('ew',{}).get('Duration',0)
    cost=sum(v['ManaCost'] for v in spells)-x['fb']['ManaCost']
    stats={}
    for key,v in states.items():
        s=v['sword']; a,b=s['hands']
        stats[int(key)]=(s['TotalDPS']/speed,a/100,b/100,
            v.get('lc',{}).get('AverageDamage',0),v.get('fb',{}).get('AverageDamage',0))
    times=[i/speed for i in range(1,int(sec*speed)+1) if case=='continuous' or i/speed%5<4]
    rng=random.Random(170621)
    dbase=dsword=dspell=dbomb=shots=bombs=joint=applied=0
    first=[]; samples=[]
    for trial in range(N):
        a1=a2=b1=b2=-100
        meter=ready=0
        curse_end=exposure_end=0
        first_time=None
        direct=alt=bolts=boom=0
        # A reapplication extends the current debuff. When it cannot overlap,
        # schedule the next delayed start and retain the prior ending.
        curses=[]; exposures=[]
        for t in times:
            r=rng.random(); q=rng.random()
            st=(t<a1)+(t<a2)
            ref,pa,pb,_,_=stats[st]
            direct+=ref
            successes=(r<pa)+(q<pb)
            if case=='immune': successes=0
            if case=='locked': successes=min(successes,2-st)
            if successes: a2,a1=a1,t+hold
            if successes==2 and case!='oneStack': a2=a1
            if case=='oneStack': a2=-100
            st=(t<b1)+(t<b2)
            if curses and t>=curses[0]:
                curse_end=curses.pop(0)+duration
            if exposures and t>=exposures[0]:
                exposure_end=exposures.pop(0)+8
            f=(t<exposure_end)+2*(t<curse_end)
            joint+=f==3;applied+=f>=2
            dmg,pa,pb,_,_=stats[10*f+st]
            alt+=dmg
            successes=(r<pa)+(q<pb)
            if case=='immune': successes=0
            if case=='locked': successes=min(successes,2-st)
            if not successes: continue
            b2,b1=b1,t+hold
            if successes==2 and case!='oneStack': b2=b1
            if case=='oneStack': b2=-100
            meter+=min(1,successes) if case=='oneEvent' else successes
            if meter<n: continue
            if case=='gate' and t<ready:
                meter=n
                continue
            meter=0 if case=='gate' else meter-n
            if first_time is None: first_time=t
            shots+=1
            st=(t<b1)+(t<b2)
            bolts+=stats[10*f+st][3]
            if mask==3 and (case!='moving' or t%5+delay<4):
                if case=='replace': curses.clear()
                curses.append(t+delay)
            if t>=ready:
                ready=t+cd;bombs+=1
                if case!='moving' or t%5+1<4:
                    exposures.append(t+1)
                # Optional bomb contribution is not included in the decision.
                if t+4<=sec and case!='moving':
                    boom+=stats[10*mask+st][4]
        if first_time is not None: first.append(first_time)
        dbase+=direct; dsword+=alt; dspell+=bolts; dbomb+=boom
        samples.append(100*((alt+bolts)/direct-1))
    first.sort()
    joint=100*joint/(len(times)*N)
    gain=(dsword/dbase-1)*100
    bolt=dspell/dbase*100
    return dict(tag=tag,case=case,sec=sec,N=N,hits=len(times),firstMean=statistics.mean(first) if first else None,
        first95=first[math.ceil(.95*len(first))-1] if first else None,anyPct=100*len(first)/N,
        casts=shots/N,bombs=bombs/N,cursePct=applied*100/(N*len(times)),jointPct=joint,
        ward= dbase/sec/N,swordPct=gain,onePct=gain+bolt,threePct=gain+3*bolt,bombExtraPct=100*dbomb/dbase,
        oneMC95=1.96*statistics.stdev(samples)/math.sqrt(N),manaPeak2NoRage=net,manaAvg=money-(shots*cost+bombs*x['fb']['ManaCost'])/(N*sec))
if __name__=='__main__':
    rows=[]
    for tag in ('triple','conduit','utility'):
        for sec in (5,15,30): rows.append(run(tag,sec=sec))
        for case in ('oneEvent','oneStack','continuous','gate','moving','immune','replace','locked'):
            if case=='replace' and tag=='conduit': continue
            rows.append(run(tag,case))
        print(tag,flush=True)
    with (p/'results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,lineterminator='\n',fieldnames=rows[0].keys());w.writeheader()
        for x in rows:
            if x['case']=='immune': assert x['casts']==0 and x['onePct']==0
            w.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in x.items()})
