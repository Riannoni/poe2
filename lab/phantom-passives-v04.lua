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

-- Local native swaps: retain the shadow clusters in thematic version, contrast a hit-only proxy.
local rows,picks={},{}
local function valid(m)
 return m.Str>=(m.ReqStr or 0) and m.Dex>=(m.ReqDex or 0) and m.Int>=(m.ReqInt or 0) and m.HitChance>=99 and m.netNoLeech>=20
end
local function name(n)return n.dn or n.name or "" end
local function protected(n)
 local s=name(n):lower()
 for _,x in ipairs({"shade","darkness","dark","ambush","stealth","deceptive coin","dissimulation","oath of the brotherhood","silent steps"}) do if s:find(x,1,true) then return true end end
 return false
end
local function allowed(n)
 return not n.ascendancyName and not n.isAttribute and n.type~="Keystone" and n.type~="Socket" and n.type~="Mastery" and not n.isMultipleChoice and not n.isMultipleChoiceOption and not n.isMultipleChoiceVariant and not n.variantRequirement and not n.unlockConstraint
end
local function count()local n,a=build.spec:CountAllocNodes();assert(a==8);return n end
for _,mode in ipairs({"thematic","hit-proxy"}) do
 setup("/out/V04-MM-02A-attributes.xml","MM-02A",false);select("Blade of Night")
 local original=snapshot();local steps={}
 for pass=1,3 do
  local base=snapshot();local spec=build.spec
  local function score(m)
   if not valid(m) then return -1e20 end
   return m.TotalDPS/base.TotalDPS+.22*m.TotalEHP/base.TotalEHP+.15*m.PhysicalMaximumHitTaken/base.PhysicalMaximumHitTaken
  end
  local rem,add={},{}
  for id,n in pairs(spec.allocNodes) do
   if allowed(n) and (mode~="thematic" or not protected(n)) then
    local linked=0;for _,l in ipairs(n.linked or {}) do if l.alloc then linked=linked+1 end end
    if linked==1 then rem[#rem+1]=id end
   end
  end
  for id,n in pairs(spec.nodes) do
   if not n.alloc and allowed(n) and n.path and #n.path==1 then
    local s=name(n):lower()
    if s:find("damage",1,true) or s:find("speed",1,true) or s:find("critical",1,true) or s:find("mana",1,true) or s:find("life",1,true) or s:find("energy shield",1,true) then add[#add+1]=id end
   end
  end
  table.sort(rem);table.sort(add)
  local rs,as={},{}
  for _,id in ipairs(rem) do
   local n=spec.nodes[id];spec:DeallocNode(n);frame()
   if count()==109 then local m=snapshot();rs[#rs+1]={id=id,name=name(n),score=score(m),metrics=m};rows[#rows+1]={mode=mode,pass=pass,test="remove",id=id,name=name(n),metrics=m} end
   spec:AllocNode(n);frame();assert(count()==110)
  end
  for _,id in ipairs(add) do
   local n=spec.nodes[id];spec:AllocNode(n);frame()
   if count()==111 and n.alloc then local m=snapshot();as[#as+1]={id=id,name=name(n),score=score(m),metrics=m};rows[#rows+1]={mode=mode,pass=pass,test="add",id=id,name=name(n),metrics=m} end
   if n.alloc then spec:DeallocNode(n) end;frame();assert(count()==110)
  end
  local function cmp(a,b)if a.score==b.score then return a.id<b.id end;return a.score>b.score end
  table.sort(rs,cmp);table.sort(as,cmp)
  local best
  for i=1,math.min(4,#rs) do
   local r=spec.nodes[rs[i].id];spec:DeallocNode(r);frame();assert(count()==109)
   for j=1,math.min(8,#as) do
    local a=spec.nodes[as[j].id]
    if not a.alloc and a.path and #a.path==1 then
     spec:AllocNode(a);frame()
     local m=snapshot()
     if count()==110 and a.alloc then
      local x={mode=mode,pass=pass,test="swap",remove=r.id,removeName=name(r),add=a.id,addName=name(a),metrics=m,score=score(m)}
      rows[#rows+1]=x
      if x.score>1.37+.00001 and (not best or x.score>best.score) then best=x end
     end
     if a.alloc then spec:DeallocNode(a) end;frame();assert(count()==109)
    end
   end
   spec:AllocNode(r);frame();assert(count()==110)
  end
  if not best then break end
  spec:DeallocNode(spec.nodes[best.remove]);frame()
  spec:AllocNode(spec.nodes[best.add]);frame();assert(count()==110)
  local m=snapshot();assert(valid(m) and math.abs(m.TotalDPS-best.metrics.TotalDPS)<.01)
  steps[#steps+1]=best
  print("PHANTOM_SWAP",mode,pass,best.removeName,best.addName,m.TotalDPS,m.netNoLeech)
 end
 local m=snapshot();local f="V04-MM-02A-"..mode..".xml"
 write("/out/"..f,assert(build:SaveDB("MM-02A "..mode)))
 picks[mode]={baseline=original,metrics=m,steps=steps,file=f}
 print("PHANTOM_PASSIVES",mode,#steps,m.TotalDPS,m.netNoLeech,m.PhysicalMaximumHitTaken)
end
write("/out/phantom-passives-v04.json",json.encode({rows=rows,picks=picks},{indent=true}).."\n")
