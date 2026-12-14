-- Matched PoB fixtures: dual sword vs 2H; Phantom weapon sweep; armour-only changes.
local json=require("dkjson");dofile("HeadlessWrapper.lua")
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local keys={"TotalDPS","AverageDamage","Speed","HitChance","CritChance","CritMultiplier","Mana","ManaUnreserved","ManaCost","ManaPerSecondCost","ManaLeechRateTotal","ManaRegenRecovery","Life","EnergyShield","TotalEHP","PhysicalMaximumHitTaken","FireMaximumHitTaken","ColdMaximumHitTaken","LightningMaximumHitTaken","ChaosMaximumHitTaken","Armour","Evasion","EvadeChance","FireResist","ColdResist","LightningResist","ChaosResist","Str","Dex","Int","ReqStr","ReqDex","ReqInt","ReqLevel","SpiritUnreserved"}
local function snapshot()
 local o=build.calcsTab.mainOutput;local r={}
 for _,k in ipairs(keys) do local x=o[k];if type(x)=="number" and x==x and math.abs(x)<math.huge then r[k]=x end end
 r.netMana=(r.ManaRegenRecovery or 0)+(r.ManaLeechRateTotal or 0)-(r.ManaPerSecondCost or 0)
 r.netNoLeech=(r.ManaRegenRecovery or 0)-(r.ManaPerSecondCost or 0)
 return r
end
local function group(name)
 for i,g in ipairs(build.skillsTab.socketGroupList) do if not g.source and g.gemList[1].nameSpec==name then return i,g end end
 error("missing "..name)
end
local function select(name,stat)
 local i,g=group(name);build.mainSocketGroup=i;g.mainActiveSkill=1
 local gem=g.gemList[1];gem.statSet=gem.statSet or {};gem.statSet.index=stat or 1
 gem.statSet[g.displaySkillList[1].activeEffect.grantedEffect.id]=stat or 1
 frame();return snapshot()
end
local function setup(path,id,dual)
 loadBuildFromXML(read(path),id);frame()
 if dual then
  for i=#build.skillsTab.socketGroupList,1,-1 do
   local g=build.skillsTab.socketGroupList[i]
   if not g.source and g.gemList[1].nameSpec=="Blade Plunge" then table.remove(build.skillsTab.socketGroupList,i) end
  end
 end
 local c=build.configTab;local input=c.configSets[c.activeConfigSetId].input
 input.enemyIsBoss="Pinnacle";input.enemyLevel=82;input.enemyDistance=20;input.conditionEnemyShocked=false;input.conditionLowMana=false
 c.varControls.enemyIsBoss:SelByValue("Pinnacle","val");c:BuildModList();frame()
end
local function equip(items)
 local warnings={}
 for _,it in ipairs(items) do
  local x=new("Item"):Item(it.raw);assert(x.base,it.base)
  for _,m in ipairs(x.explicitModLines) do if m.extra or not m.modList or #m.modList==0 then warnings[#warnings+1]={slot=it.slot,line=m.line,extra=m.extra} end end
  build.itemsTab:AddItem(x,true);assert(build.itemsTab.slots[it.slot],it.slot):SetSelItemId(x.id)
 end
 frame();return warnings
end
local attrs={{"Strength","Str","ReqStr"},{"Dexterity","Dex","ReqDex"},{"Intelligence","Int","ReqInt"}}
local function fix()
 local changes={}
 for attempt=1,80 do
  local o=snapshot();local target,donor,surplus
  for _,a in ipairs(attrs) do
   local delta=o[a[2]]-(o[a[3]] or 0)
   if delta<0 and not target then target=a end
   if delta>=5 and (not surplus or delta>surplus) then donor=a;surplus=delta end
  end
  if not target then return changes,true end
  if not donor then return changes,false end
  local choices={}
  for id,n in pairs(build.spec.allocNodes) do if n.isAttribute and (n.dn==donor[1] or n.name==donor[1]) then choices[#choices+1]=id end end
  table.sort(choices);if #choices==0 then return changes,false end
  local id=choices[1];build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,target[1])))
  build.spec:BuildAllDependsAndPaths();frame()
  changes[#changes+1]={id=id,from=donor[1],to=target[1]}
 end
 return changes,false
end
local function weapon(slot)
 local s=build.itemsTab.slots[slot];local it=s and build.itemsTab.items[s.selItemId]
 return it and {name=it.baseName,id=it.id,type=it.base.type,weaponData=it.weaponData and it.weaponData[1]} or nil
end
local cases=assert(json.decode(read("/out/gear-v04.json"))).cases
local results={};local picks={}
local function test(v,source,case,kind,dual)
 setup(source,v,dual)
 local main=kind=="dagger" and "Blade of Night" or "Charged Slash"
 local warnings=case and equip(case.items) or {}
 select(main);local changes,valid=fix()
 local normal=select(main);local alt=select(main,2);select(main)
 local ordinary,asc=build.spec:CountAllocNodes();assert(ordinary==110 and asc==8)
 local a,b=weapon("Weapon 1"),weapon("Weapon 2")
 if dual then assert(a and b and a.type=="One Hand Sword" and b.type=="One Hand Sword", "dual equip failed "..v) end
 local c=case and case.case or "baseline"
 local r={variant=v,case=c,tier=case and case.tier or "G2",kind=kind,valid=valid,warnings=warnings,changes=changes,normal=normal,alternate=alt,weapon1=a,weapon2=b}
 results[#results+1]=r
 print("COMPARE",v,c,valid,#warnings,normal.TotalDPS,normal.netMana,normal.PhysicalMaximumHitTaken,normal.TotalEHP,alt.TotalDPS)
 if valid and #warnings==0 then
  local safe=c:gsub(" ","-")
  local file="/out/V04-"..v.."-"..safe..".xml"
  write(file,assert(build:SaveDB(v.." "..c)));r.file=file:match("[^/]+$")
 end
 return r
end
local function source(id)return "/out/P3-"..id.."-G2.xml" end
for _,v in ipairs({{"MM-03A","MM-03B"},{"MM-06","MM-06B"}}) do
 local best
 for _,c in ipairs(cases) do if c.weapon=="dual" then
  local r=test(v[2],source(v[1]),c,"sword",true)
  if c.tier=="G2" and not c.case:find("G1weapon") and r.file and r.normal.netNoLeech>=0 and (not best or r.normal.TotalDPS>best.normal.TotalDPS) then best=r end
 end end
 assert(best);picks[v[2]]=best.file
end
local best
for _,c in ipairs(cases) do if c.weapon=="dagger" then
 local r=test("MM-02A",source("MM-02A"),c,"dagger",false)
 if r.file and (not best or r.normal.TotalDPS>best.normal.TotalDPS) then best=r end
end end
assert(best);picks["MM-02A"]=best.file
-- Keep original G2 for comparison and test same-tier armour replacement on each candidate.
for _,id in ipairs({"MM-01B","MM-02A","MM-03A","MM-03B","MM-06","MM-06B"}) do
 local kind=(id=="MM-01B" or id=="MM-02A") and "dagger" or "sword"
 local path=picks[id] and "/out/"..picks[id] or source(id)
 if not picks[id] then picks[id]=path:match("[^/]+$") end
 local b=test(id,path,nil,kind,false)
 for _,c in ipairs(cases) do if c.weapon=="defence" then test(id,path,c,kind,false) end end
end
write("/out/compare-v04.json",json.encode({engine="PoB v0.26.0",results=results,picks=picks},{indent=true}).."\n")
