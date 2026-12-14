local fixtures=assert(json.decode(read("/out/melee-defence-v09.json"))).cases
local function reset(id)
 local p="/out/V09-"..id.."-matched.xml"
 local f=io.open(p);if f then local raw=f:read("*a");f:close();loadBuildFromXML(raw,id);frame()
 else setupBoost(id) end
 select(mainName(id))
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
local function pointCount()local a,b=build.spec:CountAllocNodes();assert(b==8);return a end
local function protected(n)
 local nm=(n.dn or n.name or ""):lower()
 return n.ascendancyName or n.type=="ClassStart" or n.type=="AscendClassStart" or n.type=="Keystone" or n.type=="Socket" or n.type=="Mastery" or n.isAttribute or n.isMultipleChoice or n.isMultipleChoiceOption or n.isMultipleChoiceVariant or n.variantRequirement or n.unlockConstraint or nm:find("shade",1,true) or nm:find("darkness",1,true) or nm:find("ambush",1,true)
end
local function keystone(id)
 reset(id);local main=mainName(id);local base=select(main);local spec=build.spec
 local target=assert(spec.nodes[59451]);local npath=target.path and #target.path or 999
 local rec={id=id,path=npath,removed={},base=base}
 if npath>12 then rec.error="too many points for bounded test";return rec end
 local old=attrs();local keep={}
 for _,n in ipairs(target.path) do keep[n.id]=true end
 spec:AllocNode(target);assert(target.alloc);restore(old)
 for id,n in pairs(spec.allocNodes) do if n.isAttribute and not old[id] then spec:SwitchAttributeNode(id,assert(spec:GetAttributeIndexForNodeId(id,"Intelligence"))) end end
 spec:BuildAllDependsAndPaths();frame()
 -- Test a limited leaf pool. Reallocate exact node and preserve all current attributes.
 while pointCount()>110 do
  local leaves={}
  for nId,n in pairs(spec.allocNodes) do
   if not protected(n) and not keep[nId] then
    local linked=0;for _,l in ipairs(n.linked or {}) do if l.alloc then linked=linked+1 end end
    if linked==1 then leaves[#leaves+1]=nId end
   end
  end
  table.sort(leaves)
  local best
  for _,nId in ipairs(leaves) do
   local n=spec.nodes[nId];local prev=pointCount()
   spec:DeallocNode(n);frame();local m=snap()
   local score=m.TotalDPS/base.TotalDPS+.4*m.PhysicalMaximumHitTaken/base.PhysicalMaximumHitTaken+.25*m.TotalEHP/base.TotalEHP
   if pointCount()==prev-1 and valid(m) and capped(m) and m.netNoLeech>=0 and (not best or score>best.score) then best={id=nId,name=n.dn or n.name,score=score} end
   spec:AllocNode(n);frame();assert(pointCount()==prev)
  end
  if not best then rec.error="no valid leaf";return rec end
  spec:DeallocNode(spec.nodes[best.id]);frame();rec.removed[#rec.removed+1]=best
 end
 assert(pointCount()==110)
 local before=select(main)
 disable("Time of Need");activate("Withering Presence",15);setSupports("Withering Presence",{"Prolonged Duration II"})
 -- Explicit Withering Touch source on a secondary attack.
 local aux=dagger(id) and "Shadow Assault" or "Earthrend"
 local s=supList(aux);s[#s+1]="Withering Touch";local a,co=setSupports(aux,s)
 if not co then rec.error="Withering Touch unsupported";return rec end
 local fit,sh=fix(main)
 rec.attr=sh;rec.valid=fit;rec.preAura=before
 for _,stacks in ipairs({0,3,5,10}) do
  setConfig({multiplierWitheredStackCount=stacks});local m=select(main)
  row(id,"keystone-wither"..stacks,m,{path=npath,removed=rec.removed})
  rec["wither"..stacks]=m
 end
 setConfig({multiplierWitheredStackCount=0});local m=select(main)
 if eligible(m) then rec.file=save("V09-"..id.."-wither") end
 return rec
end
local trees={}
for _,id in ipairs(ids) do if include(id) then
 local ok,e=xpcall(function()
  reset(id);local main=mainName(id);local baseline=select(main)
  row(id,"matched-control",baseline)
  for _,f in ipairs(fixtures) do
   reset(id);local warnings=equip(f.items);local fit,sh=fix(main);local m=select(main)
   local r=row(id,"defence-"..f.mode.."-"..f.cap,m,{warnings=warnings,fit=fit,changes=sh})
   if #warnings==0 and fit and r.valid then r.file=save("V09-"..id.."-defence-"..f.mode.."-"..f.cap) end
  end
  -- Wither branch is costly; focus on the two dagger builds and chaos sword Lich.
  if dagger(id) or id=="MM-07B" then
   local yes,t=pcall(keystone,id);trees[#trees+1]=yes and t or {id=id,error=tostring(t)}
   if not yes then errors[#errors+1]={id=id,phase="keystone",error=tostring(t)} end
  end
  print("ADAPT09",id)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=id,error=tostring(e)};print("ADAPT09_ERROR",id,e) end
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/adapt-v09-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=report,trees=trees,errors=errors},{indent=true}).."\n")
print("ADAPT09_DONE",#report,#errors)
if #errors>0 then os.exit(1) end
