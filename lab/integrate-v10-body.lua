local selected={"MM-07B","MM-01B","MM-03B","MM-02A","MM-06B"}
local weapons=assert(json.decode(read("/out/gear-v06.json"))).cases
local armours=assert(json.decode(read("/out/melee-defence-v09.json"))).cases
local jewelry=assert(json.decode(read("/out/jewelry-v10.json"))).cases
local picks={}
local function getWeapon(kind,tag)
 for _,x in ipairs(weapons) do if x.kind==kind and x.case==tag then return x end end
 error(kind..tag)
end
local function getArmour(mode,cap)
 for _,x in ipairs(armours) do if x.mode==mode and x.cap==cap then return x end end
 error(mode..cap)
end
local function getJewelry(cap,dmg,spirit)
 for _,x in ipairs(jewelry) do if x.cap==cap and x.dmg==dmg and x.spirit==spirit then return x end end
 error("jewelry")
end
local function equip(items)
 local warnings={}
 for _,it in ipairs(items) do
  local x=new("Item"):Item(it.raw);assert(x.base,it.base)
  for _,m in ipairs(x.explicitModLines) do if m.extra or not m.modList or #m.modList==0 then warnings[#warnings+1]=m.line end end
  build.itemsTab:AddItem(x,true);assert(build.itemsTab.slots[it.slot],it.slot):SetSelItemId(x.id)
 end
 frame();assert(#warnings==0,table.concat(warnings,"; "))
end
local function reset(id)
 loadBuildFromXML(read("/out/V09-"..id.."-matched.xml"),id);frame();select(mainName(id))
end
local function bossName(id)return dagger(id) and "Viper Strike" or mainName(id) end
local function ok(m)return eligible(m) end
local function shiftInt(name)
 -- Reassign only generic allocated nodes, retaining all global requirements.
 local changes={}
 for _=1,12 do
  local m=select(name);if m.netNoLeech>=25 then break end
  local ns={}
  for id,n in pairs(build.spec.allocNodes) do
   local nm=n.dn or n.name
   if n.isAttribute and ((nm=="Strength" and m.Str-(m.ReqStr or 0)>=5) or (nm=="Dexterity" and m.Dex-(m.ReqDex or 0)>=5)) then ns[#ns+1]=id end
  end
  table.sort(ns);local applied=false
  for _,id in ipairs(ns) do
   local node=build.spec.nodes[id];local before=node.dn or node.name
   build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,"Intelligence")));build.spec:BuildAllDependsAndPaths();frame()
   local x=select(name)
   if valid(x) and capped(x) and (x.HitChance or 0)>=99 and x.netNoLeech>m.netNoLeech+.01 then changes[#changes+1]={id=id,from=before};applied=true;break end
   build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,before)));build.spec:BuildAllDependsAndPaths();frame()
  end
  if not applied then break end
 end
 return changes
end
local function tune(name,extra)
 local original=supList(name);local fit=fix(name);local initial=select(name)
 if fit and ok(initial) then return {supports=original,metrics=initial,attrs=attrs()},{{supports=original,dps=initial.TotalDPS,mana=initial.netNoLeech,eligible=true}} end
 local originalAttrs=attrs()
 local sets={original}
 -- Screen relevant single swaps only; retain five support slots.
 for _,n in ipairs(extra or {"Efficiency II"}) do
  for i=1,#original do
   local a={};local seen={};local dup=false
   for j,x in ipairs(original) do local v=i==j and n or x;a[j]=v;if seen[v] then dup=true end;seen[v]=true end
   if not dup and a[i]~=original[i] then sets[#sets+1]=a end
  end
 end
 local best,tries
 tries={}
 for _,s in ipairs(sets) do
  restore(originalAttrs);local m,co=setSupports(name,s)
  if co then
   local fit,changes=fix(name);m=select(name)
   if fit and valid(m) and capped(m) and m.netNoLeech<20 then shiftInt(name);m=select(name) end
   local r={supports=s,metrics=m,eligible=fit and ok(m),attrs=attrs()}
   tries[#tries+1]={supports=s,dps=m.TotalDPS,mana=m.netNoLeech,eligible=r.eligible}
   if r.eligible and (not best or m.TotalDPS>best.metrics.TotalDPS) then best=r end
  end
 end
 if best then
  restore(best.attrs);local m,co=setSupports(name,best.supports);assert(co)
  local fit=fix(name);assert(fit);best.metrics=select(name);assert(ok(best.metrics))
 else restore(originalAttrs);setSupports(name,original);fix(name) end
 return best,tries
end
local function prepare(id)
 if dagger(id) then
  activate("Viper Strike",20)
  local m,co=setSupports("Viper Strike",{"Chaos Attunement","Close Combat II","Efficiency II","Heft","Rapid Attacks II"});assert(co)
  quality("Blade of Night",20);quality("Viper Strike",20)
 end
 -- Avoid unused active groups imposing requirements; preserve implicit skills.
 local name=bossName(id)
 local fit=fix(name);if not fit then return nil end
 return select(name)
end
local function configNeutral()
 setConfig({enemyIsBoss="Pinnacle",enemyLevel=82,enemyDistance=20,conditionEnemyShocked=false,conditionShockEffect=0,multiplierRage=0,conditionEnemyIntimidated=false,bannerPlanted=false,bannerValour=0,conditionInStealth=false,conditionEnemyBlinded=false,parryActive=false,conditionKilledRecently=false,windDancerStacks=0,conditionLowMana=false,multiplierWitheredStackCount=0})
end
for _,id in ipairs(selected) do if include(id) then
 local okBuild,e=xpcall(function()
  local name=bossName(id);local kind=dagger(id) and "dagger" or "dual"
  local cases={}
  -- G2: unchanged weapon, fresh balanced armour and matching ordinary jewellery.
  for _,mode in ipairs({"es","hybrid"}) do
   for _,dmg in ipairs({"PhysicalDamage","LightningDamage"}) do cases[#cases+1]={tier="G2",weapon="matched",armour=mode,cap=70,dmg=dmg} end
  end
  -- G3: compare +levels/crit at the same cap, both armour types and ring damage.
  for _,w in ipairs({"top-crit","top-level"}) do
   for _,mode in ipairs({"es","hybrid"}) do
    for _,dmg in ipairs({"PhysicalDamage","LightningDamage"}) do cases[#cases+1]={tier="G3",weapon=w,armour=mode,cap=85,dmg=dmg} end
   end
  end
  local best={}
  for _,c in ipairs(cases) do
   reset(id);configNeutral()
   if c.weapon~="matched" then equip(getWeapon(kind,c.weapon).items) end
   equip(getArmour(c.armour,c.cap).items);equip(getJewelry(c.cap,c.dmg,true).items)
   local m=prepare(id)
   if m then
    -- First try simple mana correction, only optimize more supports for viable gear.
    local b,tries=tune(name,{"Efficiency II"})
    local r={id=id,case="integrated",gear=c,valid=b~=nil,metrics=b and b.metrics or select(name),tries=tries}
    if b then
     r.supports=b.supports
     if dagger(id) then
      local map=select("Blade of Night")
      if not ok(map) then
       local mb,mt=tune("Blade of Night",{"Efficiency II"})
       map=mb and mb.metrics or select("Blade of Night")
       r.mapTries=mt
      end
      r.map=map
      r.metrics=select(name)
      r.valid=ok(map) and ok(r.metrics)
     end
    end
    report[#report+1]=r
    if r.valid then
     local key=c.tier.."-"..c.armour
     -- Select highest direct DPS subject to full resource and resist caps.
     if not best[key] or r.metrics.TotalDPS>best[key].metrics.TotalDPS then
      r.file=save("V10-"..id.."-"..key)
      best[key]=r
     end
    end
    print("INTEGRATE10",id,c.tier,c.weapon,c.armour,c.dmg,r.valid,r.metrics.TotalDPS,r.metrics.netNoLeech,r.metrics.PhysicalMaximumHitTaken)
   else
    report[#report+1]={id=id,case="integrated",gear=c,valid=false,error="attribute fit failed"}
   end
  end
  picks[id]=best
  print("INTEGRATE10_DONE_ID",id)
 end,debug.traceback)
 if not okBuild then errors[#errors+1]={id=id,error=tostring(e)};print("INTEGRATE10_ERROR",id,e) end
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/integrate-v10-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=report,picks=picks,errors=errors},{indent=true}).."\n")
print("INTEGRATE10_DONE",#report,#errors)
