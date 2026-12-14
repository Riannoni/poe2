"""Conservative action-budget sensitivity using actual final native skill metrics.
No measured boss AI, no leech/flasks, no full conditional peak credit.
Rage generation: assume one landed eligible melee hit per generator action.
Sands: interpolate native endpoint rates; no refund from Rift.
"""
import csv,json,math,pathlib,sys
out=pathlib.Path(sys.argv[1])
rs={r['id']:r for p in out.glob('final-v10-*.json') for r in json.loads(p.read_text())['results']}
assert len(rs)==5
def one(p,skill,label=None):
 return next(a['metrics'] for a in p['skills'][skill] if label is None or a['label']==label)
def per_use(m):
 return m['TotalDPS']/m['Speed']
def mana(m):
 return m.get('ManaCost',0)
def sim(id,p,move,utility,sands):
 b=p['base'];dt=0.02;T=60.;t=0.;pool=b['ManaUnreserved'];mp=pool;regen=b['ManaRegenRecovery'];low=mp;damage=0.;prim=0.;aux=0.;stalls=0;rage=0.;last=-100;actions={};cool={}
 dag=id in ('MM-01B','MM-02A')
 def advance(d):
  nonlocal t,mp,rage
  end=min(T,t+d)
  if end>max(t,last+4):
   rage=max(0,rage-5*(end-max(t,last+4)))
  mp=min(pool,mp+regen*(end-t));t=end
 def cast(n,d,c,dmg,gain=0):
  nonlocal mp,low,damage,prim,aux,stalls,rage,last
  if t+d>activeend+1e-8:return False
  if mp+1e-8<c:
   stalls+=1;advance(min(.1,activeend-t));return False
  mp-=c;low=min(low,mp);damage+=dmg
  if n=='primary':prim+=dmg
  else:aux+=dmg
  actions[n]=actions.get(n,0)+1
  advance(d)
  if gain:rage=min(30,rage+gain);last=t
  return True
 while t<T-1e-7:
  cy=int((t+1e-7)//10);activeend=cy*10+10*(1-move)
  if t>=activeend-1e-7:advance((cy+1)*10-t);continue
  remain=activeend-t
  def ready(n):return t>=cool.get(n,0)-1e-7
  def use(n,m,d,period,dmg,gain=0,cost=None):
   if ready(n) and cast(n,d,mana(m) if cost is None else cost,dmg,gain):
    cool[n]=t+period;return True
   return False
  if utility:
   # One complete 3-strike chain for daggers; deliberately credit just 5 Rage,
   # and no Shade Dash, poison, Grasp, Eclipse or spectral impale damage.
   if dag:
    a=one(p,'Shadow Assault','Strikes')
    if remain>1.0 and use('Shadow Assault',a,3/a['Speed'],2.5,3*per_use(a),5,3*mana(a)):continue
    a=one(p,'Shroud')
    if remain>.6 and use('Shroud',a,.5,9,0):continue
   else:
    a=one(p,'Sand Scour','Strike')
    if remain>.7 and use('Sand Scour',a,1/a['Speed'],2.5,per_use(a),5):continue
    a=one(p,'Blade Conduit')
    if remain>.8 and use('Blade Conduit',a,.8,6.01,a['AverageDamage']):continue
    a=one(p,'Intimidate','Intimidate')
    if remain>.8 and use('Intimidate',a,.8,8.02,0):continue
   # Reserve a defensive action. Rift receives no refund.
   if 'Temporal Rift' in p['skills']:
    a=one(p,'Temporal Rift')
    if remain>.12 and use('Temporal Rift',a,.1,10,0):continue
   elif 'Convalescence' in p['skills']:
    a=next(x['metrics'] for x in p['skills']['Convalescence'] if x['metrics'].get('Cooldown',0)>0)
    if remain>.5 and use('Convalescence',a,.5,30.03,0):continue
  m=b
  if utility and rage>=29.999:m=p['rage30']
  elif utility and rage>=15:m=p['rage15']
  sf=1.
  if sands and 'sands60' in p:
   x=t%20;frac=x/10 if x<=10 else (20-x)/10
   sf=(p['sands1']['Speed']+(p['sands60']['Speed']-p['sands1']['Speed'])*frac)/b['Speed']
  speed=m['Speed']*sf
  before=t
  if cast('primary',1/speed,m['ManaPerSecondCost']/m['Speed'],per_use(m)):continue
  if t<=before+1e-8:advance(min(.1,remain))
 return dict(id=id,movement_pct=round(100*move),utility=utility,sands_proxy=sands,dps=round(damage/T,2),primary_dps=round(prim/T,2),secondary_dps=round(aux/T,2),min_mana_pct=round(low/pool*100,2),stalls=stalls,actions=json.dumps(actions,separators=(',',':')))
rows=[]
for i,r in rs.items():
 p=r['profiles']['boss'];assert p['valid']
 for move in (.2,.4):
  for utility in (False,True):
   for sands in ([False,True] if 'sands60' in p else [False]):
    rows.append(sim(i,p,move,utility,sands))
with (out/'rotation-v10.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for r in rows:
 if r['utility'] and (r['sands_proxy'] or r['id'] not in ('MM-03B','MM-02A')):print(r)
print('ROTATION10',len(rows))
