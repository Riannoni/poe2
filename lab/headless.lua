-- Melee Mage Lab: PoB 0.26.0 headless controlled fixtures.
-- Run from PoB/src with /lab = project checkout, /out writable, LAB_PROFILE optional.
local json=require("dkjson")
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return assert(json.decode(x)) end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local lab=os.getenv("LAB_DIR") or "/lab"
local outdir=os.getenv("LAB_OUT") or "/out"
local cfg=read(lab.."/lab/config.json")
local trees={}
for _,id in ipairs({"MM-01","MM-02","MM-03"}) do trees[id]=read(lab.."/trees/"..id..".json") end
dofile("HeadlessWrapper.lua")
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local function item(slot,base,mods,ilvl)
 local raw="Rarity: RARE\nLab "..slot.."\n"..base.."\nItem Level: "..ilvl.."\nQuality: 0\nImplicits: 0\n"..table.concat(mods,"\n")
 local it=new("Item"):Item(raw);assert(it.base,"Unknown base "..base)
 build.itemsTab:AddItem(it,true);assert(build.itemsTab.slots[slot],"Unknown slot "..slot)
 build.itemsTab.slots[slot]:SetSelItemId(it.id)
 return {slot=slot,base=base,raw=raw}
end
local function gear(p,v)
 local list={}
 local function add(slot,base,mods) list[#list+1]=item(slot,base,mods,math.min(85,p.level+3)) end
 local w=p[v.weapon];local a=p[v.weapon=="dagger" and "dagAffix" or v.weapon=="sword" and "swordAffix" or "oneAffix"]
 local wm={a[1].."% increased Physical Damage","Adds "..a[2].." to "..a[3].." Physical Damage",a[4].."% increased Attack Speed",a[5].."% increased Critical Hit Chance","+"..a[6].." to Accuracy Rating"}
 add("Weapon 1",w,wm);if v.weapon~="sword" then add("Weapon 2",w,wm) end
 local function resist(i) return "+"..p.res.."% to "..({"Fire","Cold","Lightning"})[i].." Resistance" end
 for i,slot in ipairs({"Body Armour","Helmet","Gloves","Boots"}) do
  local m={p.def.."% increased Evasion and Energy Shield","+"..p.life.." to maximum Life",resist(1),resist(2),resist(3)}
  m[#m+1]=i==4 and p.move.."% increased Movement Speed" or "+"..p.es.." to maximum Energy Shield"
  add(slot,p.armour[i],m)
 end
 for i,base in ipairs({"Ruby Ring","Sapphire Ring"}) do add("Ring "..i,base,{"+"..p.life.." to maximum Life","+"..p.mana.." to maximum Mana","+"..p.attr.." to Dexterity","+"..p.attr.." to Intelligence","+"..p.res.."% to Chaos Resistance"}) end
 add("Amulet","Jade Amulet",{"+"..p.life.." to maximum Life","+"..p.mana.." to maximum Mana","+"..p.attr.." to Strength","+"..p.attr.." to Dexterity","+"..p.attr.." to Intelligence"})
 return list
end
local function setAttrib(spec,id,name)
 local idx=spec:GetAttributeIndexForNodeId(id,name)
 assert(idx and idx>0,"attribute option "..id.." "..name)
 spec:SwitchAttributeNode(id,idx)
end
local function nodes(p,v)
 local t=trees[v.tree]; local s=build.spec; local a=assert(s.tree.ascendNameMap[v.asc],v.asc)
 s:SelectClass(a.classId);s:SelectAscendClass(a.ascendClassId)
 local attrs={}
 for i=1,p.points do
  local n=t.order[i]; local nd=assert(s.nodes[tonumber(n.hash)],n.hash)
  s:AllocNode(nd);assert(s.allocNodes[nd.id],"failed "..n.name)
  if nd.isAttribute then attrs[#attrs+1]=nd.id;setAttrib(s,nd.id,"Dexterity") end
 end
 local used=s:CountAllocNodes();assert(used==p.points,"expected "..p.points.." actual "..used)
 local path=v.nodes or {}; if not v.nodes then for _,n in ipairs(t.ascendancy) do path[#path+1]=tonumber(n.hash) end end
 for i=1,p.trials*2+(v.asc=="Blood Mage" and 1 or 0) do local n=assert(s.nodes[path[i]],tostring(path[i]));s:AllocNode(n);assert(s.allocNodes[n.id],"asc "..n.name) end
 local ordinary,asc=s:CountAllocNodes();assert(ordinary==p.points and asc==p.trials*2,"point mismatch "..ordinary.."/"..asc)
 return attrs,ordinary,asc
end
local metrics={"TotalDPS","CombinedDPS","AverageDamage","AverageHit","Speed","HitChance","CritChance","CritMultiplier","Mana","ManaRegen","ManaDegen","ManaRegenRecovery","ManaPerSecondCost","ManaCost","ManaLeechRate","ManaLeechRateTotal","Life","LifeRegenRecovery","LifePerSecondCost","LifeCost","EnergyShield","Evasion","EvadeChance","Armour","TotalEHP","PhysicalMaximumHitTaken","FireMaximumHitTaken","ColdMaximumHitTaken","LightningMaximumHitTaken","ChaosMaximumHitTaken","FireResist","ColdResist","LightningResist","ChaosResist","MovementSpeedMod","Str","Dex","Int","ReqStr","ReqDex","ReqInt","ReqLevel","Spirit","SpiritUnreserved"}
local function snapshot()
 local o=build.calcsTab.mainOutput;local r={}
 for _,k in ipairs(metrics) do local x=o[k]; if type(x)=="number" and x==x and x~=math.huge and x~=-math.huge then r[k]=x end end
 return r
end
local function group(name,level,supports)
 local lines={name.." "..level.."/0  1"}
 for _,sup in ipairs(supports or {}) do lines[#lines+1]=sup.." 1/0  1" end
 build.skillsTab:PasteSocketGroup(table.concat(lines,"\n"))
 local g=build.skillsTab.socketGroupList[#build.skillsTab.socketGroupList]
 assert(g and g.gemList[1].nameSpec==name,"wrong group "..name)
 return g
end
local function selectGroup(g,index,stat)
 for k,x in ipairs(build.skillsTab.socketGroupList) do if x==g then build.mainSocketGroup=k;break end end
 g.mainActiveSkill=index or 1
 local gem=g.gemList[1]
 gem.statSet=gem.statSet or {};gem.statSet.index=stat or 1
 local active=g.displaySkillList and g.displaySkillList[index or 1]
 if active and active.activeEffect and active.activeEffect.grantedEffect then gem.statSet[active.activeEffect.grantedEffect.id]=stat or 1 end
 frame()
 local a=build.calcsTab.mainEnv.player.mainSkill
 local r=snapshot()
 r.active=a and a.activeEffect and a.activeEffect.grantedEffect and a.activeEffect.grantedEffect.name or "unknown"
 r.statLabel=a and a.activeEffect and a.activeEffect.statSet and a.activeEffect.statSet.label
 r.gem=gem.nameSpec; r.requestedStatSet=stat or 1; r.requestedEffect=index or 1
 return r
end
local function config(p,v)
 local c=build.configTab.input
 c.enemyIsBoss=p.boss;c.enemyLevel=p.enemyLevel;c.conditionEnemyShocked=false;c.conditionCritRecently=false
 c.conditionEnemyBlinded=false;c.conditionLowMana=false;c.conditionInStealth=false
 -- Set the UI dropdown too: some PoB boss defaults depend on the control.
 local control=build.configTab.varControls.enemyIsBoss
 if control then control:SelByValue(p.boss,"val") end
 build.configTab:BuildModList();frame()
end
local function requirements(attrs,v)
 -- Initially allocated all generic attributes to Dex. Move just enough to Str and Int.
 local o=snapshot()
 local needStr=math.max(0,math.ceil(((o.ReqStr or 0)-(o.Str or 0))/5))
 local needInt=math.max(0,math.ceil(((o.ReqInt or 0)-(o.Int or 0))/5))
 local count=0
 for i=1,math.min(#attrs,needStr) do setAttrib(build.spec,attrs[i],"Strength");count=count+1 end
 for i=count+1,math.min(#attrs,count+needInt) do setAttrib(build.spec,attrs[i],"Intelligence") end
 build.spec:BuildAllDependsAndPaths();frame()
 local n=snapshot();return {valid=(n.Str or 0)>=(n.ReqStr or 0) and (n.Dex or 0)>=(n.ReqDex or 0) and (n.Int or 0)>=(n.ReqInt or 0),str=n.Str,dex=n.Dex,int=n.Int,reqStr=n.ReqStr,reqDex=n.ReqDex,reqInt=n.ReqInt}
end
local function run(p,v)
 newBuild();build.characterLevelAutoMode=false;build.characterLevel=p.level
 local attrs,normal,asc=nodes(p,v)
 local items=gear(p,v)
 local gs={}
 if v.weapon=="dagger" then
  gs["Blade of Night"]=group("Blade of Night",p.gem,{"Rapid Attacks I","Close Combat I"})
  gs["Shadow Extraction"]=group("Shadow Extraction",p.gem,{"Efficiency I","Withering Touch"})
  gs["Shadow Assault"]=group("Shadow Assault",p.gem,{"Life Leech I","Mana Leech"})
  gs["Shroud"]=group("Shroud",1,{"Conceal"})
  gs["Whispers of the Damned"]=group("Whispers of the Damned",p.gem,{})
  if v.asc=="Lich" then gs["Despair"]=group("Despair",p.gem,{}) end
 else
  gs["Charged Slash"]=group("Charged Slash",p.gem,{"Rapid Attacks I","Elemental Armament I"})
  gs["Earthrend"]=group("Earthrend",p.gem,{"Efficiency I"})
  gs["Sand Scour"]=group("Sand Scour",p.gem,{"Magnified Area I"})
  gs["Rending Dash"]=group("Rending Dash",p.gem,{})
  if v.weapon=="sword" then gs["Blade Plunge"]=group("Blade Plunge",p.gem,{"Close Combat I"}) end
 end
 config(p,v)
 local main=v.weapon=="dagger" and "Blade of Night" or "Charged Slash"
 selectGroup(gs[main])
 local req=requirements(attrs,v)
 local output={variant=v.id,profile=p.id,level=p.level,points=normal,ascendancyPoints=asc,weapon=v.weapon,requirements=req,gear=items,skills={},notes=v.experimental}
 -- Verify expected groups and gem resolution, independent of calculations.
 for name,g in pairs(gs) do
  local geminfo={}
  for _,gem in ipairs(g.gemList) do assert(gem.gemData,"unresolved gem "..gem.nameSpec);geminfo[#geminfo+1]={name=gem.nameSpec,level=gem.level,reqLevel=gem.reqLevel,reqStr=gem.reqStr,reqDex=gem.reqDex,reqInt=gem.reqInt} end
  local list={}
  for i,ds in ipairs(g.displaySkillList or {}) do
   local eff=ds.activeEffect.grantedEffect
   list[#list+1]={index=i,name=eff.name,id=eff.id}
  end
  output.skills[name]={gems=geminfo,available=list,baseline=selectGroup(g,1,1)}
  if name=="Blade of Night" or name=="Charged Slash" then
   output.skills[name].alternate=selectGroup(g,1,2)
  end
  for i=2,#(g.displaySkillList or {}) do
   output.skills[name]["effect"..i]=selectGroup(g,i,1)
  end
  selectGroup(g,1,1)
 end
 local g=gs[main]
 output.baseline=selectGroup(g,1,1)
 -- Test low mana against native Lich Unholy Might; separately check crit condition.
 if v.asc=="Lich" then
  build.configTab.input.conditionLowMana=true;build.configTab:BuildModList();output.lowMana=selectGroup(g,1,1)
  build.configTab.input.conditionLowMana=false;build.configTab:BuildModList()
 end
 if v.asc=="Chronomancer" then
  build.configTab.input.customMods="30% increased Skill Speed";build.configTab:BuildModList();output.assumedSands30=selectGroup(g,1,1)
  build.configTab.input.customMods="";build.configTab:BuildModList()
 end
 if v.weapon~="dagger" then
  build.configTab.input.conditionEnemyShocked=true;build.configTab.input.conditionShockEffect=15;build.configTab:BuildModList();output.assumedShock15=selectGroup(g,1,1)
  build.configTab.input.conditionEnemyShocked=false;build.configTab.input.conditionShockEffect=nil;build.configTab:BuildModList()
 end
 selectGroup(g,1,1)
 -- Save a genuine PoB XML file for this controlled fixture, NOT in-game test evidence.
 write(outdir.."/"..p.id.."-"..v.id..".xml",assert(build:SaveDB(v.id)))
 return output
end
local report={engine="Path of Building PoE2 v0.26.0",results={},errors={}}
for _,p in ipairs(cfg.profiles) do if not os.getenv("LAB_PROFILE") or os.getenv("LAB_PROFILE")==p.id then
 for _,v in ipairs(cfg.variants) do if (not os.getenv("LAB_VARIANT") or os.getenv("LAB_VARIANT")==v.id) and (not os.getenv("LAB_VARIANTS") or (","..os.getenv("LAB_VARIANTS")..","):find(","..v.id..",",1,true)) then
  local ok,res=xpcall(function() return run(p,v) end,debug.traceback)
  if ok then report.results[#report.results+1]=res;print("LAB_OK",p.id,v.id,res.requirements.valid,res.baseline.TotalDPS,res.baseline.Life,res.baseline.EnergyShield)
  else report.errors[#report.errors+1]={profile=p.id,variant=v.id,error=res};print("LAB_ERROR",p.id,v.id,res) end
 end end
end end
write(outdir.."/report-"..(os.getenv("LAB_PROFILE") or "all")..(os.getenv("LAB_VARIANT") and "-"..os.getenv("LAB_VARIANT") or "")..(os.getenv("LAB_VARIANTS") and "-retry" or "")..".json",json.encode(report,{indent=true}).."\n")
if #report.errors>0 then os.exit(1) end
