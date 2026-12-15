"""Completed base attacks only, no assumed buffs. One hit with a focus, two simultaneous hits with two swords.

Shocks from either hand benefit only later attacks. Last-application time is
a discrete state. Chance and magnitude use snapshots with/without an existing
shock. Motion interrupts attacks. Rage can be gained once in 0.5 seconds and
the action that obtains a stack still uses the previous stack count.
"""
from pathlib import Path
import math, json, csv, sys

root=Path(__file__).parent
db={}



def run(ident,tag,horizon,mode,retreat=0,reset=False,fail=False):
    samples={x["rage"]:x for x in db[ident,tag]["samples"]}
    hands=("MainHand","OffHand") if db[ident,tag]["kind"]!="focus" else ("MainHand",)
    t=0.0
    count,damage,exposure,mana=0,0.,0.,0.
    gain,cap=-100.,None
    rage=0
    states={0.:1.}
    shock=(mode=="boss" and not fail)
    for begin in range(0,horizon,5 if retreat else horizon):
        t=max(t,begin)
        end=min(begin+5-retreat,horizon) if retreat else horizon
        if reset:
            rage=0
            states={0.:1.}
        while True:
            sample=samples[rage]
            a=sample[mode]
            b=sample.get('shocked',a) if shock else a
            assert a["HitChance"]==100 and a["Speed"]==b["Speed"]
            t2=t+1/a['Speed']
            if t2>end+1e-8:
                break
            t=t2
            duration=a.get("ShockDuration",0)
            p=sum(v for expiry,v in states.items() if expiry>t)
            exposure+=p
            damage+=((1-p)*a['TotalDPS']+p*b['TotalDPS'])/a['Speed']
            count+=1
            mana+=a["ManaCost"]
            if shock and duration:
                def chance(s):
                    return 1-math.prod(1-s[h+"ShockChance"]/100 for h in hands)
                q0,q1=chance(a),chance(b)
                assert all(a[h+"ShockDuration"]==b["ShockDuration"]==duration for h in hands)
                next_states={0.:(1-p)*(1-q0),t+duration:(1-p)*q0+p*q1}
                for expiry,v in states.items():
                    if expiry>t:
                        next_states[expiry]=v*(1-q1)
                states=next_states
                assert math.isclose(sum(states.values()),1.)
            if tag=="rage" and t-gain>=.5-1e-8:
                assert t-gain<4 or gain<0 or reset
                rage=min(30,rage+5)
                gain=t
                if rage==30 and cap is None:
                    cap=round(t,4)
    return dict(id=ident,mode=mode,tag=tag,seconds=horizon,move=retreat,
                reset=reset,noShock=fail,hits=count*len(hands),damage=round(damage,2),
                dps=round(damage/horizon,2),shockHitFraction=round(exposure/count,5),
                cap=cap,mana=mana)

def collect(strict=True):
    data=[]
    for f in sorted(Path('rows').glob('*.json')):
        row=json.load(f.open())
        ident,tag=row['name'],row['tag']
        db[ident,tag]=row
        m,r=row['m'],row['r']
        assert row['boss']=='Pinnacle' and row['n']['asc']==8
        rec=dict(name=ident,links=tag,valid=row['valid'],ordinary=row['n']['ordinary'],asc=row['n']['asc'])
        rec.update({k:round(m[k],2) for k in ('TotalDPS','Speed','CritChance','HitChance','ManaCost','Life','EnergyShield','PhysicalMaximumHitTaken','ChaosMaximumHitTaken','Mana','ManaRegenRecovery','Spirit','SpiritUnreserved','FireResistTotal','ColdResistTotal','LightningResistTotal','ChaosResistTotal','Str','ReqStr','Dex','ReqDex','Int','ReqInt')})
        rec.update(panel1=round(r['netAfterUtility'],2),panel2=round(r['scenarios'][2]['netAfterUtility'],2),opening=r['manaAfterZeroRecoveryBurst'],margin35=round(r['manaAfterZeroRecoveryBurst']-r['conduitThreshold'],2))
        rec['lossLimitPct']=round(100*(rec['panel1']-20)/rec['ManaRegenRecovery'],2)
        assert all(p['boss']['enemy']=='Pinnacle' and p['boss']['distance']==20 for p in row['samples'])
        if row['valid']:
            for key,sec,move,reset,fail in [('burst3',3,0,False,False),('contact30',30,0,False,False),('move30',30,1,False,False),('reset30',30,1,True,False),('dry30',30,1,False,True),('move120',120,1,False,False)]:
                phase=run(ident,tag,sec,'boss',move,reset,fail)
                rec[key]=phase['dps']
                if key=='move30':
                    rec.update(hits30=phase['hits'],rageCap=phase['cap'],shockFraction=phase['shockHitFraction'])
        data.append(rec)
        print('%-42s'%f.stem,round(m['TotalDPS']),round(rec.get('move30',0)),m['PhysicalMaximumHitTaken'],round(rec['panel1']),round(rec['lossLimitPct'],2),rec['SpiritUnreserved'],m['Str']-m['ReqStr'],m['Dex']-m['ReqDex'],m['Int']-m['ReqInt'],m['FireResistTotal'],m['ColdResistTotal'],m['LightningResistTotal'],row['valid'])
    if strict:
        profiles=json.load(open('cases.json'))+json.load(open('additional.json'))
        assert set(db)=={(r['name'],t) for r in profiles for t in (['mastery','rage'] if r['rage'] else ['mastery'])}
    with open('comparison.csv','w') as f:
        writer=csv.DictWriter(f,lineterminator='\n',fieldnames=list(dict.fromkeys(k for r in data for k in r)))
        writer.writeheader()
        writer.writerows(data)
if __name__=='__main__':collect('--partial' not in sys.argv)
