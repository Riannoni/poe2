"""Reproduce the v1.7 dagger comparison from PoB snapshots. Python 3.10+."""
from collections import defaultdict, Counter
from functools import lru_cache
from itertools import product
from pathlib import Path
import csv, gzip, io, json, zipfile

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / "v1.6"
LICH, CHRONO = IDS = ("MM-01B", "MM-02A")
EPS = 1e-8
PHASES = ((4,4),(30,3),(30,4),(30,30),(60,3),(60,4),(60,60))
RAGE = ("rush","echo","twin","pin","pin2","bomb","bomb2")
old = {(x["id"],x["pair"]): x for x in json.load(gzip.open(OLD/"shadows/probe.json.gz"))}
with zipfile.ZipFile(OLD/"impale/evidence.zip") as z:
    blades = {(x["id"],x["style"]): x for x in json.loads(z.read("probe.json"))
              if x["count"]==5 and x["runes"]==int(x["id"]==CHRONO)}
choir = json.load(gzip.open(OLD/"engine/extra.json.gz"))[LICH+"-penRepeat-Essence Drain"]
with zipfile.ZipFile(HERE/"profiles.zip") as z:
    new = {(x["id"],x["tag"]): x for x in json.loads(z.read("rows.json"))}
    storms = {(x["id"],x["tag"]): x for x in json.loads(z.read("choir.json"))}
    assert len(storms)==10
    check = json.loads(z.read("choir-audit.json"))
    assert check["status"]=="pass" and len(check["results"])==sum(x["valid"] and t!="ref" for (_,t),x in storms.items())
    assert all(not x["warnings"] and not x["failed"] for x in check["results"])
    assert z.testzip() is None and len(new)==16
    audit = json.loads(z.read("audit.json"))
    assert audit["status"]=="pass" and len(audit["results"])==14
    assert all(not x["warnings"] and not x["failed"] for x in audit["results"])

@lru_cache(None)
def expected(times,prob):
    # Sequence of personal hits only. Refill one charge every 0.5 s from first spend.
    states = {(5,0):1.}
    count = 0.
    for t in times:
        nxt = defaultdict(float)
        for (n,due),p in states.items():
            while n<5 and due<=t+EPS:
                n+=1
                due=due+.5 if n<5 else 0
            if n:
                count+=p*prob
                nxt[n-1,due or t+.5]+=p*prob
                nxt[n,due]+=p*(1-prob)
            else:
                nxt[n,due]+=p
        states=nxt
        assert abs(sum(states.values())-1)<1e-7
    return count

def variants(k):
    for tag in RAGE:
        r=new[k,tag]
        assert r["valid"] and r["net"]>=20 and all(s["hit"]==100 for s in r["samples"])
        ref="rush" if "Rapid Attacks II" in r["supports"] else "slow"
        yield tag,"Crescendo II" in r["supports"],r["samples"],new[k,ref]["samples"]
    for tag in ("choir1","choir2","storm1","storm2"):
        r=storms[k,tag]
        if not r["valid"]:
            continue
        assert r["net"]>=20 and all(s["hit"]==100 for s in r["samples"])
        if tag=="choir2" and k==LICH:
            assert r["samples"][0]["hand"]==choir["primary"]["AverageDamage"]
            assert r["samples"][0]["lightning"]==choir["bolt"]["AverageDamage"]
        ref=storms[k,"ref"]["samples"] if tag.startswith("storm") else [dict(speed=old[k,"strong"]["attackSpeed"])]
        yield tag,tag.endswith("2"),r["samples"],ref
    for tag,pair in [("hard","fast-strong"),("blast","fast-explode"),("blade","fast"),
                     ("hard2","double-strong"),("blast2","double-explode"),("blade2","double"),
                     ("fast2","fast-double")]:
        if k==CHRONO and tag not in ("hard","blast","blade","hard2"):
            continue
        r=old[k,pair]
        ref="fast" if "Rapid Attacks II" in r["supports"] else "strong"
        dash=r["effects"]["Shade Dash"]
        s=dict(hand=r["attackDamage"],speed=r["attackSpeed"],shade=dash["average"],dash=dash["speed"])
        if tag.startswith("blade"):
            b=blades[k,"rapid" if tag=="blade" else "repeat"]
            assert b["net"]>=20
            u=b["skills"]["Impaling Blade"]
            s.update(extra="Impaling Blade",damage=u["avg"],cd=u["cooldown"])
        if tag.startswith("blast"):
            s.update(extra="Shade Explosion",damage=r["effects"]["Shade Explosion"]["average"])
        if k==CHRONO:
            assert r["net"]+26.4>=20
        yield tag,"Crescendo II" in r["supports"],[s],[dict(speed=old[k,ref]["attackSpeed"])]

def simulate(spec,phase,limit,pulse,mode,interrupt):
    tag,repeat,shots,base=spec
    length,contact=phase
    hp=1227*1.7*(1.5 if tag.startswith("hard") else 1)
    events=[(t,0,0,None) for t in range(2,length,5) if pulse]
    n=0
    ready=0
    for start in range(0,length,5 if length!=contact else length):
        seq=0
        t=start
        if mode=="reset":
            n=0
        while True:
            s=shots[n]
            t+=1/(base[n]["speed"] if repeat and seq>=2 else s["speed"])
            if t>start+contact+EPS:
                break
            events.append((t,start+contact,seq,s))
            if len(shots)>1 and mode!="zero" and t+EPS>=ready:
                n=min(n+1,3 if mode=="half" else 6)
                ready=t+.5
            seq=(seq+1)%(4 if repeat else 3)
    alive,stop={},{}
    hand=blade=burst=0.
    next_blade=count_blade=kills=born=late=replaced=0
    attacks,land=[],[]
    state=shots[0]
    for t,end,seq,s in sorted(events):
        for uid in list(alive):
            if t>=uid+9.9:
                del alive[uid]
        if s is None:
            for uid in list(alive):
                alive[uid]-=pulse
                if alive[uid]<=0:
                    kills+=1
                    stop[uid]=t
                    del alive[uid]
                    if state.get("extra")=="Shade Explosion":
                        burst+=state["damage"]
            continue
        state=s
        attacks.append(t)
        hand+=s["hand"]
        if s.get("extra")=="Impaling Blade" and t+EPS>=next_blade:
            next_blade=t+s["cd"]
            blade+=s["damage"]
            count_blade+=1
        if seq<2:
            continue
        if len(alive)>=5:
            uid=min(alive)
            del alive[uid]
            replaced+=1
            if interrupt:
                stop[uid]=t
        alive[t]=hp
        born+=1
        until=t+1/s["dash"]
        for uid in sorted(alive,reverse=True)[:limit]:
            if until>end+EPS:
                late+=1
            else:
                land.append((uid,until,seq==3,t==uid,s["shade"]))
    hits=[a for a in land if stop.get(a[0],length+1)>a[1]]
    first=sum(x[4] for x in hits if not x[2])
    second=sum(x[4] for x in hits if x[2])
    fresh=sum(x[4] for x in hits if x[2] and x[3])
    bolts=expected(tuple(attacks),shots[0]["crit"]/100) if "lightning" in shots[0] else 0
    bolt=bolts*shots[0].get("lightning",0)
    return dict(tag=tag,strikes=len(attacks),born=born,kills=kills,replaced=replaced,late=late,
                lost=len(land)-len(hits),one=sum(not x[2] for x in hits),two=sum(x[2] for x in hits),
                blades=count_blade,bolts=bolts,hand=hand/length,first=first/length,second=second/length,
                fresh=fresh/length,blade=blade/length,bolt=bolt/length,burst=burst/length)

def score(x,q=1,aim=1,edge=1,bolt=1,area=1):
    return (x["hand"]+aim*(x["first"]+(x["fresh"] if q=="new" else q*x["second"]))+
            edge*x["blade"]+bolt*x["bolt"]+area*x["burst"])

def csvbytes(rows):
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
    w.writeheader()
    for row in rows:
        w.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in row.items()})
    return f.getvalue().encode()

def main():
    parts,focus=[],[]
    totals=Counter()
    for k in IDS:
        choices=list(variants(k))
        for phase,limit,pulse,mode,cut in product(PHASES,(1,3,5),(0,1500,2500,3500),
                                                  ("zero","half","ramp","reset"),(False,True)):
            info=dict(id=k,seconds=phase[0],contact=phase[1],limit=limit,pulse=pulse,rage=mode,cut=int(cut))
            options=[simulate(s,phase,limit,pulse,mode,cut) for s in choices]
            parts.extend(dict(**info,**x) for x in options)
            if phase==(30,4) and limit==3 and pulse==0 and mode=="ramp" and not cut:
                d={x["tag"]:x for x in options}
                assert d["choir1"]["strikes"]==84 and d["storm1"]["strikes"]==d["rush"]["strikes"]
                assert round(score(d["blade"]),1)==(10480.0 if k==LICH else 7406.5)
                if k==LICH:
                    assert [round(score(d["fast2"],x)) for x in (0,"new",1)]==[8367,10087,13430]
                    assert [round(score(d["blade2"],x)) for x in (0,"new",1)]==[8629,10349,13692]
            if limit==3 and (phase==(30,4) or (not pulse and not cut and mode=="ramp")):
                for x in options:
                    focus.append(dict(**info,tag=x["tag"],miss=score(x,0),fresh=score(x,"new"),
                                      full=score(x),halfExtras=score(x,"new",1,.5,.5,.5)))
            fractions=(0,.5,1)
            for q,aim in product((0,.25,.5,.75,1,"new"),fractions):
                rows=[(x,score(x,q,aim,0,0,0)) for x in options]
                for edge,bolt,area in product(fractions,fractions if any(x["bolt"] for x in options) else (0,),fractions if pulse else (0,)):
                    scored=[(v+edge*x["blade"]+bolt*x["bolt"]+area*x["burst"],x["tag"]) for x,v in rows]
                    best=max(v for v,_ in scored)
                    winners=tuple(sorted(t for v,t in scored if best-v<EPS))
                    totals[k,mode,"+".join(winners)]+=1
    with zipfile.ZipFile(HERE/"matrix.zip","w") as z:
        z.writestr(zipfile.ZipInfo("parts.csv"),csvbytes(parts),compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo("focus.csv"),csvbytes(focus),compress_type=zipfile.ZIP_DEFLATED)
    (HERE/"wins.csv").write_bytes(csvbytes([dict(id=k,rage=m,winners=t,cases=v)
        for (k,m,t),v in sorted(totals.items())]))
    print(len(parts),"profiles x conditions;",sum(totals.values()),"scenarios")

if __name__=="__main__":
    main()
