local fixtures=assert(json.decode(read("/out/gear-v06.json"))).cases
local function reset(id)
 loadBuildFromXML(read("/out/V09-"..id.."-matched.xml"),id);frame();select(mainName(id))
end
local function kind(id)
 return dagger(id) and "dagger" or (id=="MM-03A" or id=="MM-07A") and "sword" or "dual"
end
local function equip(items)
 local warnings={}
 for _,it in ipairs(items) do
  local x=new("Item"):Item(it.raw);assert(x.base,it.base)
  for _,m in ipairs(x.explicitModLines) do if m.extra or not m.modList or #m.modList==0 then warnings[#warnings+1]=m.line end end
  build.itemsTab:AddItem(x,true);assert(build.itemsTab.slots[it.slot],it.slot):SetSelItemId(x.id)
 end
 frame();return warnings
end
local function tryFit(name,s)
 local m,co=setSupports(name,s)
 if not co then return false,m end
 local ok,changes=fix(name);m=select(name);return ok and eligible(m),m,changes
end
local function optimizeResource(name)
 local s=supList(name);local m=select(name);local best
 if eligible(m) then return true,m,s end
 local old=attrs()
 for i=1,#s do
  local a={};local seen={};local dup=false
  for j,x in ipairs(s) do local n=j==i and "Efficiency II" or x;a[j]=n;if seen[n] then dup=true end;seen[n]=true end
  if not dup then restore(old);local fit,p=tryFit(name,a)
   if fit and (not best or p.TotalDPS>best.metrics.TotalDPS) then best={supports=a,metrics=p} end
  end
 end
 restore(old)
 if best then local ok,m=tryFit(name,best.supports);return ok,m,best.supports end
 setSupports(name,s);fix(name);return false,select(name),s
end
for _,id in ipairs(ids) do if include(id) then
 local ok,e=xpcall(function()
  reset(id);local main=mainName(id);local control=select(main);row(id,"payoff-control",control)
  -- A real second boss skill, not summed with Blade of Night.
  if dagger(id) then
   activate("Viper Strike",20)
   local s={"Chaos Attunement","Close Combat II","Efficiency II","Heft","Rapid Attacks II"}
   local fit,v=tryFit("Viper Strike",s)
   row(id,"viper-baseline",v,{supports=s,fit=fit,poison=v.PoisonDPS})
   if fit then local p=save("V09-"..id.."-viper");report[#report].file=p end
   quality("Viper Strike",20);row(id,"viper-quality20",select("Viper Strike"))
  else
   local earth=supList("Earthrend");earth[#earth+1]="Galvanising Blades II"
   local m,co=setSupports("Earthrend",earth)
   if co and valid(m) then
    for _,n in ipairs({0,3,5}) do setConfig({multiplierBuriedBladesInPresence=n});row(id,"galvanising-"..n,select(main),{supports=earth}) end
   end
   -- The exact Chronomancer donor main supports, tested as separate conditional variant.
   reset(id)
   local donor={"Living Lightning II","Stoicism II","Elemental Armament II","Lightning Attunement","Ancestral Call II"}
   local fit,m=tryFit(main,donor)
   for _,t in ipairs({0,5,10}) do setConfig({stoicismSeconds=t});row(id,"donor-stoicism-"..t,select(main),{supports=donor,fit=fit}) end
  end
  -- Same legal G3 weapon fixtures as v0.6, now with the improved links.
  for _,f in ipairs(fixtures) do if f.kind==kind(id) and (f.case=="top-crit" or f.case=="top-level") then
   reset(id)
   local attack=main
   if dagger(id) then activate("Viper Strike",20);setSupports("Viper Strike",{"Chaos Attunement","Close Combat II","Efficiency II","Heft","Rapid Attacks II"});attack="Viper Strike" end
   local warnings=equip(f.items);fix(attack)
   local fit,m,s=optimizeResource(attack)
   local r=row(id,"weapon-"..f.case,m,{skill=attack,supports=s,warnings=warnings,fit=fit})
   if r.valid and #warnings==0 and fit then r.file=save("V09-"..id.."-"..f.case) end
  end end
  print("PAYOFF09",id)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=id,error=tostring(e)};print("PAYOFF09_ERROR",id,e) end
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/payoff-v09-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=report,errors=errors},{indent=true}).."\n")
print("PAYOFF09_DONE",#report,#errors)
if #errors>0 then os.exit(1) end
