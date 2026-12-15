"""Event order: completed action, shock roll, Rage and recent trigger, proxy attacks.
Exact distribution of latest successful shock, conditional on the schedule.
Python 3.10+. Run next to pob.json or pob.json.gz.
"""
import csv, gzip, json, math
from pathlib import Path
from bisect import bisect_right

base = Path('pob.json')
raw = json.loads(base.read_bytes() if base.exists() else gzip.decompress(Path('pob.json.gz').read_bytes()))
names = ['earth', 'living', 'guard', 'impale']
assert len(raw) == len(names)
data = dict(zip(names, raw))
tab = {}
for k, r in data.items():
    assert r['file'] == 'MM-07B-' + ('guard' if k == 'earth' else k) + '.xml'
    assert len(r['states']) == 28
    for s in r['states']:
        tab[k, s['hot'], s['shocked'], s['rage']] = s
        a = s['direct']
        assert a['HitChance'] == 100 and a['SpiritUnreserved'] == 2 and a['ShockDuration'] == 8.8
        if k in ['living', 'earth']:
            assert r['proc']['Cooldown'] == .2 and not r['proc']['ManaCost']
            assert s['bolt']['Time'] == 0 and 'Speed' not in s['bolt']
            assert s['bolt']['Cooldown'] == .264 and s['bolt']['lvl'] == 18
            assert 'Lightning Attunement' in a['applied']
        assert a['Speed'] == tab[k,False,False,s['rage']]['direct']['Speed']
weak = next(x['AverageDamage'] for x in data['living']['minion'] if x['name']=='LivingLightningZapAttack')

def expected(k, part, t, state):
    rage, until, shock = state
    p = sum(v for end,v in shock.items() if end>t)
    a,b = (tab[k,t<until,x,rage][part] for x in (False,True))
    return (1-p)*a['AverageDamage'] + p*b['AverageDamage']

def apply_shock(k, t, state, lock):
    rage, until, shock = state
    result = {}
    for end, mass in shock.items():
        p = 0 if lock and t<end else tab[k,t<until,t<end,rage]['direct']['ShockChance']/100
        result[end] = mass*(1-p)
        result[t+8.8] = result.get(t+8.8,0)+mass*p
    assert abs(sum(result.values())-1)<1e-10
    return result

def fight(profile, earth, contact, bonus, gap=1., cap='fifo', lock=False, immediate=False, samples=None):
    rage = until = ready = attacks = casts = mana = direct = extra = erupt = zaps = hot_hits = 0
    shock = {0.:1.}
    last = -10
    summons, blades, times, states = [], [], [], []
    peak = denials = evictions = 0
    for start in range(0,30,5):
        t = start
        opener = earth
        while True:
            k = 'earth' if opener else profile
            opener = False
            a = tab[k,False,False,rage]['direct']
            t += 1/a['Speed']
            if t > start+contact+1e-9: break
            before = (rage,until,shock)
            direct += expected(k,'direct',t,before)
            mana += a['ManaCost']
            if k=='earth':
                blades.append(t)
                erupt += expected(k,'erupt',t,before)
            else:
                attacks += 1
                hot_hits += int(t<until)
                shock = apply_shock(k,t,before,lock)
                if t-last >= .5:
                    last, rage = t,min(30,rage+5)
            if k=='impale' and t>=ready:
                extra += expected(k,'bolt',t,before)
                casts += 1
                ready = t+tab[k,False,False,0]['bolt']['Cooldown']
                if bonus: until = t+4
            if k in ('living','earth'):
                assert not summons or t-summons[-1][0]>.2
                active = [s for s in summons if s[2]>t+1e-9]
                assert len(active)<=8
                if len(active)==8 and cap=='reject':
                    denials += 1
                else:
                    if len(active)==8:
                        active[0][2] = t
                        evictions += 1
                    peak = max(peak,min(8,len(active)+1))
                    summons.append([t,k,t+(3-int(immediate))*gap])
                    if bonus: until=t+4
            times.append(t)
            states.append((rage,until,shock))
    def snapshot(t):
        return states[bisect_right(times,t)-1]
    def contact_at(t):
        return t < 30 and t%5<contact
    shots = []
    for birth,k,end in summons:
        for i in range(3):
            t = birth+(1+i-int(immediate))*gap
            if t<=end+1e-9 and contact_at(t):
                shots.append(expected(k,'bolt',t,snapshot(t)))
    # Optional: one full four-second charge starts instantly at each fissure.
    # No recharge, missed shots in the downtime are lost.
    for birth in blades:
        for i in range(1,6):
            t = birth+i*.8
            if contact_at(t):
                zaps += expected('earth','charged',t,snapshot(t))
    if samples is not None: samples.extend(shots)
    n, total = len(shots), sum(shots)
    assert n<=3*len(summons)
    return dict(build=profile+('+earth' if earth else ''),contact=contact,bonus=int(bonus),lock=int(lock),
        interval=gap,first=0 if immediate else gap,cap=cap,slashes=attacks,buffed=hot_hits,earth=len(blades),
        mana=mana,impales=casts,summons=len(summons),peak=peak,evicted=evictions,rejected=denials,
        bolts=n,avgBolt=total/n if n else 0,direct=direct/30,impale=extra/30,base=(direct+extra)/30,
        legacy=(direct+extra+n*weak)/30,allBolts=(direct+extra+total)/30,
        addErupt=erupt/30,addCharged=zaps/30)

def save(file, rows):
    with open(file,'w',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(x,3) if isinstance(x,float) else x for k,x in row.items()})

rows, thresholds = [], []
for contact in (4,3):
    for bonus in (True,False):
        for lock in (False,True):
            guard = fight('guard',False,contact,bonus,lock=lock)
            impale = fight('impale',False,contact,bonus,lock=lock)
            assert guard['slashes']==(73 if contact==4 else 54)
            assert impale['impales']==6
            rows += [guard,impale]
            targets = {'guard':guard['base'],'impale':impale['base']}
            if bonus and not lock:
                # Earlier comparison, v1.6/cross/combat.csv
                targets.update({'ember':19975.69,'quickrain':20827.66,'rain':20891.00}
                               if contact==4 else {'ember':14148.2,'quickrain':13771.53})
            for profile, earth in [('guard',True),('living',False),('living',True)]:
                for gap,cap,immediate in [(.264,'fifo',False),(1.,'fifo',False),
                        (1.,'reject',False),(2.,'fifo',False),(2.,'reject',False),(2.,'fifo',True)]:
                    shots = []
                    row = fight(profile,earth,contact,bonus,gap,cap,lock,immediate,shots)
                    rows.append(row)
                    if lock or (profile=='living' and earth):continue
                    for target, score in targets.items():
                        needed = max(0,(score-row['base'])*30)
                        n,avg = row['bolts'],row['avgBolt']
                        hits = math.floor(needed/avg)+1 if avg else None
                        def count(reverse):
                            total = 0
                            for i,x in enumerate(sorted(shots,reverse=reverse),1):
                                total += x
                                if total>needed:return i
                            return 'NA'
                        thresholds.append(dict(build=row['build'],contact=contact,bonus=int(bonus),
                            interval=gap,first=row['first'],cap=cap,target=target,targetDPS=score,
                            base=row['base'],gapDamage=needed,available=n,mean=avg,
                            hits=hits,best=count(True),worst=count(False),perSummon=hits/row['summons'] if hits else None,
                            sharePct=100*hits/n if n else None,requiredMean=needed/n if n else None))
save('windows.csv',rows)
save('thresholds.csv',thresholds)
print('OK',len(rows),len(thresholds))
