local fixtures=assert(json.decode(read("/out/progression-fixtures.json")))
local report,errors={},{}
local attrs={{"Strength","Str","ReqStr"},{"Dexterity","Dex","ReqDex"},{"Intelligence","Int","ReqInt"}}
local function tree(v,s)
 local spec=build.spec
 local a=assert(spec.tree.ascendNameMap[v.asc],v.asc)
 spec:SelectClass(a.classId);spec:SelectAscendClass(s.asc>0 and a.ascendClassId or 0)
 local order,remaining={},{}
 for _,id in ipairs(v.order) do remaining[id]=true end
 -- Only single connected additions from the final tree; deterministic priority.
 for k=1,s.points do
  local found
  for _,id in ipairs(v.order) do
   local n=spec.nodes[id]
   if remaining[id] and n.path and #n.path==1 then found=id;break end
  end
  assert(found,"disconnected final-tree subset "..v.id.." "..k)
  local n=spec.nodes[found];spec:AllocNode(n);assert(n.alloc)
  remaining[found]=nil;order[#order+1]=found
 end
 local generic={}
 for _,id in ipairs(order) do
  local n=spec.nodes[id]
  if n.isAttribute then generic[#generic+1]=id;spec:SwitchAttributeNode(id,assert(spec:GetAttributeIndexForNodeId(id,"Dexterity"))) end
 end
 spec:BuildAllDependsAndPaths()
 for i=1,s.asc do
  local n=spec.nodes[v.ascids[i]];spec:AllocNode(n);assert(n.alloc,"asc "..v.id.." "..i)
 end
 spec:BuildAllDependsAndPaths();frame()
 local c=count();assert(c.ordinary==s.points and c.asc==s.asc,"points "..v.id.." "..s.id.." "..c.ordinary.."/"..c.asc)
 return order,generic
end
local function quest(s)
 local c,input=config()
 input.resistancePenalty=s.penalty
 if c.varControls.resistancePenalty then c.varControls.resistancePenalty:SelByValue(s.penalty,"val") end
 for _,q in ipairs(data.questRewards) do
  if q.useConfig~=false then
   local key="quest"..q.Description..q.Area..q.Info
   local enabled=q.Act<=s.act and (s.id~="start" or (q.AreaLevel or 100)<=5)
   -- The pinned table still names old Interludes. Only the confirmed
   -- 40 Spirit and 5% life rewards carry over into new act 5.
   if q.Description:find("Interlude") then enabled=s.act>=5 and (q.Info=="Lythara" or q.Info=="Molten Shrine") end
   if q.Stat then input[key]=enabled
   elseif q.Options then
    local chosen="None"
    if enabled then
     for _,opt in ipairs(q.Options) do
      if q.Info=="Venom Draught" and opt:find("Mana Regeneration") or q.Info=="Tribal Medicine" and opt:find("30%% increased Global Armour") or q.Info:find("Test") and opt:find("Resistance") then chosen=opt end
     end
    end
    input[key]=chosen
   end
  end
 end
 setConfig({enemyIsBoss="Boss",enemyLevel=s.enemy,enemyDistance=20,conditionEnemyShocked=false,conditionShockEffect=0,conditionEnemyBlinded=false,conditionInStealth=false,conditionLowMana=false,parryActive=false,conditionEnemyHeavyStunned=false,conditionKilledRecently=false,windDancerStacks=0})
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
local function adjust(name,generic)
 local shifts={}
 for _=1,80 do
  local m=select(name);local target,donor,surplus
  for _,a in ipairs(attrs) do
   local delta=m[a[2]]-(m[a[3]] or 0)
   if delta<0 and (not target or delta<target.delta) then target={a=a,delta=delta} end
   if delta>=5 and (not surplus or delta>surplus) then donor=a;surplus=delta end
  end
  if not target then return true,shifts end
  if not donor then return false,shifts end
  local choice
  for _,id in ipairs(generic) do local n=build.spec.nodes[id];if n.dn==donor[1] or n.name==donor[1] then choice=id;break end end
  if not choice then return false,shifts end
  build.spec:SwitchAttributeNode(choice,assert(build.spec:GetAttributeIndexForNodeId(choice,target.a[1])))
  build.spec:BuildAllDependsAndPaths();frame()
  shifts[#shifts+1]={id=choice,from=donor[1],to=target.a[1]}
 end
 return false,shifts
end
local function supportAvailable(name,s)
 local g=fixtures.gems[name];return g and g.type=="Support" and g.tier>=1 and g.tier<=s.supportTier
end
local function skillAvailable(name,s)
 local g=fixtures.gems[name];return g and g.tier>=1 and g.tier<=s.gem
end
local function addAt(name,s,l,sups)
 if not skillAvailable(name,s) then return false end
 local g=fixtures.gems[name];l=math.max(g.tier,math.min(s.gem,l or s.gem))
 addSkill(name,l)
 if sups then
  local list={};for _,x in ipairs(sups) do if supportAvailable(x,s) then list[#list+1]=x end end
  if #list>0 then setSupports(name,list) end
 end
 return true
end
local function buildSkills(v,s)
 local name=v.kind=="dagger" and (s.gem>=3 and "Blade of Night" or "Viper Strike") or "Charged Slash"
 assert(addAt(name,s,s.gem))
 local used={name}
 local function aux(n,l,sups)
  if addAt(n,s,l,sups) then used[#used+1]=n end
 end
 local l=math.max(1,s.gem-2)
 if v.kind=="dagger" then
  aux("Shroud",1,{"Conceal"});aux("Shadow Assault",l,{"Efficiency I"})
  aux("Shadow Extraction",l,{"Efficiency I"});aux("Eclipse",l,{})
 else
  aux("Sand Scour",l,{"Efficiency I"});aux("Earthrend",l,{"Efficiency I"})
  aux("Rending Dash",l,{"Efficiency I"})
  -- Keep 4 main active skills early; optional Blade Plunge on 2H later.
  if v.kind=="sword" and s.act>=4 then aux("Blade Plunge",l,{"Efficiency I"}) end
 end
 if s.id~="start" then
  addAt("Wind Dancer",s,math.min(s.gem,8),{})
  if s.act>=3 then addAt("Ghost Dance",s,math.min(s.gem,10),{}) end
  if s.act>=5 then addAt("Time of Need",s,math.min(s.gem,10),{}) end
  if s.act>=5 then setSupports("Ghost Dance",{"Clarity I"}) end
 end
 return name,used
end
local function uptime(m)
 local drain=m.ManaPerSecondCost or 0
 if drain<=0 then return .8 end
 return math.max(0,math.min(.8,((m.ManaUnreserved or m.Mana or 0)/60+math.max(0,m.ManaRegenRecovery or 0))/drain))
end
local function supports(v,s,name,generic)
 local efficiency=supportAvailable("Efficiency II",s) and "Efficiency II" or "Efficiency I"
 local rapid=supportAvailable("Rapid Attacks II",s) and "Rapid Attacks II" or "Rapid Attacks I"
 local elem=supportAvailable("Elemental Armament II",s) and "Elemental Armament II" or "Elemental Armament I"
 local close=supportAvailable("Close Combat II",s) and "Close Combat II" or "Close Combat I"
 local pri=v.kind=="dagger" and {"Chaos Attunement",close,rapid,"Heft","Supercritical",efficiency,"Lightning Attunement","Life Leech I","Withering Touch"} or {elem,rapid,"Lightning Attunement",close,"Chaos Attunement","Lightning Mastery","Supercritical",efficiency}
 local list={}
 for _,n in ipairs(pri) do if supportAvailable(n,s) then list[#list+1]=n end end
 -- Start from priority sets with/without Efficiency; vary the last slot.
 local tested,seen,best={},{}
 local originalAttrs={}
 for _,id in ipairs(generic) do originalAttrs[id]=build.spec.nodes[id].dn or build.spec.nodes[id].name end
 local candidates={}
 local function offer(a)
  local z={};local seenFamily={}
  for _,n in ipairs(a) do
   local f=fixtures.gems[n] and fixtures.gems[n].family
   if supportAvailable(n,s) and not seenFamily[f] and #z<s.slots then z[#z+1]=n;seenFamily[f]=true end
  end
  local x={unpack(z)};table.sort(x);local key=table.concat(x,"|")
  if not seen[key] and #z>=math.min(2,s.slots) then seen[key]=true;candidates[#candidates+1]=z end
 end
 offer({unpack(list)})
 for _,first in ipairs({efficiency,rapid,v.kind=="dagger" and "Chaos Attunement" or elem,"Lightning Attunement",close}) do
  local a={first,efficiency};for _,n in ipairs(list) do a[#a+1]=n end;offer(a)
  local b={first};for _,n in ipairs(list) do b[#b+1]=n end;offer(b)
 end
 for _,a in ipairs(candidates) do
  for id,n in pairs(originalAttrs) do build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,n))) end
  build.spec:BuildAllDependsAndPaths();frame()
  local m,compat=setSupports(name,a);local req,shifts=adjust(name,generic);m=select(name)
  local validCase=compat and req and valid(m) and (m.TotalDPS or 0)>0
  local row={supports=a,compatible=compat,valid=validCase,metrics=m,shifts=shifts,uptime=uptime(m),effective=(m.TotalDPS or 0)*uptime(m)}
  tested[#tested+1]=row
  if validCase and (not best or row.effective>best.effective) then best=row end
 end
 if not best then
  -- Some very early supports or armour are unaffordable in attributes.
  -- Try a single support and base skill rather than silently accepting invalid gear.
  for _,a in ipairs({{efficiency},{rapid},{}}) do
   for id,n in pairs(originalAttrs) do build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,n))) end
   build.spec:BuildAllDependsAndPaths();frame()
   local m,compat=setSupports(name,a);local req,shifts=adjust(name,generic);m=select(name)
   local ok=compat and req and valid(m) and (m.TotalDPS or 0)>0
   local r={supports=a,compatible=compat,valid=ok,metrics=m,shifts=shifts,uptime=uptime(m),effective=(m.TotalDPS or 0)*uptime(m)}
   tested[#tested+1]=r;if ok and (not best or r.effective>best.effective) then best=r end
  end
 end
 assert(best,"no valid support/attribute setup "..v.id.." "..s.id)
 for id,n in pairs(originalAttrs) do build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,n))) end
 build.spec:BuildAllDependsAndPaths();frame()
 local m,compat=setSupports(name,best.supports);local ok,shifts=adjust(name,generic)
 assert(ok and compat and valid(select(name)),"restore invalid")
 return best,tested
end
local function run(v,s,c)
 newBuild();build.characterLevelAutoMode=false;build.characterLevel=s.level
 local order,generic=tree(v,s);local warnings=equip(c.items)
 quest(s)
 local name,active=buildSkills(v,s)
 local best,tested=supports(v,s,name,generic)
 local boss=select(name)
 assert(valid(boss) and math.abs(boss.TotalDPS-best.metrics.TotalDPS)<.01)
 setConfig({enemyIsBoss="None"});local map=select(name)
 setConfig({enemyIsBoss="Boss"});select(name)
 local metrics={}
 for _,n in ipairs(active) do
  local ok,m=pcall(select,n)
  if ok then metrics[#metrics+1]={name=n,metrics=m} end
 end
 select(name)
 local points=count();assert(points.ordinary==s.points and points.asc==s.asc)
 local treeNodes={}
 for _,id in ipairs(order) do local n=build.spec.nodes[id];treeNodes[#treeNodes+1]={id=id,name=n.dn or n.name,attribute=n.isAttribute and (n.dn or n.name) or nil} end
 local skillgroups={}
 for _,g in ipairs(build.skillsTab.socketGroupList) do if g.gemList[1] and g.enabled~=false then
  local gems={};for _,gem in ipairs(g.gemList) do gems[#gems+1]={name=gem.nameSpec,level=gem.level,reqLevel=gem.reqLevel,reqStr=gem.reqStr,reqDex=gem.reqDex,reqInt=gem.reqInt} end
  skillgroups[#skillgroups+1]={source=g.source,gems=gems}
 end end
 local file="V07-"..s.id.."-"..v.id.."-"..c.mode..".xml"
 write("/out/"..file,assert(build:SaveDB(v.id.." "..s.id.." "..c.mode)))
 return {id=v.id,stage=s.id,act=s.act,level=s.level,points=points,mode=c.mode,kind=v.kind,main=name,weaponBase=c.items[1].base,weaponCount=v.kind=="sword" and 1 or 2,weaponAffixes=#c.items[1].affixes,supports=best.supports,boss=boss,map=map,bossUptime=uptime(boss),mapUptime=uptime(map),bossEffective=boss.TotalDPS*uptime(boss),mapEffective=map.TotalDPS*uptime(map),warnings=warnings,tree=treeNodes,skills=skillgroups,active=active,aux=metrics,tests=tested,file=file,valid=valid(boss)}
end
local stageFilter=os.getenv("LAB_PROFILE") or ""
for _,v in ipairs(fixtures.variants) do if include(v.id) then
 for _,s in ipairs(fixtures.stages) do if stageFilter=="" or (","..stageFilter..","):find(","..s.id..",",1,true) then
  for _,c in ipairs(s.cases) do if c.kind==v.kind then
   local ok,r=xpcall(function() return run(v,s,c) end,debug.traceback)
   if ok then
    report[#report+1]=r
    print("PROGRESSION07",r.id,r.stage,r.mode,r.valid,r.main,r.boss.TotalDPS,r.bossEffective,r.boss.netNoLeech,r.boss.TotalEHP,r.boss.PhysicalMaximumHitTaken,#r.warnings)
   else
    errors[#errors+1]={id=v.id,stage=s.id,mode=c.mode,error=tostring(r)}
    print("PROGRESSION07_ERROR",v.id,s.id,c.mode,r)
   end
  end end
 end end
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
if stageFilter~="" then suffix=suffix.."-"..stageFilter:gsub(",","_") end
write("/out/progression-v07-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=report,errors=errors},{indent=true}).."\n")
print("PROGRESSION07_DONE",#report,#errors)
