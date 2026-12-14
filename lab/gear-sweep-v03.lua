-- Load each tuned build and replace gear using generated tier fixtures.
local json=require("dkjson");dofile("HeadlessWrapper.lua")
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local keys={"TotalDPS","AverageDamage","Speed","HitChance","CritChance","Mana","ManaUnreserved","ManaCost","ManaPerSecondCost","ManaLeechRateTotal","ManaRegenRecovery","Life","EnergyShield","TotalEHP","PhysicalMaximumHitTaken","FireMaximumHitTaken","ColdMaximumHitTaken","LightningMaximumHitTaken","ChaosMaximumHitTaken","Armour","Evasion","EvadeChance","FireResist","ColdResist","LightningResist","ChaosResist","Str","Dex","Int","ReqStr","ReqDex","ReqInt","ReqLevel","SpiritUnreserved"}
local function snapshot()
 local o=build.calcsTab.mainOutput;local r={}
 for _,k in ipairs(keys) do local x=o[k];if type(x)=="number" and x==x and math.abs(x)<math.huge then r[k]=x end end
 r.netMana=(r.ManaRegenRecovery or 0)+(r.ManaLeechRateTotal or 0)-(r.ManaPerSecondCost or 0)
 return r
end
local profiles=assert(json.decode(read("/out/gear-v03.json"))).profiles
local variants={{"MM-01B","dagger"},{"MM-02A","dagger"},{"MM-03A","sword"},{"MM-06","sword"}}
local report={engine="PoB v0.26.0",notes="G1/G2/G3 are affix-tier cases, not market prices.",results={}}
local function gear(profile)
 local warnings={}
 for _,it in ipairs(profile.items) do
  local x=new("Item"):Item(it.raw);assert(x.base,"base "..it.base)
  for _,m in ipairs(x.explicitModLines) do if m.extra or not m.modList or #m.modList==0 then warnings[#warnings+1]={slot=it.slot,line=m.line,extra=m.extra} end end
  build.itemsTab:AddItem(x,true)
  local slot=assert(build.itemsTab.slots[it.slot],it.slot)
  slot:SetSelItemId(x.id)
 end
 return warnings
end
local attrs={{"Strength","Str","ReqStr"},{"Dexterity","Dex","ReqDex"},{"Intelligence","Int","ReqInt"}}
local function fixAttributes()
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
  table.sort(choices)
  if #choices==0 then return changes,false end
  local id=choices[1]
  build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,target[1])))
  build.spec:BuildAllDependsAndPaths();frame()
  changes[#changes+1]={id=id,from=donor[1],to=target[1]}
 end
 return changes,false
end
for _,v in ipairs(variants) do
 for _,profile in ipairs(profiles) do if profile.weapon==v[2] then
  loadBuildFromXML(read("/lab/pob/P3-"..v[1].."-tuned.xml"),v[1]);frame()
  local config=build.configTab
  local input=config.configSets[config.activeConfigSetId].input
  input.enemyIsBoss="Pinnacle";input.enemyLevel=82;input.enemyDistance=20;input.conditionEnemyShocked=false;input.conditionLowMana=false
  config.varControls.enemyIsBoss:SelByValue("Pinnacle","val");config:BuildModList()
  local warnings=gear(profile);frame()
  local changes,valid=fixAttributes()
  local r={id=v[1],tier=profile.tier,weapon=profile.weapon,changes=changes,requirementsValid=valid,warnings=warnings,metrics=snapshot()}
  local ordinary,asc=build.spec:CountAllocNodes();assert(ordinary==110 and asc==8)
  report.results[#report.results+1]=r
  print("GEAR_RESULT",r.id,r.tier,valid,#warnings,r.metrics.TotalDPS,r.metrics.netMana,r.metrics.PhysicalMaximumHitTaken,r.metrics.ChaosResist)
  if valid and #warnings==0 then write("/out/P3-"..v[1].."-"..profile.tier..".xml",assert(build:SaveDB(v[1].." "..profile.tier))) end
 end end
end
write("/out/gear-sweep-v03.json",json.encode(report,{indent=true}).."\n")
