"""Rage support sensitivity. No simultaneous bonus from Darkness or Eclipse."""
from pathlib import Path
import math
import csv
import gzip
import json

root=Path(__file__).resolve().parent
data=json.loads(gzip.decompress((root/'rage.json.gz').read_bytes()))


def value(metric, paired):
    if paired and 'OffHandAverageDamage' in metric:
        return metric['MainHandAverageDamage']+metric['OffHandAverageDamage']
    return metric['AverageDamage']


def hold(key, option, mode, contact, limit, horizon=30):
    records=data[key][option]
    repeat=option=='both'
    t=damage=spent=stacks=count=echo=0
    expiry=[]
    gain=-10.
    cap=None
    for start in range(0,horizon,5):
        seq=0
        t=start
        if mode=='reset':
            stacks=0
        while True:
            sample=records['samples'][stacks//5]
            a,b=sample['strike'],sample['shade']
            assert a['HitChance']==100
            fin=seq>=2
            # r4 contains exactly the same speed modifiers apart from Crescendo.
            speed=data[key]['r4']['samples'][stacks//5]['strike']['Speed'] if fin and repeat else a['Speed']
            if t+1/speed>start+contact+1e-8:
                break
            t+=1/speed
            count+=1
            spent+=a['ManaCost']
            damage+=value(a,seq!=1)
            if fin:
                expiry=([v for v in expiry if v>t]+[t+6])[-3:]
                n=min(len(expiry),limit)
                if seq==3 and mode in ('fresh','locked'):
                    n=0 if mode=='locked' else 1
                if t+1/b['Speed']<=start+contact+1e-8:
                    damage+=n*value(b,True)
                    echo+=n
            seq=(seq+1)%(4 if repeat else 3)
            if mode!='zero' and t-gain>=.5-1e-8:
                assert gain<0 or t-gain<4
                gain=t
                stacks=min(30,stacks+5)
                if stacks==30 and cap is None:
                    cap=round(t,3)
    return dict(setup=key,swap=option,mode=mode,movePct=(5-contact)*20,limit=limit,
                valid=records['valid'] and records['net']>=20,manaNet=round(records['net'],2),
                dps=round(damage/horizon,1),hits=count,dashes=echo,mana=spent,cap=cap)


assert len(data)==4
rows=[hold(k,o,m,c,n) for k in sorted(data) for o in sorted(data[k])
      for m in ['zero','reset','ramp','fresh','locked'] for c in (3,4) for n in (1,3)]
with (root/'rage.csv').open('w',encoding='utf-8',newline='') as f:
    out=csv.DictWriter(f, fieldnames=rows[0],lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
for k in sorted(data):
    for o in sorted(data[k]):
        print(k,o,[(r['mode'],r['dps']) for r in rows if r['setup']==k and r['swap']==o and
                    r['limit']==3 and r['movePct']==20])
