local results,picks={},{}
local filter=os.getenv("LAB_VARIANTS") or ""
local main="Charged Slash"
local offensive=assert(json.decode(read("/out/offence-v04.json"))).cases
local gear=assert(json.decode(read("/out/gear-v04.json"))).cases
local rings=assert(json.decode(read("/out/gear-v05.json"))).rings
local function supportChoices()
 return {
  {"Close Combat II","Efficiency II","Elemental Armament II","Lightning Mastery","Rapid Attacks II"},
  {"Chaos Attunement","Close Combat II","Elemental Armament II","Lightning Mastery","Rapid Attacks II"},
  {"Chaos Attunement","Close Combat II","Elemental Armament II","Rapid Attacks II","Supercritical"},
  {"Chaos Attunement","Close Combat II","Elemental Armament II","Rapid Attacks II","Elemental Penetration"},
  {"Chaos Attunement","Close Combat II","Elemental Armament II","Rapid Attacks II","Heft"},
  {"Chaos Attunement","Close Combat II","Elemental Armament II","Lightning Mastery","Supercritical"},
  {"Chaos Attunement","Close Combat II","Elemental Armament II","Efficiency II","Rapid Attacks II"},
  {"Chaos Attunement","Close Combat II","Lightning Mastery","Rapid Attacks II","Supercritical"},
  {"Chaos Attunement","Close Combat II","Lightning Mastery","Rapid Attacks II","Heft"},
  {"Chaos Attunement","Close Combat II","Elemental Armament II","Lightning Mastery","Elemental Penetration"},
  {"Close Combat II","Efficiency II","Elemental Armament II","Lightning Mastery","Life Leech II"},
  {"Close Combat II","Efficiency II","Elemental Armament II","Rapid Attacks II","Life Leech II"},
  {"Chaos Attunement","Close Combat II","Efficiency II","Elemental Armament II","Life Leech II"},
  {"Close Combat II","Efficiency II","Elemental Armament II","Rapid Attacks II","Supercritical"},
  {"Close Combat II","Efficiency II","Elemental Armament II","Lightning Mastery","Elemental Penetration"},
  {"Chaos Attunement","Close Combat II","Efficiency II","Elemental Armament II","Lightning Mastery"},
 }
end
local function ids(name)
 local out={}
 for id,n in pairs(build.spec.allocNodes) do if n.isAttribute and (n.dn==name or n.name==name) then out[#out+1]=id end end
 table.sort(out);return out
end
local function change(id,name)
 build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,name)))
end
local function saveResult(r)
 local key=r.kind.."-"..r.tag
 local old=picks[key]
 if r.eligible and (not old or r.metrics.TotalDPS>old.metrics.TotalDPS+.01 or math.abs(r.metrics.TotalDPS-old.metrics.TotalDPS)<.01 and r.metrics.PhysicalMaximumHitTaken>old.metrics.PhysicalMaximumHitTaken) then
  local path="V05-"..key.."-optimized.xml"
  write("/out/"..path,assert(build:SaveDB(key.." optimized")));r.file=path;picks[key]=r
 end
end
local function assess(kind,c,variant,sups,compatible,stage,swaps)
 local m=select(main);local r={kind=kind,tag=c.tag,gear=variant,supports=sups,metrics=m,compatible=compatible,stage=stage,swaps=swaps}
 r.eligible=compatible and valid(m) and capped(m) and m.netNoLeech>=20 and (c.asc~="Blood Mage" or m.netLife>=20)
 r.lifeConditional=c.asc=="Blood Mage" and m.netLifeNoLeech<0
 results[#results+1]=r;saveResult(r);return r
end
for _,kind in ipairs({"dual","sword"}) do
 if filter=="" or filter==kind then
 for _,c in ipairs(configurations) do if c.tag=="lich-conduit" or c.tag=="lich-curse" or c.tag=="blood-defence" or c.tag=="infernal-defence" then
  local tag=c.tag;local key=kind.."-"..tag
  -- Same normal tree, class and ascendancy as matched baseline. Keep Spirit loadout.
  local variants={"matched"}
  if kind=="dual" then variants[#variants+1]="level-weapons" end
  if c.asc=="Blood Mage" then
   variants[#variants+1]="leech-rings"
   if kind=="dual" then variants[#variants+1]="level-weapons-leech-rings" end
  end
  for _,variant in ipairs(variants) do
   setup("/out/V05-"..kind.."-"..tag.."-matched.xml",tag,false)
   if variant:find("level%-weapons") then
    for _,x in ipairs(offensive) do if x.kind=="dual" and x.case=="level-flat-regen-amulet" then
     local w={};for _,it in ipairs(x.items) do if it.slot=="Weapon 1" or it.slot=="Weapon 2" then w[#w+1]=it end end
     assert(#w==2 and #equip(w)==0);break
    end end
   end
   if variant:find("leech%-rings") then assert(#equip(rings)==0) end
   select(main);local _,req=fix()
   local top
   for _,sups in ipairs(supportChoices()) do
    local m,ok=setSupports(main,sups)
    local r=assess(kind,c,variant,sups,ok and req,"supports",{})
    if r.eligible and (not top or r.metrics.TotalDPS>top.metrics.TotalDPS) then top=r end
   end
   -- Keep the best support combination for this specific gear; explore Strength/Intelligence swaps.
   if top then
    setSupports(main,top.supports)
    for _,pair in ipairs({{"Intelligence","Strength"},{"Strength","Intelligence"},{"Dexterity","Strength"},{"Dexterity","Intelligence"}}) do
     local list=ids(pair[1]);local used={}
     for n=1,math.min(8,#list) do
      change(list[n],pair[2]);used[#used+1]=list[n];build.spec:BuildAllDependsAndPaths()
      local copy={};for _,id in ipairs(used) do copy[#copy+1]=id end
      assess(kind,c,variant,top.supports,true,"attributes",{from=pair[1],to=pair[2],ids=copy})
     end
     for _,id in ipairs(used) do change(id,pair[1]) end;build.spec:BuildAllDependsAndPaths();frame()
    end
   end
  end
  local best=picks[key]
  if best then print("WITCH_OPT_PICK",kind,tag,best.gear,best.metrics.TotalDPS,best.metrics.netNoLeech,best.metrics.netLife,best.metrics.PhysicalMaximumHitTaken,best.metrics.TotalEHP,table.concat(best.supports,"+"))
  else print("WITCH_OPT_REJECT",kind,tag) end
 end end end
end
write("/out/witch-opt-v05-"..(filter=="" and "all" or filter)..".json",json.encode({results=results,picks=picks},{indent=true}).."\n")
