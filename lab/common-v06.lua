local json=require("dkjson");dofile("HeadlessWrapper.lua")
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local ids={"MM-01B","MM-02A","MM-03A","MM-03B","MM-06B","MM-07A","MM-07B"}
local function include(id)
 local f=os.getenv("LAB_VARIANTS") or "";return f=="" or (","..f..","):find(","..id..",",1,true)
end
local function path(id) return "/lab/pob/v0."..(id:find("MM%-07") and "5" or "4").."/"..id..".xml" end
local function dagger(id)return id=="MM-01B" or id=="MM-02A" end
local function mainName(id)return dagger(id) and "Blade of Night" or "Charged Slash" end
local function group(name)
 for i,g in ipairs(build.skillsTab.socketGroupList) do if g.gemList[1] and g.gemList[1].nameSpec==name then return i,g end end
end
local function config()
 local c=build.configTab;return c,c.configSets[c.activeConfigSetId].input
end
local function setConfig(changes)
 local c,input=config()
 for k,v in pairs(changes) do
  input[k]=v
  if k=="enemyIsBoss" or k=="enemyDamageType" then c.varControls[k]:SelByValue(v,"val") end
 end
 c:BuildModList();frame()
end
local function setup(id)
 loadBuildFromXML(read(path(id)),id);frame()
end
local function disableCurses()
 for _,g in ipairs(build.skillsTab.socketGroupList) do
  if g.gemList[1] and (g.gemList[1].nameSpec=="Despair" or g.gemList[1].nameSpec=="Enfeeble" or g.gemList[1].nameSpec=="Elemental Weakness") then g.enabled=false;build.skillsTab:ProcessSocketGroup(g) end
 end
 frame()
end
local function standard(id)
 setup(id);disableCurses()
 setConfig({enemyIsBoss="Pinnacle",enemyLevel=82,enemyDistance=20,conditionEnemyShocked=false,conditionShockEffect=0,conditionLowMana=false,conditionInStealth=false,conditionEnemyBlinded=false,conditionEnemyCursed=false,parryActive=false,conditionEnemyHeavyStunned=false,conditionKilledRecently=false,windDancerStacks=0})
end
local keys={"TotalDPS","CombinedDPS","AverageDamage","AverageHit","AverageBurstDamage","AverageBurstHits","Speed","HitSpeed","HitChance","CritChance","CritMultiplier","Mana","ManaUnreserved","ManaCost","ManaPerSecondCost","ManaLeechRateTotal","ManaRegenRecovery","Life","LifeUnreserved","LifeCost","LifePerSecondCost","LifeRegenRecovery","LifeLeechRateTotal","EnergyShield","EnergyShieldRecharge","EnergyShieldRechargeDelay","EnergyShieldRegenRecovery","TotalEHP","PhysicalMaximumHitTaken","FireMaximumHitTaken","ColdMaximumHitTaken","LightningMaximumHitTaken","ChaosMaximumHitTaken","Armour","Evasion","EvadeChance","ConfiguredEvadeChance","DeflectChance","DeflectEffect","BlockChance","EffectiveMovementSpeedMod","FireResist","ColdResist","LightningResist","ChaosResist","FireResistTotal","ColdResistTotal","LightningResistTotal","ChaosResistTotal","Str","Dex","Int","ReqStr","ReqDex","ReqInt","ReqLevel","Spirit","SpiritUnreserved","Cooldown","Duration","DurationMod","AreaOfEffectRadius","ShockEffect","ShockChance","EnemyAilmentThreshold","AilmentThreshold","StunThreshold","PhysicalTakenHitMult","FireTakenHitMult","ColdTakenHitMult","LightningTakenHitMult","ChaosTakenHitMult","PhysicalTakenDotMult","FireTakenDotMult","ColdTakenDotMult","LightningTakenDotMult","ChaosTakenDotMult","PhysicalTakenHit","FireTakenHit","ColdTakenHit","LightningTakenHit","ChaosTakenHit","PhysicalTotalHitPool","FireTotalHitPool","ColdTotalHitPool","LightningTotalHitPool","ChaosTotalHitPool","PhysicalEnemyDamage","FireEnemyDamage","ColdEnemyDamage","LightningEnemyDamage","ChaosEnemyDamage","ConfiguredNotHitChance","PhysicalBaseTakenHitMult","FireBaseTakenHitMult","ColdBaseTakenHitMult","LightningBaseTakenHitMult","ChaosBaseTakenHitMult","TotalNumberOfHits","TotalNumberOfHitsToDie","TotalDamageTaken","TimeToDie","LifeRecoveryRateMod","EnergyShieldRecoveryRateMod","PhysicalEffectiveAppliedArmour","ArmourDefense","ShockDuration","BleedDPS","PoisonDPS","IgniteDPS","TotalDot","ActionSpeedMod","PhysicalHitAverage","FireHitAverage","ColdHitAverage","LightningHitAverage","ChaosHitAverage"}
local function snap()
 local o=build.calcsTab.mainOutput;local r={}
 for _,k in ipairs(keys) do local x=o[k];if type(x)=="number" and x==x and math.abs(x)<math.huge then r[k]=x end end
 for k,x in pairs(o) do
  if type(k)=="string" and type(x)=="number" and x==x and math.abs(x)<math.huge and (k:find("Ghost") or k:find("Shade") or k:find("Darkness") or k:find("Glory") or k:find("Recoup") or k:find("Delayed") or k:find("DelayedDamage") or k:find("Cooldown") or k:find("EnemyResist") or k:find("DamageTaken") or k:find("Phased") or k:find("Reservation")) then r[k]=x end
 end
 local a=build.calcsTab.mainEnv.player.mainSkill
 r.effect=a and a.activeEffect.grantedEffect.name
 r.netNoLeech=(r.ManaRegenRecovery or 0)-(r.ManaPerSecondCost or 0)
 return r
end
local function select(name,j,s)
 local i,g=group(name);assert(g,"missing "..name);j=j or 1;s=s or 1
 build.mainSocketGroup=i;g.mainActiveSkill=j
 local gem=g.gemList[1];gem.statSet=gem.statSet or {};gem.statSet.index=s
 frame()
 local a=assert(g.displaySkillList and g.displaySkillList[j],name.." effect "..j)
 gem.statSet[a.activeEffect.grantedEffect.id]=s;frame()
 return snap()
end
local function valid(m)
 -- Preliminary snapshot gate only. Native mainOutput has no aggregate ReqLevel;
 -- its historical zero fallback below does NOT validate gem/item level requirements.
 -- Do not inspect mutable build state here: callers also pass earlier snapshots.
 -- Every final XML must pass reimport-audit-v11 + validate-reimport-audit-v11.py,
 -- which inspect actual gem/item requirements in the freshly loaded build.
 return m.Str and m.Str>=(m.ReqStr or 0) and m.Dex>=(m.ReqDex or 0) and m.Int>=(m.ReqInt or 0) and (m.SpiritUnreserved or -1)>=0 and (m.ReqLevel or 0)<=build.characterLevel
end
local function count()
 local a,b=build.spec:CountAllocNodes();return {ordinary=a,asc=b}
end
local function addSkill(n,l)
 local i,g=group(n)
 if g then g.enabled=true;build.skillsTab:ProcessSocketGroup(g);frame();return end
 build.skillsTab:PasteSocketGroup(n.." "..l.."/0  1")
 frame()
 local idx,g=group(n);assert(g and g.gemList[1].gemData,n)
end
local function setSupports(name,sups)
 local idx,g=group(name);local active=g.gemList[1];g.gemList={active}
 for _,s in ipairs(sups) do g.gemList[#g.gemList+1]={nameSpec=s,level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true} end
 build.skillsTab:ProcessSocketGroup(g)
 local m=select(name);local actual={}
 for _,e in ipairs(build.calcsTab.mainEnv.player.mainSkill.effectList or {}) do if e.grantedEffect.support then actual[e.grantedEffect.name]=true end end
 for _,s in ipairs(sups) do if not actual[s] then return m,false end end
 return m,true
end
local function actions()
 local groups={}
 for i,g in ipairs(build.skillsTab.socketGroupList) do
  if g.gemList[1] and g.enabled~=false then
   local effs={}
   for j,a in ipairs(g.displaySkillList or {}) do
    local ge=a.activeEffect.grantedEffect
    local labels={}
    for s,st in ipairs(ge.statSets or {}) do labels[#labels+1]=st.label or ge.name end
    if #labels==0 then labels={ge.name} end
    effs[#effs+1]={index=j,name=ge.name,labels=labels}
   end
   local sups={};for k=2,#g.gemList do sups[#sups+1]=g.gemList[k].nameSpec end
   groups[#groups+1]={name=g.gemList[1].nameSpec,source=g.source,gemLevel=g.gemList[1].level,supports=sups,effects=effs}
  end
 end
 local out={}
 for _,g in ipairs(groups) do
  for _,a in ipairs(g.effects) do
   for s,label in ipairs(a.labels) do
    local ok,m=pcall(select,g.name,a.index,s)
    out[#out+1]={group=g.name,source=g.source,gemLevel=g.gemLevel,supports=g.supports,effect=a.name,effectIndex=a.index,statIndex=s,label=label,metrics=ok and m or nil,error=not ok and tostring(m) or nil}
   end
  end
 end
 return out
end
