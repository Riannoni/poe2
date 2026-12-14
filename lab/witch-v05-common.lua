-- Matched PoB fixtures: dual sword vs 2H; Phantom weapon sweep; armour-only changes.
local json=require("dkjson");dofile("HeadlessWrapper.lua")
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local keys={"TotalDPS","AverageDamage","Speed","HitChance","CritChance","CritMultiplier","Mana","ManaUnreserved","ManaCost","ManaPerSecondCost","ManaLeechRateTotal","ManaRegenRecovery","Life","LifeUnreserved","LifeCost","LifePerSecondCost","LifeRegenRecovery","LifeLeechRateTotal","LifeLeechRate","EnergyShield","TotalEHP","PhysicalMaximumHitTaken","FireMaximumHitTaken","ColdMaximumHitTaken","LightningMaximumHitTaken","ChaosMaximumHitTaken","Armour","Evasion","EvadeChance","FireResist","ColdResist","LightningResist","ChaosResist","Str","Dex","Int","ReqStr","ReqDex","ReqInt","ReqLevel","SpiritUnreserved"}
local function snapshot()
 local o=build.calcsTab.mainOutput;local r={}
 for _,k in ipairs(keys) do local x=o[k];if type(x)=="number" and x==x and math.abs(x)<math.huge then r[k]=x end end
 r.netMana=(r.ManaRegenRecovery or 0)+(r.ManaLeechRateTotal or 0)-(r.ManaPerSecondCost or 0)
 r.netNoLeech=(r.ManaRegenRecovery or 0)-(r.ManaPerSecondCost or 0)
 r.netLifeNoLeech=(r.LifeRegenRecovery or 0)-(r.LifePerSecondCost or 0)
 r.netLife=r.netLifeNoLeech+(r.LifeLeechRateTotal or 0)
 return r
end
local function group(name)
 for i,g in ipairs(build.skillsTab.socketGroupList) do if not g.source and g.gemList[1].nameSpec==name then return i,g end end
 error("missing "..name)
end
local function select(name,stat)
 local i,g=group(name);build.mainSocketGroup=i;g.mainActiveSkill=1
 local gem=g.gemList[1];gem.statSet=gem.statSet or {};gem.statSet.index=stat or 1
 frame()
 assert(g.displaySkillList and g.displaySkillList[1], "no active effect "..name)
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

-- Rebuild the ordinary tree by importing only its current 110 nodes,
-- then allocate the requested Witch ascendancy path with PoB path validation.
local function setAsc(name,ids)
 local spec=build.spec
 local normal,choices={},{}
 for id,n in pairs(spec.allocNodes) do
  if not n.ascendancyName and n.type~="ClassStart" and n.type~="AscendClassStart" then
   normal[#normal+1]=id
   if n.isAttribute then choices[id]=n.dn or n.name end
  end
 end
 table.sort(normal);assert(#normal==110)
 local map=assert(spec.tree.ascendNameMap[name],name)
 spec:ImportFromNodeList(nil,map.classId,map.ascendClassId,0,normal,{}, {}, {}, spec.treeVersion)
 for id,n in pairs(choices) do spec:SwitchAttributeNode(id,assert(spec:GetAttributeIndexForNodeId(id,n))) end
 spec:BuildAllDependsAndPaths()
 local actual={}
 for _,id in ipairs(ids) do
  local n=assert(spec.nodes[id]);spec:AllocNode(n)
  assert(n.alloc,"asc path "..name.." "..id)
  actual[#actual+1]={id=id,name=n.dn or n.name,stats=n.sd or n.stats,asc=n.ascendancyName}
 end
 spec:BuildAllDependsAndPaths();frame()
 local a,b=spec:CountAllocNodes()
 assert(a==110 and b==8, "points "..name.." "..a.." "..b)
 assert(spec.curClassName=="Witch",spec.curClassName)
 assert(spec.curAscendClassName==name,spec.curAscendClassName)
 return actual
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
local function addSkill(n,l)
 for _,g in ipairs(build.skillsTab.socketGroupList) do if not g.source and g.gemList[1].nameSpec==n then return end end
 build.skillsTab:PasteSocketGroup(n.." "..l.."/0  1")
 frame()
 local idx,g=group(n);assert(g.gemList[1].gemData,n)
end
local function removeSkill(name)
 for i=#build.skillsTab.socketGroupList,1,-1 do
  local g=build.skillsTab.socketGroupList[i]
  if not g.source and g.gemList[1].nameSpec==name then table.remove(build.skillsTab.socketGroupList,i) end
 end
 frame()
end
local function valid(m)
 return m.Str>=(m.ReqStr or 0) and m.Dex>=(m.ReqDex or 0) and m.Int>=(m.ReqInt or 0) and m.HitChance>=99 and (m.SpiritUnreserved or -1)>=0
end
local function capped(m)return m.FireResist>=75 and m.ColdResist>=75 and m.LightningResist>=75 and m.ChaosResist>=75 end
local function basePath(kind)
 return "/lab/pob/v0.4/"..(kind=="dual" and "MM-03B" or "MM-03A")..".xml"
end
local configurations={
 {tag="lich-conduit",asc="Lich",ids={33141,33570,36696,28431,51142,26085,20772,2877}},
 {tag="lich-curse",asc="Lich",ids={33141,33570,36696,28431,62797,23352,8611,59}},
 {tag="lich-offence",asc="Lich",ids={51142,26085,20772,2877,62797,23352,8611,59}},
 {tag="abyssal-defence",asc="Abyssal Lich",ids={33141,33570,36696,28431,62797,23352,8611,59}},
 {tag="blood-defence",asc="Blood Mage",ids={8415,3165,56162,50192,31223,62388,26282,30071,27667}},
 {tag="blood-reservoir",asc="Blood Mage",ids={8415,3165,56162,59342,23416,48551,52703,30071,27667}},
 {tag="infernal-defence",asc="Infernalist",ids={7793,18348,46016,24039,63484,18158,24135,34419}},
 {tag="infernal-spirit",asc="Infernalist",ids={7793,18348,8854,46644,63484,18158,24135,34419}},
}
