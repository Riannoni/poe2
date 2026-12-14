local results={}
for _,kind in ipairs({"dual","sword"}) do
 for _,c in ipairs(configurations) do
  setup(basePath(kind),c.tag,false)
  local ok,actual=pcall(setAsc,c.asc,c.ids)
  if not ok then
   results[#results+1]={kind=kind,tag=c.tag,asc=c.asc,error=tostring(actual)}
   print("WITCH_ASC_ERROR",kind,c.tag,actual)
  else
   local m=select("Charged Slash");local changes,req=fix();m=select("Charged Slash")
   local low
   local conf=build.configTab;local input=conf.configSets[conf.activeConfigSetId].input
   input.conditionLowMana=true;conf:BuildModList();low=select("Charged Slash")
   input.conditionLowMana=false;conf:BuildModList();select("Charged Slash")
   local r={kind=kind,tag=c.tag,asc=c.asc,nodes=actual,changes=changes,valid=req and valid(m),normal=m,lowMana=low,skills={}}
   local path="V05-"..kind.."-"..c.tag.."-matched.xml"
   write("/out/"..path,assert(build:SaveDB(c.tag.." "..kind)));r.file=path
   print("WITCH_MATCH",kind,c.tag,r.valid,m.TotalDPS,m.netNoLeech,m.netLifeNoLeech,m.netLife,m.PhysicalMaximumHitTaken,m.TotalEHP,low.TotalDPS)
   results[#results+1]=r
  end
 end
end
write("/out/witch-baseline-v05.json",json.encode({results=results},{indent=true}).."\n")
