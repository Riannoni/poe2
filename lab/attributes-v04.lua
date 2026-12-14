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

-- Retune level-affix candidates instead of discarding them at the arbitrary 20 mana/s cutoff.
local offence=assert(json.decode(read("/out/offence-sweep-v04.json")))
local cases=assert(json.decode(read("/out/offence-v04.json"))).cases
local results,picks={},{}
local jobs={{"MM-02A","dagger","Blade of Night"},{"MM-03B","dual","Charged Slash"},{"MM-01B","dagger","Blade of Night"},{"MM-06B","dual","Charged Slash"}}
local function attributeIds(name)
 local ids={}
 for id,n in pairs(build.spec.allocNodes) do if n.isAttribute and (n.dn==name or n.name==name) then ids[#ids+1]=id end end
 table.sort(ids);return ids
end
local function change(id,name)
 build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,name)))
end
local function valid(m)
 return m.Str>=(m.ReqStr or 0) and m.Dex>=(m.ReqDex or 0) and m.Int>=(m.ReqInt or 0) and m.HitChance>=99 and m.netNoLeech>=20 and m.FireResist>=75 and m.ColdResist>=75 and m.LightningResist>=75 and m.ChaosResist>=75
end
for _,j in ipairs(jobs) do
 local id,kind,main=j[1],j[2],j[3]
 local best
 for _,mode in ipairs({"selected","levels"}) do
  local base=assert(offence.picks[id])
  if mode=="selected" then setup("/out/"..base.file,id,false)
  else
   setup("/out/V04-"..id.."-"..main:gsub(" ","-").."-5sup.xml",id,false)
   local c
   for _,x in ipairs(cases) do if x.kind==kind and x.case=="level-flat-regen-amulet" then c=x;break end end
   assert(c);assert(#equip(c.items)==0)
   select(main);local _,ok=fix();assert(ok)
  end
  select(main)
  local function record(label,changes)
   local m=select(main);local s=build.calcsTab.mainEnv.player.mainSkill
   local r={variant=id,mode=mode,swap=label,changes=changes,metrics=m,skillLevel=s.activeEffect.level,eligible=valid(m)}
   results[#results+1]=r
   -- Equal DPS: prefer physical max hit, then mana; never spend below required reserve.
   if r.eligible and (not best or m.TotalDPS>best.metrics.TotalDPS+.001 or math.abs(m.TotalDPS-best.metrics.TotalDPS)<.001 and (m.PhysicalMaximumHitTaken>best.metrics.PhysicalMaximumHitTaken or m.PhysicalMaximumHitTaken==best.metrics.PhysicalMaximumHitTaken and m.netNoLeech>best.metrics.netNoLeech)) then
    best=r
    local f="V04-"..id.."-attributes.xml"
    write("/out/"..f,assert(build:SaveDB(id.." attribute optimized")));r.file=f
   end
  end
  record("none",{})
  for _,pair in ipairs({{"Dexterity","Intelligence"},{"Strength","Intelligence"},{"Intelligence","Strength"},{"Dexterity","Strength"}}) do
   local ids=attributeIds(pair[1]);local changes={}
   for k=1,math.min(12,#ids) do
    change(ids[k],pair[2]);changes[#changes+1]=ids[k];build.spec:BuildAllDependsAndPaths()
    local copy={};for _,x in ipairs(changes) do copy[#copy+1]=x end
    record(pair[1].."->"..pair[2],copy)
   end
   for _,i in ipairs(changes) do change(i,pair[1]) end;build.spec:BuildAllDependsAndPaths();frame()
  end
 end
 assert(best);picks[id]=best;print("ATTR_PICK",id,best.mode,best.swap,#best.changes,best.metrics.TotalDPS,best.metrics.netNoLeech,best.metrics.PhysicalMaximumHitTaken)
end
write("/out/attributes-v04.json",json.encode({results=results,picks=picks},{indent=true}).."\n")
