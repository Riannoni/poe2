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

-- Test persistent skills with no forced Wind Dancer stacks and full three stacks separately.
local offence=assert(json.decode(read("/out/offence-sweep-v04.json")))
local attr=assert(json.decode(read("/out/attributes-v04.json")))
local gear=assert(json.decode(read("/out/gear-v04.json")))
local rows,picks={},{}
local jobs={{"MM-01B","Blade of Night"},{"MM-02A","Blade of Night"},{"MM-03A","Charged Slash"},{"MM-03B","Charged Slash"},{"MM-06","Charged Slash"},{"MM-06B","Charged Slash"}}
local function extraSnapshot()
 local m=snapshot();local o=build.calcsTab.mainOutput
 for k,x in pairs(o) do
  if type(k)=="string" and type(x)=="number" and x==x and math.abs(x)<math.huge and (k:find("Regen") or k:find("Recharge") or k:find("Ghost") or k:find("Stun") or k:find("Ward")) then m[k]=x end
 end
 return m
end
local function addSkill(n,l)
 build.skillsTab:PasteSocketGroup(n.." "..l.."/0  1")
 local idx,g=group(n);assert(g.gemList[1].gemData,n)
 return {name=n,level=l,gemId=g.gemList[1].gemId or g.gemList[1].gemData.id}
end
local function valid(m)
 return m.Str>=(m.ReqStr or 0) and m.Dex>=(m.ReqDex or 0) and m.Int>=(m.ReqInt or 0) and m.HitChance>=99 and m.netNoLeech>=20 and m.SpiritUnreserved>=0
end
for _,j in ipairs(jobs) do
 local id,main=j[1],j[2]
 local f=id=="MM-02A" and "V04-MM-02A-thematic.xml" or attr.picks[id] and attr.picks[id].file or offence.picks[id].file
 local best,control
 for _,c in ipairs({
  {label="control",skills={}},
  {label="wind15",skills={{"Wind Dancer",15}}},
  {label="ghost15",skills={{"Ghost Dance",15}}},
  {label="wind-ghost15",skills={{"Wind Dancer",15},{"Ghost Dance",15}}},
  {label="wind-ghost-time10",skills={{"Wind Dancer",10},{"Ghost Dance",10},{"Time of Need",10}}},
  {label="wind-ghost-time15",skills={{"Wind Dancer",15},{"Ghost Dance",15},{"Time of Need",15}}},
  {label="wind-ghost-time20",skills={{"Wind Dancer",20},{"Ghost Dance",20},{"Time of Need",20}}},
  {label="armour-wind-ghost15",armour=true,skills={{"Wind Dancer",15},{"Ghost Dance",15}}},
 }) do
  setup("/out/"..f,id,false)
  if c.armour then
   for _,x in ipairs(gear.cases) do if x.case=="armourES-G2" then assert(#equip(x.items)==0);break end end
  end
  local info={}
  for _,s in ipairs(c.skills) do info[#info+1]=addSkill(s[1],s[2]) end
  local config=build.configTab;local input=config.configSets[config.activeConfigSetId].input
  input.windDancerStacks=0;config:BuildModList();select(main);local zero=extraSnapshot()
  input.windDancerStacks=3;config:BuildModList();select(main);local full=extraSnapshot()
  input.windDancerStacks=0;config:BuildModList();select(main)
  local r={variant=id,case=c.label,skills=info,zero=zero,full=full,eligible=valid(zero) and zero.FireResist>=75 and zero.ColdResist>=75 and zero.LightningResist>=75 and zero.ChaosResist>=75 and (c.label=="control" or zero.SpiritUnreserved<100)}
  if c.label=="control" then control=zero end
  rows[#rows+1]=r
  print("SPIRIT",id,c.label,r.eligible,zero.SpiritUnreserved,zero.TotalEHP,full.TotalEHP,zero.PhysicalMaximumHitTaken,zero.netNoLeech)
  -- Select a passive combination only if 90 Spirit spent and static metrics not worse;
  -- max-stack benefit is illustrative, not permanent.
  if r.eligible and not c.armour and #info>0 and zero.SpiritUnreserved==100-30*#info and zero.TotalDPS>=control.TotalDPS-.01 and zero.PhysicalMaximumHitTaken>=control.PhysicalMaximumHitTaken and (not best or #info>#best.skills or #info==#best.skills and info[1].level>best.skills[1].level) then
   best=r
   local path="V04-"..id.."-final.xml"
   write("/out/"..path,assert(build:SaveDB(id.." v0.4 final")));r.file=path
  end
 end
 if best then picks[id]=best;print("SPIRIT_PICK",id,best.case,best.zero.TotalDPS,best.zero.SpiritUnreserved)
 else
  setup("/out/"..f,id,false);select(main)
  local path="V04-"..id.."-final.xml";write("/out/"..path,assert(build:SaveDB(id.." v0.4 final")))
  picks[id]={variant=id,case="no valid triple",skills={},zero=extraSnapshot(),full=extraSnapshot(),file=path,eligible=valid(extraSnapshot())}
  print("SPIRIT_FALLBACK",id)
 end
end
write("/out/spirit-v04.json",json.encode({rows=rows,picks=picks},{indent=true}).."\n")
