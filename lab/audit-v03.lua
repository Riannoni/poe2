-- Re-open exported P3 fixtures, pin encounter and collect native actions.
local json=require("dkjson");dofile("HeadlessWrapper.lua")
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local keys={"TotalDPS","AverageDamage","AverageHit","Speed","HitSpeed","HitChance","CritChance","Mana","ManaUnreserved","ManaCost","ManaPerSecondCost","ManaLeechRateTotal","ManaRegenRecovery","Life","LifeCost","LifePerSecondCost","LifeRegenRecovery","EnergyShield","TotalEHP","PhysicalMaximumHitTaken","FireMaximumHitTaken","ColdMaximumHitTaken","LightningMaximumHitTaken","ChaosMaximumHitTaken","Armour","Evasion","EvadeChance","FireResist","ColdResist","LightningResist","ChaosResist","Str","Dex","Int","ReqStr","ReqDex","ReqInt","ReqLevel","Spirit","SpiritUnreserved","Cooldown","Duration","ShockEffect"}
local function snapshot()
 local o=build.calcsTab.mainOutput;local r={}
 for _,k in ipairs(keys) do local x=o[k];if type(x)=="number" and x==x and math.abs(x)<math.huge then r[k]=x end end
 local a=build.calcsTab.mainEnv.player.mainSkill
 r.effect=a and a.activeEffect.grantedEffect.name
 r.statLabel=a and a.activeEffect.statSet and a.activeEffect.statSet.label
 r.netMana=(r.ManaRegenRecovery or 0)+(r.ManaLeechRateTotal or 0)-(r.ManaPerSecondCost or 0)
 return r
end
local function select(i,j,s)
 local g=build.skillsTab.socketGroupList[i];build.mainSocketGroup=i;g.mainActiveSkill=j
 local gem=g.gemList[1];gem.statSet=gem.statSet or {};gem.statSet.index=s
 local a=g.displaySkillList[j];gem.statSet[a.activeEffect.grantedEffect.id]=s
 frame();return snapshot()
end
local function configure()
 local c=build.configTab
 local input=c.configSets[c.activeConfigSetId].input
 input.enemyIsBoss="Pinnacle";input.enemyLevel=82;input.enemyDistance=20
 input.conditionEnemyShocked=false;input.conditionLowMana=false;input.conditionInStealth=false
 c.varControls.enemyIsBoss:SelByValue("Pinnacle","val")
 c:BuildModList();frame()
 assert(input.enemyIsBoss=="Pinnacle" and input.enemyLevel==82)
 return input
end
local tier=os.getenv("LAB_GEAR_TIER")
local report={engine="PoB v0.26.0",profile="P3",gearTier=tier or "v0.2",variants={}}
for _,id in ipairs({"MM-01B","MM-02A","MM-03A","MM-06"}) do
 local path=tier and ("/out/P3-"..id.."-"..tier..".xml") or ("/lab/pob/P3-"..id.."-tuned.xml")
 loadBuildFromXML(read(path),id);frame()
 local original=snapshot();local input=configure()
 local main=build.mainSocketGroup
 local r={id=id,reloaded=original,pinned=select(main,1,1),actions={},states={}}
 local ordinary,asc=build.spec:CountAllocNodes()
 assert(ordinary==110 and asc==8, "wrong nodes "..id)
 for i,g in ipairs(build.skillsTab.socketGroupList) do
  if not g.source then
   local name=g.gemList[1].nameSpec
   for j,a in ipairs(g.displaySkillList or {}) do
    local ge=a.activeEffect.grantedEffect
    local n=ge.statSets and #ge.statSets or 1
    for s=1,math.max(1,n) do
     local x=select(i,j,s);x.group=name;x.effectIndex=j;x.statIndex=s;x.requestedLabel=ge.statSets and ge.statSets[s] and ge.statSets[s].label
     r.actions[#r.actions+1]=x
    end
   end
  end
 end
 for _,state in ipairs({{"lowMana","conditionLowMana",true},{"stealth","conditionInStealth",true},{"pointBlank","enemyDistance",0},{"shocked15","conditionEnemyShocked",true}}) do
  local old=input[state[2]];input[state[2]]=state[3]
  if state[1]=="shocked15" then input.conditionShockEffect=15 end
  build.configTab:BuildModList();r.states[state[1]]=select(main,1,1)
  input[state[2]]=old;input.conditionShockEffect=nil;build.configTab:BuildModList()
 end
 select(main,1,1)
 -- Explicit config saved to independent copy; original v0.2 kept intact.
 if not tier then write("/out/P3-"..id.."-pinned.xml",assert(build:SaveDB(id.." pinned"))) end
 report.variants[#report.variants+1]=r
 print("AUDIT_OK",id,original.TotalDPS,r.pinned.TotalDPS,r.pinned.netMana,#r.actions)
end
write("/out/audit-v03"..(tier and "-"..tier or "")..".json",json.encode(report,{indent=true}).."\n")
