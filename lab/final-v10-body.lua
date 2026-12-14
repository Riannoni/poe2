local selected={"MM-07B","MM-01B","MM-03B","MM-02A","MM-06B"}
local weapons=assert(json.decode(read("/out/gear-v06.json"))).cases
local armours=assert(json.decode(read("/out/melee-defence-v09.json"))).cases
local jewelry=assert(json.decode(read("/out/jewelry-v10.json"))).cases
local function equip(items)
 for _,it in ipairs(items) do
  local x=new("Item"):Item(it.raw);assert(x.base,it.base)
  for _,m in ipairs(x.explicitModLines) do assert(not m.extra and m.modList and #m.modList>0,m.line) end
  build.itemsTab:AddItem(x,true);assert(build.itemsTab.slots[it.slot],it.slot):SetSelItemId(x.id)
 end
 frame()
end
local function name(id)return dagger(id) and "Viper Strike" or mainName(id) end
local function load(p,id)
 loadBuildFromXML(read("/out/"..p),id);frame();select(name(id))
end
local function level(n,l)
 local _,g=group(n);g.gemList[1].level=l;build.skillsTab:ProcessSocketGroup(g);frame()
end
local function neutral()
 setConfig({enemyIsBoss="Pinnacle",enemyLevel=82,enemyDistance=20,conditionEnemyShocked=false,conditionShockEffect=0,multiplierRage=0,conditionEnemyIntimidated=false,bannerPlanted=false,bannerValour=0,conditionInStealth=false,conditionEnemyBlinded=false,parryActive=false,conditionKilledRecently=false,windDancerStacks=0,conditionLowMana=false,multiplierWitheredStackCount=0})
end
local function supports(n,s)
 local m,co=setSupports(n,s);assert(co,"incompatible "..n);return m
end
local function validBoth(id)
 local a=select(name(id))
 if not eligible(a) then return false,a end
 if dagger(id) then local b=select("Blade of Night");local m=select(name(id));return eligible(b) and eligible(m),m,b end
 return true,a
end
local function resave(id,p)
 local ok,m,b=validBoth(id);if ok then return save(p),m,b end
 return nil,m,b
end
local function safeSelect(n,j,s)
 local ok,m=pcall(select,n,j,s);if ok then return m end
 return nil
end
local function add(n,l,s)
 activate(n,l)
 if s then supports(n,s) end
end
local function action(n)
 local _,g=group(n)
 if not g or g.enabled==false then return nil end
 local a={}
 for j,e in ipairs(g.displaySkillList or {}) do
  for s,st in ipairs(e.activeEffect.grantedEffect.statSets or {{label=n}}) do
   local m=safeSelect(n,j,s)
   if m then a[#a+1]={effect=m.effect,label=st.label or n,metrics=m} end
  end
 end
 return a
end
local function setAuras(id,mode)
 -- ES armour has limited evasion; keep Time of Need, replace evasion buffs.
 disable("Ghost Dance");disable("Wind Dancer")
 local clarity=mode=="standard" and "Clarity I" or "Clarity II"
 supports("Time of Need",{clarity})
 if mode=="standard" then
  add("Convalescence",10,{})
  if dagger(id) then add("Grim Bargain",10,{}) else add("Herald of Thunder",15,{}) end
 else
  add("Convalescence",10,{})
  if dagger(id) then add("Grim Bargain",10,{}) else add("War Banner",15,{}) end
 end
end
local function setupButtons(id,mode)
 if dagger(id) then
  disable("Shadow Extraction");disable("Whispers of the Damned")
  supports("Shadow Assault",{"Chaos Attunement","Efficiency II","Heft","Rapid Attacks II","Rage II"})
  add("Eclipse",13,{"Efficiency I","Glorious Carnage"})
 else
  local _,g=group("Sand Scour")
  local s=supList("Sand Scour");if #s<5 then s[#s+1]="Rage II" end
  supports("Sand Scour",s)
  add("Blade Conduit",15,{"Efficiency II","Persistent Ground II"})
  if mode=="boss" then disable("Earthrend");add("Intimidate",10,{"Efficiency I"}) end
 end
end
local function capture(id,mode)
 local n=name(id)
 neutral();local b=select(n)
 local r={base=b,skills={},mode=mode}
 if dagger(id) then r.map=select("Blade of Night");r.ambush=select("Blade of Night",1,2) end
 local list=dagger(id) and {"Viper Strike","Blade of Night","Shroud","Shadow Assault","Eclipse","Convalescence","Temporal Rift"} or {"Charged Slash","Earthrend","Sand Scour","Rending Dash","Blade Conduit","Intimidate","War Banner","Herald of Thunder","Convalescence","Temporal Rift","Parry"}
 for _,s in ipairs(list) do local a=action(s);if a then r.skills[s]=a end end
 select(n)
 setConfig({multiplierRage=15});r.rage15=select(n)
 setConfig({multiplierRage=30});r.rage30=select(n)
 if not dagger(id) then
  setConfig({conditionEnemyShocked=true,conditionShockEffect=15,multiplierRage=15,conditionEnemyIntimidated=mode=="boss"});r.mid=select(n)
  setConfig({conditionEnemyShocked=true,conditionShockEffect=15,multiplierRage=30,conditionEnemyIntimidated=mode=="boss",bannerPlanted=mode=="boss",bannerValour=100});r.peak=select(n)
 else
  setConfig({conditionEnemyBlinded=true,multiplierRage=15});r.mid=select(n)
  setConfig({conditionEnemyBlinded=true,multiplierRage=30,conditionInStealth=true});r.peak=select(n)
 end
 neutral()
 setConfig({enemyIsBoss="Uber",enemyLevel=84});r.uber=select(n);neutral()
 setConfig({enemyIsBoss="None"});r.zone=select(dagger(id) and "Blade of Night" or n);neutral()
 if id=="MM-03B" or id=="MM-02A" then
  -- Pinned PoB parses explicit skill-speed modifier; sensitivity only, never persisted.
  local c,input=config();local set=c.configSets[c.activeConfigSetId];local original=set.customModsList
  for _,v in ipairs({1,60}) do
   set.customModsList={{title="Sands sensitivity only",enabled=true,text=v.."% increased Skill Speed"}}
   c:BuildModList();frame();r["sands"..v]=select(n)
  end
  set.customModsList=original;c:BuildModList();frame()
 end
 neutral();select(n)
 return r
end
local results={}
for _,id in ipairs(selected) do if include(id) then
 local ok,e=xpcall(function()
  local n=name(id)
  local source="V10-"..id.."-G3-es.xml"
  load(source,id);local good,m,map=validBoth(id);assert(good)
  local best={file=source,metrics=m,map=map}
  local attempts={}
  -- Reopen the high +level configuration and solve its resource deficit with stronger Clarity.
  if id=="MM-03B" or id=="MM-02A" then
   load(source,id)
   for _,w in ipairs(weapons) do if w.kind==(dagger(id) and "dagger" or "dual") and w.case=="top-level" then equip(w.items) end end
   supports("Ghost Dance",{"Clarity II"})
   for _,l in ipairs({20,19,18}) do
    level(n,l);local fit=fix(n)
    if dagger(id) then level("Blade of Night",l);fix("Blade of Night") end
    local eligibleNow,a,b=validBoth(id)
    attempts[#attempts+1]={level=l,valid=fit and eligibleNow,metrics=a,map=b}
    if fit and eligibleNow and a.TotalDPS>best.metrics.TotalDPS then best={file=save("V10-"..id.."-G3-repaired"),metrics=a,map=b} end
   end
  end
  local r={id=id,chosen=best,repairs=attempts,profiles={}}
  for _,mode in ipairs({"standard","boss"}) do
   load(best.file,id);neutral()
   local worked,err=pcall(function()
    setAuras(id,mode);setupButtons(id,mode)
    -- If spare Spirit is available, add actual life regeneration to Time of Need.
    local m=select(n)
    if m.SpiritUnreserved>=20 then supports("Time of Need",{mode=="standard" and "Clarity I" or "Clarity II","Vitality I"}) end
    fix(n);if dagger(id) then fix("Blade of Night") end
    local good,mm,bb=validBoth(id)
    local p=capture(id,mode);p.valid=good
    if good then p.file=save("V10-"..id.."-"..mode) end
    r.profiles[mode]=p
   end)
   if not worked then r.profiles[mode]={error=tostring(err)} end
  end
  results[#results+1]=r
  print("FINAL10",id,best.metrics.TotalDPS,best.metrics.netNoLeech,r.profiles.standard.valid,r.profiles.boss.valid,r.profiles.boss.base and r.profiles.boss.base.TotalDPS,r.profiles.boss.peak and r.profiles.boss.peak.TotalDPS)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=id,error=tostring(e)};print("FINAL10_ERROR",id,e) end
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/final-v10-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=results,errors=errors},{indent=true}).."\n")
print("FINAL10_DONE",#results,#errors)
