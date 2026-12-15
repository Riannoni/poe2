"""Count ordered strike completions, arrivals and genuine deaths. Python 3.10+."""
import csv
import gzip
import json
import xml.etree.ElementTree as ET
from pathlib import Path

HERE=Path(__file__).resolve().parent
def read(stem):
    return json.loads(gzip.decompress((HERE/(stem+'.json.gz')).read_bytes()))
trials={(t['id'],t['pair']):t for t in read('probe')}
final={(t['id'],t['profile']):t for t in read('finalstats')}
EPS=1e-8
for k,tag in final:
    x=ET.parse(HERE/f'{k}-{tag}.xml')
    nodes=set(map(int,x.find('.//Spec').get('nodes').split(',')))
    assert {5207,19206,7207,34814,63084,47569,31840,46442,52533}<=nodes
    assert x.find(".//Gem[@nameSpec='Shadow Assault']").get('quality')=='0'

def trial(k,tag):
    pair={'stock':'fast','repeat':'double','fast':'fast-double'}.get(tag)
    if pair is None:
        pair=('double-' if k=='MM-01B' else 'fast-')+tag
    r=trials[k,pair]
    if (k,tag) in final:
        assert r['effects']==final[k,tag]['effects']
    return r

def simulate(k,tag,limit=3,busy='all',pulse=0,contact=4,cap=5,life=9.9):
    data=trial(k,tag)
    repeat='Crescendo II' in data['supports']
    base=trials[k,'fast' if 'Rapid Attacks II' in data['supports'] else 'strong']
    speed=data['attackSpeed']
    fin_speed=base['attackSpeed'] if repeat else speed
    dash=data['effects']['Shade Dash']
    delay=1/dash['speed']
    hit_points=1227*1.7*(1.5 if tag=='strong' else 1)
    # First pass. One 5-second window, reset on movement, never start an
    # attack that would finish too late. No Shroud, precast or Glory.
    events=[]
    horizon=30
    for start in range(0,horizon,5):
        seq=0
        now=start
        if pulse:
            events.append((start+2,0,'pulse'))
        while True:
            fin=seq>=2
            now+=1/(fin_speed if fin else speed)
            if now>start+contact+EPS:
                break
            events.append((now,start+contact,'finish' if fin else 'hand'))
            seq=(seq+1)%(4 if repeat else 3)
    alive={}
    killed={}
    order=[]
    count=births=removed=expired=late=0
    busy_until=0
    first_full=None
    for now,end,event in sorted(events):
        for uid in list(alive):
            if now>=uid+life:
                expired+=1
                del alive[uid]
        if event=='pulse':
            for uid in list(alive):
                alive[uid]-=pulse
                if alive[uid]<=0:
                    killed[uid]=now
                    del alive[uid]
            continue
        count+=1
        if event!='finish':
            continue
        births+=1
        if len(alive)>=cap:
            del alive[min(alive)]
            removed+=1
        alive[now]=hit_points
        if len(alive)==cap and first_full is None:
            first_full=now
        n=min(len(alive),limit)
        if busy!='all' and now<busy_until:
            n=1 if busy=='fresh' else 0
        elif n:
            busy_until=now+delay
        # The newest shades connect first. As in 1.5, a queued dash is
        # kept on replacement. Count an interrupted one separately below.
        if now+delay>end+EPS:
            late+=n
        else:
            order.extend((uid,now+delay) for uid in sorted(alive,reverse=True)[:n])
    hits=sum(killed.get(uid,horizon+1)>at for uid,at in order)
    blast=data['effects'].get('Shade Explosion',{}).get('average',0)
    dmg=count*data['attackDamage']+hits*dash['average']
    return dict(build=k,variant=tag,contact=contact,cap=cap,duration=life,
                connectedLimit=limit,overlap=busy,pulse=pulse,hp=round(hit_points,1),
                strikes=count,created=births,firstFull=round(first_full,3) if first_full else '',
                expired=expired,replaced=removed,killed=len(killed),late=late,
                interrupted=len(order)-hits,dashes=hits,withoutBlast=round(dmg/horizon,1),
                allBlastsInRange=round((dmg+blast*len(killed))/horizon,1))

def main():
    variants={'MM-01B':['stock','repeat','strong','explode','fast'],
              'MM-02A':['stock','strong','explode']}
    out=[]
    with (HERE.parents[1]/'v1.5/cycle/comparison.csv').open() as f:
        previous=list(csv.DictReader(f))
    for k,tags in variants.items():
        for tag in tags:
            if tag in ('stock','repeat'):
                swap='r4' if tag=='repeat' else ('stock' if k=='MM-01B' else 'fast')
                ref=next(r for r in previous if r['setup']==k+'-focus' and r['swap']==swap
                         and r['seconds']=='30' and r['movePct']=='20')
                for i,busy,col in [(1,'all','pair'),(3,'all','three'),(3,'fresh','fresh'),(3,'locked','locked')]:
                    check=simulate(k,tag,i,busy,cap=3,life=6)
                    assert check['withoutBlast']==float(ref[col]),(check,ref[col])
            for contact in (4,3,5):
                for limit in (1,3,5):
                    for mode in ('all','fresh','locked'):
                        for pulse in (0,1500,2500,3500):
                            row=simulate(k,tag,limit,mode,pulse,contact)
                            out.append(row)
                            if limit==3 and contact==4 and mode=='all' and pulse in (0,2500,3500):
                                print(*(row[x] for x in ('build','variant','pulse','created','dashes','firstFull','killed','withoutBlast','allBlastsInRange')))
    assert len(out)==864
    with (HERE/'cycle.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=out[0],lineterminator='\n')
        w.writeheader()
        w.writerows(out)
if __name__=='__main__':
    main()
