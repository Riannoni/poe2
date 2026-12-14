#!/usr/bin/env python3
"""Auditable 60s action/resource scenarios, not a game simulator.
Native direct and secondary hit proxies, no sum of trigger tooltip DPS.
Dagger: Darkness/Glory/Shade limits and conditional blind from documented mechanics;
sword: explicit ready/charge/parry sensitivity. No invented measured overlap rates.
"""
import csv,json,math,re,sys,pathlib,itertools
out=pathlib.Path(sys.argv[1])
def read_all(stem):
 return {r['id']:r for p in sorted(out.glob(stem+'-v06-*.json')) for r in json.loads(p.read_text())['results']}
audit=read_all('audit');special=read_all('special')
assert len(audit)==7
def action(r,group,effect=None,label=None):
 for a in r['actions']:
  if a['group']==group and (effect is None or a['effect']==effect) and (label is None or a['label']==label) and a.get('metrics') is not None:
   return a['metrics']
 return {}
def speed(m):return float(m.get('Speed',0) or 0)
def use(m):return float(m.get('TotalDPS',0) or 0)/speed(m) if speed(m)>0 else 0
def trigger(m,upper=False):return max(float(m.get('AverageDamage',0) or 0),use(m)) if upper else min(float(m.get('AverageDamage',0) or 0),use(m))
def cost(m):return float(m.get('ManaCost',0) or 0)
def nstat(r,pattern):
 return sum(float(m.group(1)) for n in r.get('unsupported',[]) for st in n.get('stats',[]) if (m:=re.search(pattern,st,re.I)))
def chrono(i):return i in ('MM-02A','MM-03A','MM-03B')
def dagger(i):return i in ('MM-01B','MM-02A')
def tests(i):return special.get(i,{}).get('tests',{})
def sands(i):
 t=tests(i)
 a=t.get('sands-1',{}).get('main',{});b=t.get('sands-60',{}).get('main',{})
 if not(a and b):return 1
 return (a['Speed']+b['Speed'])/2/audit[i]['base']['Speed']
scenarios=[]
# Parameters are intentionally a grid, not estimates of player or boss.
# Each profile reserves the same movement share; no leech, flask, or actual input automation.
for move in (0.2,0.4):
 for mode in ('direct','utility-low','utility-mid','utility-high'):
  scenarios.append(dict(move=move,mode=mode))
def sim(i,s,grim=False,use_eclipse=True,optimized=False,high_alert=True):
 r=audit[i];b=r['base'];dt=0.02;T=60
 mode=s['mode'];move=s['move'];isdag=dagger(i)
 # strict direct no assumed Sands; utility modes include modeled triangular cycle average.
 sf=sands(i) if mode!='direct' and chrono(i) else 1
 if mode=='direct':sf=1
 lvl={'direct':0,'utility-low':0,'utility-mid':1,'utility-high':2}[mode]
 cap=b['ManaUnreserved'];mana=cap;regen=b['ManaRegenRecovery'];minmana=cap;stalls=0
 damage=0;directdamage=0;secondary=0;ambushes=0;eclipses=0;eclipse_seconds=0.;last_end=0
 time=0.;cool={};counts={};dark=0.;glory=0.;shades=[];engulf_until=0.;stealth=False;expires=-1.;start_eclipse=-1.;last_tick=0
 alert_until=0.;phase=0;proc=0.;remnants=0.;lastcrit=False;glory_wasted=0.;maxshade=0;guard_peak=0.
 darkness_cap=30+nstat(r,r'\+(\d+) to Maximum Darkness')
 shade_cap=3+int(nstat(r,r'\+(\d+) to Shade Limit'))
 shade_duration=6*(1+nstat(r,r'(\d+)% increased Shade duration')/100)
 retention=[.35,.7,1][lvl];echo_hit=[.25,.65,1][lvl];pickup=[0.,.65,1][lvl]
 # no assumed live crit or regeneration for default; conditional Grim regen 1.5 or 3/s.
 grim_rate=(0 if lvl==0 else 1.5 if lvl==1 else 3.) if grim else 0.
 def gain(x):
  nonlocal dark,glory,glory_wasted
  if time<expires:x*=.2
  got=min(max(0,darkness_cap-dark),x);dark+=got
  # favorable explicit hypothesis: actual Darkness gained (incl. regen) adds Glory.
  if time>=expires:glory=min(100,glory+got)
  glory_wasted+=x-got
 def advance(t):
  nonlocal time,mana,minmana,dark,expires,eclipse_seconds,shades,last_tick
  end=min(T,time+t)
  while time<end-1e-8:
   h=min(dt,end-time);active=time<expires
   # Native net regeneration may be negative when persistent drain exceeds regen.
   mana=max(0,min(cap,mana+regen*h));minmana=min(minmana,mana)
   if isdag:
    if active:
     eclipse_seconds+=h
     elapsed=time-start_eclipse
     if elapsed>=3:
      drain=7.3*(2**int(elapsed-3))*h
      dark=max(0,dark-drain)
      if dark<=1e-9:expires=time
     # During Eclipse, existing shades cannot expire. Shift expiry timers.
     shades=[x+h for x in shades]
    if grim_rate>0:gain(grim_rate*h)
    shades=[x for x in shades if x>time]
   time+=h
 def addshade():
  nonlocal shades,maxshade
  # Survival uncertainty shortened duration, not a fabricated measured kill rate.
  shades=[x for x in shades if x>time]
  shades=sorted([*shades,time+shade_duration*retention])[-shade_cap:];maxshade=max(maxshade,len(shades))
 def cast(label,duration,c,dmg=0,extra=0):
  nonlocal mana,minmana,damage,directdamage,secondary,stalls
  if duration<=0:raise ValueError((i,label,duration))
  # Do not let actions enter the designated move window.
  cycle_end=math.floor((time+1e-7)/10)*10+10*(1-move)
  if time+duration>cycle_end+1e-7 or time+duration>T+1e-7:return False
  if mana+1e-9<c:
   stalls+=1;advance(min(.10,max(.001,cycle_end-time)));return False
  mana-=c;minmana=min(minmana,mana)
  damage+=dmg+extra;directdamage+=dmg;secondary+=extra;counts[label]=counts.get(label,0)+1
  advance(duration);return True
 # Direct only is a deterministic integer-cast baseline.
 if mode=='direct':
  for _ in range(6):
   end=(_*10)+10*(1-move)
   while time+1/b['Speed']<=end+1e-7:
    if not cast('primary',1/b['Speed'],cost(b),use(b)):pass
   advance((_+1)*10-time)
 else:
  # Dagger has a conditional blind state that follows Engulf (6s), not permanent forced buff.
  # Sword normal primary uses one mutually exclusive optional state at a time; no multiplication of separate PoB snapshots.
  while time<T-1e-6:
   cycle=int((time+1e-7)/10);phase=time-cycle*10
   activeend=cycle*10+10*(1-move)
   if time>=activeend-1e-6:advance((cycle+1)*10-time);continue
   available=activeend-time
   def ready(k):return time>=cool.get(k,0)-1e-6
   def setcd(k,n):cool[k]=time+n
   def trycast(label,m,duration=None,mana=None,dmg=None,extra=0):
    duration=duration if duration is not None else (1/speed(m)/sf if speed(m)>0 else .75)
    return cast(label,duration,cost(m) if mana is None else mana,use(m) if dmg is None else dmg,extra)
   if isdag:
    a=action(r,'Shadow Extraction','Shadow Extraction');a2=action(r,'Shadow Extraction','Backstab')
    sh=action(r,'Shadow Assault','Shadow Assault');sh2=action(r,'Shadow Assault','Shade Dash')
    grasp=action(r,'Blade of Night','Grasp of Darkness');shroud=action(r,'Shroud')
    if optimized:
     aa=tests(i).get('Shadow Extraction-best',{});ss=tests(i).get('Shadow Assault-best',{})
     if aa.get('eligible'):a,a2=aa['main'],aa['trigger']
     if ss.get('eligible'):sh,sh2=ss['main'],ss['trigger']
    if use_eclipse and lvl>=1 and glory>=100-1e-6 and dark>=.5*darkness_cap and time>=expires and ready('eclipse'):
     e=r.get('eclipse',{}).get('action',{})
     if cast('Eclipse',.75/sf,cost(e) or 77,0):
      start_eclipse=time;expires=T+1;glory=0;eclipses+=1;setcd('eclipse',1);continue
    if time>=expires and not stealth and ready('shroud') and available>.55:
     if cast('Shroud',.5/sf,cost(shroud),0):
      gain(10);stealth=True;alert_until=time+8;addshade();setcd('shroud',shroud.get('Cooldown',9));continue
    # Prefer primary Ambush after Shroud. Do not spend the same Darkness twice.
    amb=time<expires or stealth
    if not amb and engulf_until>time and ready('extract') and available>1.3:
     sub=trigger(grasp,lvl==2)+trigger(a2,lvl==2)
     if trycast('Shadow Extraction',a,2/max(speed(a),.1)/sf,cost(a),use(a)*2,sub):
      remnants+=pickup;gain(3*pickup);addshade();setcd('extract',[5,3.5,2.5][lvl]);continue
    if not amb and ready('assault') and available>1.1:
     # One complete 3-strike chain, one newly created shade, max limit. Never sum trigger DPS.
     ns=min(shade_cap,len(shades)+1)
     dash=trigger(sh2,lvl==2)*(1+max(0,ns-1)*echo_hit)
     if trycast('Shadow Assault',sh,3/max(speed(sh),.1)/sf,3*cost(sh),3*use(sh),dash):
      addshade();setcd('assault',[8,5.5,3.5][lvl]);continue
    blinded=engulf_until>time and (not high_alert or time>=alert_until)
    m=(r['ambushBlind'] if blinded else r['ambush']) if amb else (r['states']['blind'] if blinded else b)
    if amb:
     spent=darkness_cap if time<expires else dark
     factor=1+.02*spent*(1.22 if grim else 1.)
     hit=use(m)*factor
     echoes=hit*.5*len(shades)*echo_hit
    else:hit=use(m);echoes=0;spent=0
    before=time
    if trycast('Ambush' if amb else 'Blade of Night',m,1/max(speed(m),.1)/sf,cost(m),hit,echoes):
     if amb:
      ambushes+=1
      if before>=expires:dark=0;stealth=False
     engulf_until=time+6
     # Shroud is not credited with kills or damage. Engulf does not explode on every hit.
     continue
    if time<=before+1e-8:advance(max(.001,min(.1,available)))
   else:
    # Sword utility sequence uses 1 Earthrend, 1 Sand Scour -> readied spin, 1 dash per 10s.
    # No cooldown tooltip DPS credited. Optional charged blade, projectile, blade plunge sensitivity.
    earth=action(r,'Earthrend','Earthrend','Fissures');eruption=action(r,'Earthrend','Buried Blade','Eruption')
    charged=action(r,'Earthrend','Buried Blade','Charged Blades')
    sand=action(r,'Sand Scour','Sand Scour','Strike');dash=action(r,'Rending Dash','Rending Dash')
    spin=action(r,'Charged Slash','Charged Slash','Readied Spin');projectile=action(r,'Charged Slash','Charged Slash','Projectiles')
    # Treat a deliberate parry as mutually exclusive with forced shock windows.
    if lvl>=1 and ready('parry') and r['states']['parry']['TotalDPS']>b['TotalDPS']*1.1 and available>1.2:
     if cast('Parry (successful scenario)',.55,0,0):
      setcd('parry',10);cool['parryWindow']=time+1.5;continue
    if ready('earth') and available>1.25:
     if trycast('Earthrend',earth,extra=trigger(eruption,lvl==2)):
      setcd('earth',10);cool['chargedPending']=time;continue
    if ready('sand') and available>1.5:
     if trycast('Sand Scour',sand,1/max(speed(sand),.1)/sf+.25,cost(sand),use(sand)):
      setcd('sand',10);cool['readied']=time+2;continue
    if cool.get('readied',0)>time and available>.8:
     if trycast('Readied Spin',spin,1/max(speed(spin),.1)/sf,cost(spin),use(spin),trigger(projectile,lvl==2)*(0 if lvl==0 else 1)):
      cool['readied']=0;continue
    if ready('dash') and available>.7:
     if trycast('Rending Dash',dash,.6/sf,cost(dash),use(dash)):
      setcd('dash',10);continue
    # Only use Blade Plunge when evaluated on 2H; one explosion in low and mid.
    if i in ('MM-03A','MM-07A') and ready('plunge') and available>1.2:
     p=action(r,'Blade Plunge','Blade Plunge','Blade Plunge');ex=action(r,'Blade Plunge','Blade Plunge','Explosion')
     if trycast('Blade Plunge',p,1.,p.get('ManaPerSecondCost',0),use(p),trigger(ex,lvl==2)*(1 if lvl<2 else 3)):
      setcd('plunge',10);continue
    m=b
    if cool.get('parryWindow',0)>time:m=r['states']['parry']
    elif lvl>=1 and phase<10*(1-move)*(.5 if lvl==1 else .85):m=r['states']['shock15']
    extra=0
    if 'chargedPending' in cool and time-cool['chargedPending']>=1:
     extra=trigger(charged,lvl==2)*(0 if lvl==0 else 1 if lvl==1 else 2)
    before=time
    if trycast('Charged Slash',m,1/max(speed(m),.1)/sf,cost(m),use(m),extra):
     if extra:cool.pop('chargedPending',None)
     continue
    if time<=before+1e-8:advance(max(.001,min(.1,available)))
 return dict(id=i,scenario=mode,move_pct=int(move*100),grim=grim,eclipse_enabled=use_eclipse,optimized_secondaries=optimized,high_alert=high_alert,dps=round(damage/T,2),direct_dps=round(directdamage/T,2),secondary_dps=round(secondary/T,2),min_mana_pct=round(minmana/cap*100,2),stalls=stalls,ambushes=ambushes,eclipses=eclipses,eclipse_s=round(eclipse_seconds,2),darkness_cap=darkness_cap if isdag else '',shade_cap=shade_cap if isdag else '',shade_duration_s=round(shade_duration,2) if isdag else '',max_shades=maxshade if isdag else '',actions=json.dumps(counts,separators=(',',':')),sands_speed_proxy=round(sf,4))
rows=[sim(i,s) for i in audit for s in scenarios]
for i in audit:
 if dagger(i):
  for s in scenarios:
   if s['mode'] in ('utility-mid','utility-high'):
    rows.append(sim(i,s,grim=True));rows.append(sim(i,s,grim=True,use_eclipse=False))
    rows.append(sim(i,s,grim=True,optimized=True))
    rows.append(sim(i,s,grim=True,optimized=True,high_alert=False))
def csvwrite(p,rs):
 keys=list(dict.fromkeys(k for r in rs for k in r))
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rs)
csvwrite(out/'rotation-v06.csv',rows)
# Algebraic crossover, independent of speculative timings: minimum extra damage per second.
breaks=[]
for i in audit:
 if not dagger(i):continue
 b=audit[i];norm=b['base']['TotalDPS'];blind=b['states']['blind']['TotalDPS'];amb=b['ambushBlind']['TotalDPS'];D=30+nstat(b,r'\+(\d+) to Maximum Darkness');S=3+int(nstat(b,r'\+(\d+) to Shade Limit'))
 for target in ['MM-03B','MM-06B','MM-07B']:
  other=audit[target]['base']['TotalDPS']
  for n in [0,1,3,S]:
   burst=amb*(1+.02*D)*(1+.5*n)
   # Pure hit-rate interpolation at full speed; no utility time. Necessary, not sufficient, for parity.
   fraction=(other-blind)/(burst-blind) if burst>blind else math.inf
   breaks.append(dict(id=i,target=target,blind_normal_dps=blind,raw_target_dps=other,extra_dps_needed=max(0,other-blind),darkness=D,echoes=n,full_darkness_ambush_burst_dps=round(burst,2),required_burst_share_pct=round(max(0,fraction)*100,2)))
csvwrite(out/'dagger-crossover.csv',breaks)
# Native defence thresholds + separate delayed damage/DoT sensitivity (not a survival simulation).
defrows=[]
for i,r in audit.items():
 m=r['base'];ph=m['PhysicalMaximumHitTaken'];dot=r['states']['dot']
 # Phased Form delayed component: bracket 30% of initial post-reduction hit or 30% raw.
 # Scale native immediate physical max hit by .7/.91 and .7/1 if no Rift/regen; no evasion included.
 lo=ph*.7 if chrono(i) else ph;hi=ph*.7/.91 if chrono(i) else ph
 phys2=r['states']['phys2000'];ele=r['states']['ele2000pen25'];chaos=r['states']['chaos2000']
 defrows.append(dict(id=i,immediate_phys_max=ph,delayed_no_rift_low=round(lo,2),delayed_no_rift_high=round(hi,2),fire_max_pen25=ele.get('FireMaximumHitTaken'),chaos_max=m.get('ChaosMaximumHitTaken'),phys2000_native_ehp=phys2.get('TotalEHP'),ele2000pen25_native_ehp=ele.get('TotalEHP'),chaos2000_native_ehp=chaos.get('TotalEHP'),es=m['EnergyShield'],es_recharge_s=m.get('EnergyShieldRecharge'),es_delay=m.get('EnergyShieldRechargeDelay'),life=m['Life'],evasion=m.get('EvadeChance'),dot_phys_mult=dot.get('PhysicalTakenDotMult'),dot_chaos_mult=dot.get('ChaosTakenDotMult'),dot_fire_mult=dot.get('FireTakenDotMult')))
csvwrite(out/'defence-v06.csv',defrows)
print('MODEL06',len(rows),len(breaks),len(defrows))
for x in sorted([r for r in rows if r['scenario']=='utility-mid' and r['move_pct']==20 and not r['grim']],key=lambda r:-r['dps']):print(x['id'],x['dps'],x['min_mana_pct'],x['stalls'],x['ambushes'],x['eclipses'],x['max_shades'])
