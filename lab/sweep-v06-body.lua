local fixtures=assert(json.decode(read("/out/gear-v06.json"))).cases
local rows={}
local function kind(id)
 return dagger(id) and "dagger" or (id=="MM-03A" or id=="MM-07A") and "sword" or "dual"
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
local function fix(name)
 local changes={}
 local attrs={{"Strength","Str","ReqStr"},{"Dexterity","Dex","ReqDex"},{"Intelligence","Int","ReqInt"}}
 for n=1,80 do
  local m=select(name);local target,donor,surplus
  for _,a in ipairs(attrs) do
   local delta=m[a[2]]-(m[a[3]] or 0)
   if delta<0 and not target then target=a end
   if delta>=5 and (not surplus or delta>surplus) then donor=a;surplus=delta end
  end
  if not target then return changes,true end
  if not donor then return changes,false end
  local a={}
  for id,node in pairs(build.spec.allocNodes) do if node.isAttribute and (node.dn==donor[1] or node.name==donor[1]) then a[#a+1]=id end end
  table.sort(a);if #a==0 then return changes,false end
  build.spec:SwitchAttributeNode(a[1],assert(build.spec:GetAttributeIndexForNodeId(a[1],target[1])))
  build.spec:BuildAllDependsAndPaths();frame()
  changes[#changes+1]={id=a[1],from=donor[1],to=target[1]}
 end
 return changes,false
end
local function currentSupport(name)
 local _,g=group(name);local a={}
 for i=2,#g.gemList do a[#a+1]=g.gemList[i].nameSpec end
 return a
end
local function tuneMana(name)
 local orig=currentSupport(name);local best
 local m=select(name)
 if valid(m) and m.netNoLeech>=20 then return m,orig,true end
 local seen={};for _,x in ipairs(orig) do seen[x]=true end
 if seen["Efficiency II"] then return m,orig,false end
 for i=1,#orig do
  local a={};for j,x in ipairs(orig) do a[j]=(j==i and "Efficiency II" or x) end
  local m,ok=setSupports(name,a)
  if ok and valid(m) and m.netNoLeech>=20 and (not best or m.TotalDPS>best.m.TotalDPS) then best={m=m,supports=a} end
 end
 if best then local m,ok=setSupports(name,best.supports);return m,best.supports,ok end
 local m=setSupports(name,orig);return m,orig,false
end
local function summarize(id,c,extra)
 local name=mainName(id);local before=select(name)
 local shifts,ok=fix(name);local m=select(name)
 local tuned,sups,sustain=tuneMana(name)
 return {id=id,case=c,raw=m,original=before,tuned=tuned,supports=sups,sustainable=sustain,valid=ok and valid(tuned),changes=shifts,extra=extra}
end
for _,id in ipairs(ids) do if include(id) then
 local name=mainName(id)
 for _,f in ipairs(fixtures) do if f.kind==kind(id) then
  standard(id)
  local warnings=equip(f.items)
  local r=summarize(id,f.case,{warnings=warnings})
  rows[#rows+1]=r
  print("GEAR06",id,f.case,r.raw.TotalDPS,r.tuned.TotalDPS,r.tuned.netNoLeech,r.valid,#warnings)
 end end
 -- Gems and socket sensitivity with existing gear. Choose explicit stable subsets:
 -- retain efficiency, close combat, best other support(s) by native DPS.
 for _,n in ipairs({2,3,4,5}) do
  standard(id);local orig=currentSupport(name)
  local best
  local function combinations(start,a)
   if #a==n then
    local m,ok=setSupports(name,a)
    local sups={};for i,x in ipairs(a) do sups[i]=x end
    if ok and valid(m) and (not best or ((m.netNoLeech>=20 and 1 or 0)>(best.metrics.netNoLeech>=20 and 1 or 0)) or (m.netNoLeech>=20)==(best.metrics.netNoLeech>=20) and m.TotalDPS>best.metrics.TotalDPS) then best={metrics=m,supports=sups} end
    return
   end
   for i=start,#orig do a[#a+1]=orig[i];combinations(i+1,a);a[#a]=nil end
  end
  combinations(1,{})
  if best then rows[#rows+1]={id=id,case="sockets-"..n,tuned=best.metrics,supports=best.supports,sustainable=best.metrics.netNoLeech>=20,valid=true} end
 end
 for _,l in ipairs({16,18,20}) do
  standard(id)
  local _,g=group(name);g.gemList[1].level=l;build.skillsTab:ProcessSocketGroup(g)
  local r=summarize(id,"gem-"..l);rows[#rows+1]=r
 end
 standard(id);local _,g=group(name);g.gemList[1].quality=20;build.skillsTab:ProcessSocketGroup(g)
 local r=summarize(id,"gem-quality20");rows[#rows+1]=r
 print("SWEEP06_DONE",id,#rows)
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/sweep-v06-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=rows},{indent=true}).."\n")
