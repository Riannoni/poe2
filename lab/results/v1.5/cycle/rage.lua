-- Read-only observations. Call in pinned PoB's src, with repository at /lab and output at /out.
local function slurp(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local input=slurp('/lab/lab/common-v06.lua')
local body=[=[
local root='/lab/lab/results/'
local fname='/out/rage.json'
local rows={}
local oldprint=print;print=function(s,...) if tostring(s):find('^TRIAL') then oldprint(s,...) end end
local function metric(n,a,s)
 local i,g=group(n)
 local src=g.gemList[1]
 a=a or 1;s=s or 1
 local ef=g.displaySkillList[a].activeEffect.grantedEffect
 build.mainSocketGroup=i;g.mainActiveSkill=a
 src.statSet=src.statSet or {};src.statSet.index=s;src.statSet[ef.id]=s
 local calc=build.calcsTab.calcs
 wipeGlobalCache()
 local env=calc.initEnv(build,'MAIN')
 calc.perform(env)
 local o=env.player.output
 local sk=env.player.mainSkill
 assert(sk.activeEffect.grantedEffect.id==ef.id,n..' unexpected effect')
 local v={}
 for _,k in ipairs({'Speed','AverageDamage','TotalDPS','ManaCost','ManaPerSecondCost','ManaRegenRecovery','ManaUnreserved','Mana','Cooldown','Duration','HitChance','CritChance','DurationSecondary','ShockChance','ShockDuration','EnemyAilmentThreshold','PhysicalHitAverage','ChaosHitAverage','LightningHitAverage','SkillDuration','CastRate','Speed','ActiveSkillGemLevel','AreaOfEffectRadius','AreaOfEffectRadiusSecondary','DurationMod','ShockEffect','ManaCost','ManaLeechRateTotal','ShockChanceOnHit','ImpaleDPS','ImpaleChance','Time','TimeMaxSeals','AverageBurstDamage','AverageBurstHits','PhysicalEffectiveDPSMod','ChaosEffectiveDPSMod'}) do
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
local resource=dofile('/lab/lab/dagger-resource-v12.lua')
local actions15={{'Shadow Assault','strike'},{'Shadow Assault','shade',2},{'Shroud','shroud'},{'Blade of Night','night'},
 {'Ethereal Knives','knivesA',1,2},{'Eclipse','eclipse'},{'Temporal Rift','rift'},{'Convalescence','heal',2}}
local rapid='Rapid Attacks II'
local repeatGem='Crescendo II'
for _,spec in ipairs({{'MM-01B','pair'},{'MM-02A','pair'},{'MM-01B','focus'},{'MM-02A','focus'}}) do
 local id,style=unpack(spec)
 local p=root..'v1.4/gear/entry/'..id..'-90.xml'
 if style=='focus' then p=id=='MM-01B' and root..'v1.4/solo/MM-01B-better18.xml' or '/out/MM-02A-focus.xml' end
 local tag=id..'-'..style
 newBuild();loadBuildFromXML(read(p),tag);frame()
 local costs=resource(build,select,group,id)
 local original=select('Shadow Assault')
 local _,g=group('Shadow Assault')
 assert(g.gemList[1].level==18 and #g.gemList==5)
 local base={};for i=2,5 do base[i-1]=g.gemList[i].nameSpec end
 local panel={}
 for _,k in ipairs(actions15) do
  local _,ag=group(k[1])
  if ag and ag.enabled~=false then panel[k[2]]=metric(k[1],k[3],k[4]) end
 end
 local set={id=id,style=style,metrics=original,panel=panel,costs=costs,trials={}}
 local b=base[1];local c=base[2];local d=base[3];local e=base[4]
 local rage='Rage III'
 for _,option in ipairs({{'r1',{rage,c,d,e}},{'r4',{b,c,d,rage}},{'both',{rage,c,d,repeatGem}}}) do
  local m,ok=setSupports('Shadow Assault',option[2])
  local c,v=config()
  local samples={}
  local trial={samples=samples,supports=option[2],valid=ok and valid(m),net=m.netNoLeech-costs.addedUtilityCostPerSecond}
  for _,n in ipairs({0,5,10,15,20,25,30}) do
   v.multiplierRage=n>0 and n or nil
   c:BuildModList()
   local a=metric('Shadow Assault')
   local z=metric('Shadow Assault',2)
   samples[#samples+1]={n=n,strike=a,shade=z}
  end
  v.multiplierRage=nil;c:BuildModList()
  set.trials[option[1]]=trial
  print('TRIAL',tag,option[1],samples[1].strike.TotalDPS,samples[7].strike.TotalDPS,trial.net,trial.valid)
 end
 rows[tag]=set.trials
 write(fname,json.encode(rows))
end
]=]
assert(loadstring(input..'\n'..body))()
