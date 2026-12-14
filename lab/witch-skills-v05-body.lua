local results={}
local filter=os.getenv("LAB_VARIANTS") or ""
for _,kind in ipairs({"dual","sword"}) do
 if filter=="" or (","..filter..","):find(","..kind..",",1,true) then
 for _,tag in ipairs({"lich-conduit","blood-defence","infernal-defence"}) do
  for _,name in ipairs({"Charged Slash","Cyclone","Perforate","Haemorrhage","Bloodied Blade","Gladiator's Prowess","Worldcutter","Blade Conduit","Skewer","Guillotine"}) do
   local r={kind=kind,tag=tag,skill=name}
   local ok,err=xpcall(function()
    setup("/out/V05-"..kind.."-"..tag.."-matched.xml",tag,false)
    if name~="Charged Slash" then addSkill(name,20) end
    local x,compatible=setSupports(name,{"Efficiency II","Close Combat II"})
    local shifts,req=fix();x=select(name)
    local idx,g=group(name);local sk=build.calcsTab.mainEnv.player.mainSkill
    local ge=sk.activeEffect.grantedEffect
    assert(ge.name==name or ge.baseTypeName==name, "wrong skill "..tostring(ge.name))
    r.metrics=x;r.compatible=compatible;r.valid=req and valid(x);r.changes=shifts;r.effect=ge.name
    r.label=ge.statSets and ge.statSets[1] and ge.statSets[1].label
    r.statSets={}
    for s=2,#(ge.statSets or {}) do
     local sm=select(name,s)
     r.statSets[#r.statSets+1]={index=s,label=ge.statSets[s].label,metrics=sm}
    end
    select(name)
    if r.valid and compatible then
     local f="V05-"..kind.."-"..tag.."-"..name:gsub("[^%w]+","-").."-2sup.xml"
     write("/out/"..f,assert(build:SaveDB(tag.." "..name)));r.file=f
    end
   end,debug.traceback)
   if not ok then r.error=tostring(err);print("WITCH_SKILL_ERROR",kind,tag,name,r.error:match("[^\n]+"))
   else local m=r.metrics;print("WITCH_SKILL",kind,tag,name,r.compatible,r.valid,m.TotalDPS,m.netNoLeech,m.netLife,m.Speed) end
   results[#results+1]=r
  end
 end end
end
write("/out/witch-skills-v05-"..(filter=="" and "all" or filter)..".json",json.encode({results=results},{indent=true}).."\n")
