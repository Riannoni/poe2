-- Explicit setup tests outside the primary leaderboard comparison.
local function get(p) local f=assert(io.open(p));local buf=f:read("*a");f:close();return buf end
assert(loadstring(get('/lab/lab/common-v06.lua')..'\n'..[=[
local printf=ConPrintf
ConPrintf=function(msg,...) if not msg:match('minionTypes:') then printf(msg,...) end end
local jobs=json.decode(read('/out/jobs.json'))
local rows,errors,items={},{},{}
local function load(j)
 newBuild()
 loadBuildFromXML(read(j.path),j.id)
 if snap().effect~=j.main then select(j.main,1,1) end
 assert(snap().effect==j.main)
end
local function equip(raw,slot)
 local it=new('Item'):Item(raw)
 build.itemsTab:AddItem(it,true)
 build.itemsTab.slots[slot]:SetSelItemId(it.id)
 frame()
end
local function point(j,label,ok)
 local m=snap()
 assert(m.effect==j.main)
 local p=build.calcsTab.mainEnv.player
 local r={id=j.id,test=label,metrics=m,supportsApplied=ok,attributesAndSpiritOK=not not valid(m),
  flames=p.modDB:Sum('BASE',nil,'Multiplier:PurpleFlamesCount'),lowLife=p.modDB:Flag(nil,'Condition:LowLife'),
  weapons={p.itemList['Weapon 1'].base.name,p.itemList['Weapon 2'] and p.itemList['Weapon 2'].base.name or ''},
  belt=p.itemList.Belt and p.itemList.Belt.name or ''}
 rows[#rows+1]=r
 print(j.id,label,m.TotalDPS,m.PhysicalMaximumHitTaken,m.netNoLeech,r.attributesAndSpiritOK,r.flames);io.flush()
end
local function replace(j,old,new)
 local a,found={},false
 for _,s in ipairs(j.supports) do
  if s==old then a[#a+1]=new;found=true else a[#a+1]=s end
 end
 assert(found,old)
 local m,ok=setSupports(j.main,a);assert(ok,new)
 return ok
end
-- Observe the components via the same MAIN calculation as the cycle module.
local function action(n,a)
 local i,g=group(n)
 local src=g.gemList[1]
 local ef=g.displaySkillList[a].activeEffect.grantedEffect
 build.mainSocketGroup=i;g.mainActiveSkill=a
 src.statSet=src.statSet or {};src.statSet.index=1;src.statSet[ef.id]=1
 local calc=build.calcsTab.calcs
 wipeGlobalCache()
 local env=calc.initEnv(build,'MAIN')
 calc.perform(env)
 local o=env.player.output
 local sk=env.player.mainSkill
 assert(sk.activeEffect.grantedEffect.id==ef.id,n..' unexpected effect')
 local v={}
 for _,k in ipairs({'Speed','AverageDamage','TotalDPS','ManaCost','LifeCost','ManaPerSecondCost','ManaRegenRecovery','ManaUnreserved','Mana','Cooldown','Duration','HitChance','CritChance','DurationSecondary','ShockChance','ShockDuration','EnemyAilmentThreshold','PhysicalHitAverage','ChaosHitAverage','LightningHitAverage','SkillDuration','CastRate','Speed','ActiveSkillGemLevel','AreaOfEffectRadius','AreaOfEffectRadiusSecondary','DurationMod','ShockEffect','ManaLeechRateTotal','ShockChanceOnHit','ImpaleDPS','ImpaleChance','Time','TimeMaxSeals','AverageBurstDamage','AverageBurstHits','PhysicalEffectiveDPSMod','ChaosEffectiveDPSMod'}) do
  local x=o[k]; if type(x)=='number' and x==x and math.abs(x)<math.huge then v[k]=x end
 end
 for _,h in ipairs({'MainHand','OffHand'}) do
  local w=o[h]
  if w then
   for _,k in ipairs({'CastRate','AverageDamage','CritChance','HitChance','ShockChance','PhysicalHitAverage','ChaosHitAverage','LightningHitAverage','ShockDuration','HitSpeed','Time','DPSMultiplier','Speed','PhysicalEffectiveDPSMod','ChaosEffectiveDPSMod','PhysicalMin','PhysicalMax','ChaosMin','ChaosMax','ImpaleChance','ImpaleEffect','CritMultiplier'}) do
    local x=w[k]; if type(x)=='number' and x==x and math.abs(x)<math.huge then v[h..k]=x end
   end
  end
 end
 v.dual=sk.skillData.doubleHitsWhenDualWielding
 v.effect=sk.activeEffect.grantedEffect.name
 v.level=sk.activeEffect.level
 return v
end
local curves={}
local function components(j,tag)
 local n=j.main
 local r={boss={}}
 if n=='Shadow Assault' then
  local b=r.boss
  local n1=build.spec.allocNodes[5207] and 1 or 0
  local n2=build.spec.allocNodes[19206] and 1 or 0
  local n3=0
  for _,item in pairs(build.calcsTab.mainEnv.player.itemList) do
   for _,line in ipairs(item.explicitModLines or {}) do
    n3=n3+tonumber(line.line:match('(%d+) to Shade Limit') or 0)
   end
  end
  b.limit=3+n1+n2+n3
  b.strike=action(n,1);b.shade=action(n,2);action(n,1)
  local base={}
  local cresc=false
  for _,s in ipairs(j.supports) do if s=='Crescendo II' then cresc=true else base[#base+1]=s end end
  if cresc then
   local m,ok=setSupports(n,base)
   assert(ok,'Unsupported case without Crescendo')
   b.finalSpeed=action(n,1).Speed
   b.shadeSpeed=action(n,2).Speed
   setSupports(n,j.supports)
  end
 else
  r.boss.base=action(n,1)
  setConfig({conditionEnemyShocked=true,conditionShockEffect=20})
  r.shock={base=action(n,1)}
  setConfig({conditionEnemyShocked=false,conditionShockEffect=0})
 end
 curves[j.id..'-'..tag]=r
end
local function check(j)
 load(j);point(j,'base')
 if j.owner=='external' then
  local p=build.calcsTab.mainEnv.player
  if j.id=='D1' or j.id=='D4' then
   items[j.id]={}
   for _,slot in ipairs({'Belt','Weapon 1','Weapon 2'}) do items[j.id][slot]=p.itemList[slot]:BuildRaw() end
  end
  components(j,'matched')
  if p.itemList.Belt and p.itemList.Belt.name:match('Coward') then
   setConfig({conditionLowLife=true})
   point(j,'belt-low-life')
   components(j,'belt')
  end
  if j.main=='Shadow Assault' then
   setConfig({purpleFlameStacks=0})
   point(j,'no-flames')
   components(j,'no-flames')
   setConfig({purpleFlameStacks=10,multiplierWitheredStackCount=10})
   point(j,'ten-flames-ten-withered')
  end
  return
 end
 local sacrifice=j.id:find('01B') and 'Heft' or j.id:find('02A') and 'Brutality II' or 'Rapid Attacks II'
 if j.main=='Shadow Assault' then
  point(j,'crescendo',replace(j,sacrifice,'Crescendo II'))
  setSupports(j.main,j.supports)
  for _,id in ipairs({'D1','D4'}) do
   for _,slot in ipairs({'Weapon 1','Weapon 2'}) do equip(items[id][slot],slot) end
   point(j,'weapons-'..id)
  end
  load(j)
 end
 equip(assert(items.D1.Belt),'Belt')
 setConfig({conditionLowLife=true})
 point(j,'belt-alone')
 point(j,'belt-execute',replace(j,sacrifice,'Execute III'))
end
local wanted={'D1','D4','S1','MM-01B-practical90','MM-02A-practical90','MM-01B-ideal100','MM-02A-ideal100','MM-07B-practical90','MM-03B-practical90','MM-06B-practical90','D2','D3','D5','S2','S3','S4','S5','S12'}
for _,id in ipairs(wanted) do
 for _,j in ipairs(jobs) do
  if j.mode=='matched' and j.id==id then
   local ok,err=xpcall(function() check(j) end,debug.traceback)
   if not ok then errors[#errors+1]={id=id,message=err};print('ERR',id,err) end
   write('/out/extra.json',json.encode({results=rows,errors=errors,cycles=curves}))
  end
 end
end
if #errors>0 then os.exit(1) end
]=],'compare-extra'))()

