local gear=assert(json.decode(read("/out/gear-v04.json"))).cases
local bases=assert(json.decode(read("/out/witch-bases-v05.json"))).cases
local baseReport=assert(json.decode(read("/out/witch-bases-sweep-v05-all.json")))
local results,picks,controls={},{},{}
local main="Charged Slash"
local function armourCase(label)
 local key=label:find("G3") and "armourES-G3" or "armourES-G2"
 local items={}
 for _,g in ipairs(gear) do if g.case==key then
  for _,it in ipairs(g.items) do
   if label:find("all") or label:find("body") and it.slot=="Body Armour" or label:find("helmet") and it.slot=="Helmet" then items[#items+1]=it end
  end
 end end
 return items
end
local function variantPath(kind)
 local tree=assert(json.decode(read("/out/witch-tree-v05-"..kind..".json"))).picks[kind]
 return "/out/"..tree.file,tree
end
for _,kind in ipairs({"dual","sword"}) do
 local src,tree=variantPath(kind)
 setup(src,"Lich "..kind,false)
 local baseName=baseReport.picks[kind].base
 for _,c in ipairs(bases) do if c.kind==kind and c.base==baseName then assert(#equip(c.items)==0);break end end
 select(main);local _,req=fix();assert(req)
 local baseline=select(main);assert(valid(baseline) and capped(baseline))
 local merged="V05-"..kind.."-lich-merged.xml"
 write("/out/"..merged,assert(build:SaveDB("Lich "..kind.." merged")))
 local armourRows={}
 local best
 for _,mode in ipairs({"control","body-G2","body-helmet-G2","all-G2","all-G3"}) do
  setup("/out/"..merged,"Lich "..kind,false)
  local warnings={}
  if mode~="control" then warnings=equip(armourCase(mode)) end
  select(main);local shifts,ok=fix()
  local m=select(main)
  local r={case=mode,metrics=m,changes=shifts,valid=ok and valid(m) and capped(m) and #warnings==0 and m.netNoLeech>=20,warnings=warnings}
  armourRows[#armourRows+1]=r
  print("DEF_V05",kind,mode,r.valid,m.TotalDPS,m.PhysicalMaximumHitTaken,m.TotalEHP,m.netNoLeech)
  -- A defensive alternative is saved even if it is not the damage pick.
  if r.valid and m.TotalDPS>=baseline.TotalDPS*.95 and (not best or m.PhysicalMaximumHitTaken>best.metrics.PhysicalMaximumHitTaken) then
   best=r;local f="V05-"..kind.."-lich-defensive.xml";write("/out/"..f,assert(build:SaveDB("Lich "..kind.." defensive")));r.file=f
  end
 end
 -- Do not silently downgrade damage/avoidance for a small phys max hit increase.
 setup("/out/"..merged,"Lich "..kind,false)
 local function cfg()
  local c=build.configTab;return c,c.configSets[c.activeConfigSetId].input
 end
 local c,input=cfg()
 input.windDancerStacks=0;c:BuildModList();local normal=select(main)
 input.windDancerStacks=3;c:BuildModList();local wind=select(main)
 input.windDancerStacks=0;input.conditionLowMana=true;c:BuildModList();local low=select(main)
 input.conditionLowMana=false;c:BuildModList();local unshocked=select(main)
 input.conditionEnemyShocked=true;input.conditionShockEffect=15;c:BuildModList();local shocked=select(main)
 input.conditionEnemyShocked=false;input.conditionShockEffect=nil;c:BuildModList();select(main)
 local states={normal=normal,wind3=wind,lowMana=low,shocked15=shocked}
 local actions={}
 for _,g in ipairs(build.skillsTab.socketGroupList) do
  if not g.source and g.gemList[1].nameSpec~="Wind Dancer" and g.gemList[1].nameSpec~="Ghost Dance" and g.gemList[1].nameSpec~="Time of Need" then
   local name=g.gemList[1].nameSpec;local m=select(name);actions[#actions+1]={name=name,metrics=m}
  end
 end
 select(main)
 local curses={};local chosen
 for _,name in ipairs({"Elemental Weakness","Despair","Enfeeble"}) do
  setup("/out/"..merged,"Lich "..kind,false)
  addSkill(name,20)
  local cast=setSupports(name,{"Efficiency II"})
  local changes,ok=fix()
  cast=select(name)
  local m=select(main)
  local r={name=name,cast=cast,metrics=m,changes=changes,valid=ok and valid(m) and capped(m) and m.netNoLeech>=20}
  curses[#curses+1]=r
  print("CURSE_V05",kind,name,r.valid,m.TotalDPS,m.PhysicalMaximumHitTaken,cast.ManaCost)
  if r.valid and (not chosen or m.TotalDPS>chosen.metrics.TotalDPS) then chosen=r end
 end
 -- Final baseline XML includes the manual curse disabled. A separate active-curse XML records its window.
 local finalFile="V05-"..kind.."-lich-final.xml"
 setup("/out/"..merged,"Lich "..kind,false);select(main)
 if chosen then
  addSkill(chosen.name,20);setSupports(chosen.name,{"Efficiency II"})
  local _,ok=fix();assert(ok)
  select(main);write("/out/V05-"..kind.."-lich-curse-window.xml",assert(build:SaveDB("Lich "..kind.." curse active")))
  local _,g=group(chosen.name);g.enabled=false;build.skillsTab:ProcessSocketGroup(g)
 end
 local final=select(main)
 assert(valid(final) and capped(final) and final.netNoLeech>=20)
 write("/out/"..finalFile,assert(build:SaveDB("Lich "..kind.." final")))
 setup("/out/"..finalFile,"Lich "..kind,false);local reload=select(main)
 assert(math.abs(final.TotalDPS-reload.TotalDPS)<.01)
 local a,b=build.spec:CountAllocNodes();assert(a==110 and b==8)
 local r={kind=kind,base=baseName,tree=tree.target,normal=reload,states=states,actions=actions,armour=armourRows,defensive=best,curses=curses,chosenCurse=chosen,file=finalFile}
 results[#results+1]=r;picks[kind]=r
 print("FINAL_V05",kind,baseName,reload.TotalDPS,reload.netNoLeech,reload.PhysicalMaximumHitTaken,reload.TotalEHP,chosen and chosen.name or "none",chosen and chosen.metrics.TotalDPS or 0)
 -- Matched weapon control: apply the same weapon fixture to the prior Chronomancer and Stormweaver.
 for _,id in ipairs(kind=="dual" and {"MM-03B","MM-06B"} or {"MM-03A","MM-06"}) do
  setup("/lab/pob/v0.4/"..id..".xml",id,false)
  for _,w in ipairs(bases) do if w.kind==kind and w.base==baseName then assert(#equip(w.items)==0);break end end
  select(main);local _,ok=fix();local m=select(main)
  controls[#controls+1]={id=id,kind=kind,base=baseName,metrics=m,valid=ok and valid(m) and capped(m)}
  print("MATCH_WEAPON_CONTROL",id,baseName,m.TotalDPS,m.netNoLeech,m.PhysicalMaximumHitTaken)
 end
end
write("/out/witch-final-v05.json",json.encode({results=results,picks=picks,controls=controls},{indent=true}).."\n")
