-- Read-only observations. Call in pinned PoB's src, with repository at /lab and output at /out.
local function slurp(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local input=slurp('/lab/lab/common-v06.lua')
local body=[=[
local ids={'MM-07B','MM-03B','MM-06B','MM-01B','MM-02A'}
local tier=assert(os.getenv('CYCLE_TIER'))
local root='/lab/lab/results/'
local fname='/out/final-'..tier..'.json'
local rows={}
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
local keys={
 {'Charged Slash','base'},{'Charged Slash','spin',1,2},{'Charged Slash','projectile',1,3},
 {'Sand Scour','sand'},{'Earthrend','earth'},{'Earthrend','earthReady',1,2},{'Earthrend','eruption',2},{'Earthrend','zap',2,2},
 {'Blade Conduit','conduit'},{'Herald of Thunder','herald',1,2},{'Rending Dash','dash'},{'Temporal Rift','rift'},{'Convalescence','heal',2},
 {'Shadow Assault','strike'},{'Shadow Assault','shade',2},{'Shroud','shroud'},{'Blade of Night','night'},{'Blade of Night','nightA',1,2},{'Blade of Night','grasp',2},
 {'Ethereal Knives','knives'},{'Ethereal Knives','knivesA',1,2},{'Eclipse','eclipse'},{'Despair','curse'}
}
if tier=='solo' then
 for _,suite in ipairs({'strongAura','tradeAura','lowAura','lightAura','great','curse','budget18','better18'}) do
  for _,id in ipairs(ids) do
   local src=root..'v1.4/solo/'..id..'-'..suite..'.xml'
   local f=io.open(src)
   if f then
    local xml=f:read('*a');f:close()
    loadBuildFromXML(xml,id)
    frame()
    rows[suite]=rows[suite] or {}
    local r={}
    if dagger(id) then
     r.boss={strike=metric('Shadow Assault'),shade=metric('Shadow Assault',2),limit=5}
    else
     r.boss={base=metric('Charged Slash')}
     setConfig({conditionEnemyShocked=true,conditionShockEffect=20})
     r.shock={base=metric('Charged Slash')}
    end
    if suite~='great' then
     for _,name in ipairs({'Blasphemy',dagger(id) and 'Despair' or (suite=='curse' and 'Elemental Weakness' or 'Enfeeble')}) do
      assert(xml:match('level="18" nameSpec="'..name..'"'),name..' in '..src)
     end
    end
    rows[suite][id]=r
    print(suite,id,(r.boss.strike or r.boss.base).TotalDPS)
    write('/out/solo.json',json.encode(rows))
   end
  end
 end
 return
end
if tier=='delays' then
 for _,profile in ipairs({'manual','manual-final'}) do
  rows[profile]={}
  for _,id in ipairs({'MM-01B','MM-02A'}) do
   local src=profile=='manual' and (root..'v1.3/profiles/'..id..'-practical90-manual.xml') or ('/out/'..id..'-manual.xml')
   loadBuildFromXML(read(src),id)
   frame()
   select('Despair')
   local o=build.calcsTab.mainOutput
   rows[profile][id]={base=o.CurseDelayBase,delay=o.CurseDelay,duration=o.Duration,rate=o.CastRate}
  end
 end
 write('/out/delays.json',json.encode(rows))
 return
end
if tier=='focus' then
 for _,id in ipairs({'MM-01B','MM-02A'}) do
  loadBuildFromXML(read(root..'v1.4/auto/'..id..'-practical90-aura.xml'),id)
  frame()
  local function trial(label,sup)
   local m,ok=setSupports('Shadow Assault',sup)
   local a=metric('Shadow Assault')
   local b=metric('Shadow Assault',2)
   rows[label]=rows[label] or {}
   rows[label][id]={boss={strike=a,shade=b},supports=sup,valid=ok and valid(m)}
   print(id,label,a.TotalDPS,b.AverageDamage,m.netNoLeech,ok,valid(m))
  end
  local s={'Brutality II','Chaos Attunement','Close Combat II','Crescendo II','Rapid Attacks II'}
  if id=='MM-02A' then s[1]='Efficiency II' end
  for _,j in ipairs({1,2,3,5}) do
   local y={unpack(s)}
   y[j]='Concentrated Area'
   trial('focus'..j..'-repeat',y)
   table.remove(y,4)
   trial('focus'..j,y)
  end
  write('/out/focus.json',json.encode(rows))
 end
 return
end
if tier=='extended' or tier=='light' or tier=='finals' then
 local tests={extended={'crown','cheap','upgrade','aura14'},light={'light'},finals={'manual-final','aura-final','simple-final'}}
 for _,suite in ipairs(tests[tier]) do
  for _,id in ipairs({'MM-01B','MM-02A'}) do
   if (suite~='crown' and suite~='light') or id=='MM-01B' then
    local source=root..'v1.4/'
    if suite=='crown' then source=source..'solo/'..id..'-crownLight.xml'
    elseif suite=='light' then source=source..'solo/'..id..'-lightAura.xml'
    elseif suite=='aura14' then source=source..'auto/'..id..'-practical90-aura.xml'
    elseif suite:find('final') then source='/out/'..id..'-'..suite:match('^(%w+)')..'.xml'
    else source=source..'gear/'..suite..'/'..id..'-90.xml' end
    loadBuildFromXML(read(source),id)
    frame()
    local function record(k)
     local r={strike=metric('Shadow Assault'),shade=metric('Shadow Assault',2)}
     if k:find('final') then
      for _,action in ipairs(keys) do
       local _,g=group(action[1])
       if g and g.enabled~=false and not r[action[2]] then
        r[action[2]]=metric(action[1],action[3],action[4])
       end
      end
     end
     rows[k]=rows[k] or {}
     rows[k][id]={boss=r}
     print(k,id,r.strike.TotalDPS)
    end
    record(suite)
    if suite=='light' or suite=='crown' or suite=='cheap' or suite=='upgrade' then
     local supports={'Crescendo II','Chaos Attunement','Close Combat II',id=='MM-01B' and 'Rapid Attacks II' or 'Efficiency II'}
     local m,ok=setSupports('Shadow Assault',supports)
     assert(ok and valid(m))
     record(suite..'-repeat')
    end
    for k,v in pairs(rows) do write('/out/final-'..k..'.json',json.encode(v)) end
   end
  end
 end
 return
end
for _,id in ipairs(ids) do
 local dag=dagger(id)
 if tier=="original" or tier=="medium" or dag then
 local p=root..'v1.2/profiles/'..id..'-practical90.xml'
 if tier=='medium' or tier=='middle-repeat' then p=root..'v1.4/gear/'..id..'-90.xml' end
 if tier=='manual' then p=root..'v1.3/profiles/'..id..'-practical90-manual.xml' end
 if tier=='aura' then p=root..'v1.3/profiles/'..id..'-practical90-auto.xml' end
 local xml=read(p)
 local modes={{'boss',{}},{'map',{enemyIsBoss='None'}}}
 if dag then
  modes[#modes+1]={'ambush',{conditionInStealth=true}}
 else
  modes[#modes+1]={'shock',{conditionEnemyShocked=true,conditionShockEffect=20}}
  modes[#modes+1]={'blades',{multiplierBuriedBladesInPresence=3}}
 end
 local repeatGem=tier=='repeat' or tier=='middle-repeat'
 if repeatGem then modes={{'boss',{}}} end
 local r={};rows[id]=r
 for _,mode in ipairs(modes) do
  loadBuildFromXML(xml,id)
  local name=mode[1];r[name]={}
  if name~='boss' then setConfig(mode[2]) else frame() end
  if repeatGem then
   local supports={'Brutality II','Chaos Attunement','Close Combat II','Crescendo II','Rapid Attacks II'}
   if id=='MM-02A' then supports[1]='Efficiency II' end
   if tier=='middle-repeat' then table.remove(supports,1) end
   local m,ok=setSupports('Shadow Assault',supports)
   assert(ok,'bad supports')
   r.supports=supports
   r.resources={str=m.Str,reqStr=m.ReqStr,dex=m.Dex,reqDex=m.ReqDex,int=m.Int,reqInt=m.ReqInt,spirit=m.SpiritUnreserved}
  end
  for _,k in ipairs(keys) do
   local n=k[1];local _,g=group(n)
   if g and g.enabled~=false and (name~='blades' or k[2]=='base') then
    r[name][k[2]]=metric(n,k[3] or 1,k[4] or 1)
   end
  end
  local x=r[name][dag and 'strike' or 'base']
  print(tier,id,name,x.TotalDPS)
 end
 write(fname,json.encode(rows))
 end
end
]=]
assert(loadstring(input..'\n'..body))()
