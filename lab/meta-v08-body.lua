-- Actual public 1.0 exports, no guessed gear or trees. Preserve original XML.
local external={
 {id="META-LICH-84",main="Essence Drain",stat=2,skills={"Essence Drain","Contagion","Dark Effigy"}},
 {id="META-INF-83",main="Essence Drain",stat=2,skills={"Essence Drain","Contagion","Dark Effigy","Soulrend"}},
 {id="META-STORM-REAL",main="Spark",stat=1,skills={"Spark","Orb of Storms","Firestorm","Frost Bomb","Cast on Elemental Ailment"}},
 {id="META-CHRONO-REAL",main="Ice Nova",stat=1,skills={"Ice Nova","Snap","Frost Bomb","Frost Wall","Orb of Storms","Cast on Elemental Ailment"}}
}
local function fullsnap()
 local m=snap()
 local o=build.calcsTab.mainOutput
 for k,x in pairs(o) do
  if type(k)=="string" and type(x)=="number" and x==x and math.abs(x)<math.huge then m[k]=x end
 end
 local a=build.calcsTab.mainEnv.player.mainSkill
 m.statLabel=a and a.activeEffect.statSet and a.activeEffect.statSet.label
 return m
end
local function readSkill(i,j,s)
 local g=assert(build.skillsTab.socketGroupList[i])
 build.mainSocketGroup=i;g.mainActiveSkill=j
 local gem=g.gemList[1];gem.statSet=gem.statSet or {};gem.statSet.index=s
 frame()
 local a=assert(g.displaySkillList and g.displaySkillList[j])
 gem.statSet[a.activeEffect.grantedEffect.id]=s;frame()
 return fullsnap()
end
local function readGroups(v)
 local results={}
 for i,g in ipairs(build.skillsTab.socketGroupList) do
  local gem=g.gemList[1]
  if gem and g.enabled~=false then
   local wanted=false
   for _,n in ipairs(v.skills) do if gem.nameSpec==n then wanted=true end end
   if wanted then
    for j,a in ipairs(g.displaySkillList or {}) do
     local ge=a.activeEffect.grantedEffect
     for s=1,math.max(1,#(ge.statSets or {})) do
      local label=ge.statSets and ge.statSets[s] and ge.statSets[s].label or ge.name
      local ok,r=pcall(readSkill,i,j,s)
      results[#results+1]={group=gem.nameSpec,effect=ge.name,groupIndex=i,effectIndex=j,statIndex=s,label=label,metrics=ok and r or nil,error=not ok and tostring(r) or nil}
     end
    end
   end
  end
 end
 return results
end
local function loadOriginal(v)
 loadBuildFromXML(read("/out/"..v.id..".xml"),v.id);frame()
 assert(build.spec.curAscendClassName==({["META-LICH-84"]="Lich",["META-INF-83"]="Infernalist",["META-STORM-REAL"]="Stormweaver",["META-CHRONO-REAL"]="Chronomancer"})[v.id], "asc mismatch")
end
local function uniform(v,boss)
 loadOriginal(v)
 local c,input=config()
 -- Do not count forced flags imported from poe.ninja. Reset them explicitly.
 for k,x in pairs(input) do
  if k:match("^condition") or k:match("^buff") then if type(x)=="boolean" then input[k]=false elseif type(x)=="number" then input[k]=0 end
  elseif k:match("^multiplier") and type(x)=="number" then input[k]=0 end
 end
 -- Public character export disables some quest rewards; retain original in separate state.
 -- Normalize using default completed campaign stat rewards; optional choices unspecified.
 for _,q in ipairs(data.questRewards) do
  if q.useConfig~=false and q.Stat then input["quest"..q.Description..q.Area..q.Info]=true end
 end
 input.resistancePenalty=-60
 if c.varControls.resistancePenalty then c.varControls.resistancePenalty:SelByValue(-60,"val") end
 local set=c.configSets[c.activeConfigSetId];set.customModsList={{title="Default",enabled=true,text=""}}
 input.customMods=nil
 for _,g in ipairs(build.skillsTab.socketGroupList) do
  local n=g.gemList[1] and g.gemList[1].nameSpec
  if n=="Despair" or n=="Elemental Weakness" or n=="Mana Tempest" or n=="Sigil of Power" or n=="Consecrate" then g.enabled=false;build.skillsTab:ProcessSocketGroup(g) end
 end
 setConfig({enemyIsBoss=boss or "Pinnacle",enemyLevel=82,enemyDistance=20,conditionEnemyShocked=false,conditionShockEffect=0,conditionEnemyBlinded=false,conditionInStealth=false,conditionLowMana=false,parryActive=false,conditionEnemyCursed=false,conditionKilledRecently=false,windDancerStacks=0,multiplierWitheredStackCount=0,inDemonForm=false,demonFormStacks=0})
end
local function choose(v)
 local i,g=group(v.main);assert(g,"missing main "..v.main)
 return readSkill(i,1,v.stat)
end
local report,errors={},{}
for _,v in ipairs(external) do
 local ok,r=xpcall(function()
  loadOriginal(v)
  local original=choose(v);local originalActions=readGroups(v)
  local info={id=v.id,level=build.characterLevel,asc=build.spec.curAscendClassName,points=count(),original=original,originalActions=originalActions}
  uniform(v);info.baseline=choose(v);info.baselineActions=readGroups(v)
  uniform(v,"None");info.map=choose(v);info.mapActions=readGroups(v)
  uniform(v,"Uber");setConfig({enemyLevel=84});info.uber=choose(v);info.uberActions=readGroups(v)
  uniform(v)
  -- Lua string.find returns numeric truthy; choose explicit curse name.
  local curseName=(v.id:find("LICH") or v.id:find("INF")) and "Despair" or "Elemental Weakness"
  local _,cg=group(curseName)
  if cg then cg.enabled=true;build.skillsTab:ProcessSocketGroup(cg);frame() end
  info.curse=choose(v);info.curseActions=readGroups(v)
  if v.id:find("LICH") or v.id:find("INF") then
   setConfig({multiplierWitheredStackCount=10});info.wither=choose(v);info.witherActions=readGroups(v)
   if v.id:find("INF") then
    setConfig({inDemonForm=true,demonFormStacks=10});info.demon10=choose(v);info.demonActions=readGroups(v)
   end
  else
   setConfig({conditionEnemyShocked=true,conditionShockEffect=15});info.shock15=choose(v);info.shockActions=readGroups(v)
  end
  uniform(v);local m=choose(v);info.valid=valid(m)
  local filename=v.id.."-standard.xml"
  write("/out/"..filename,assert(build:SaveDB(v.id.." baseline")))
  info.file=filename
  print("META08",v.id,info.level,info.points.ordinary,info.points.asc,info.valid,m.TotalDPS,m.TotalDot,m.CombinedDPS,m.TotalEHP,m.PhysicalMaximumHitTaken,m.ManaRegenRecovery,m.ManaPerSecondCost,m.SpiritUnreserved)
  return info
 end,debug.traceback)
 if ok then report[#report+1]=r else errors[#errors+1]={id=v.id,error=tostring(r)};print("META08_ERROR",v.id,r) end
end
write("/out/meta-native-v08.json",json.encode({results=report,errors=errors},{indent=true}).."\n")
print("META08_DONE",#report,#errors)
