local cases=assert(json.decode(read("/out/witch-bases-v05.json"))).cases
local results,picks={},{}
local filter=os.getenv("LAB_VARIANTS") or ""
for _,kind in ipairs({"dual","sword"}) do if filter=="" or filter==kind then
 local best
 for _,c in ipairs(cases) do if c.kind==kind then
  setup("/out/V05-"..kind.."-lich-conduit-optimized.xml","Lich "..kind,false)
  local warnings=equip(c.items)
  select("Charged Slash");local shifts,ok=fix()
  local m=select("Charged Slash");local r={kind=kind,base=c.base,metrics=m,changes=shifts,warnings=warnings}
  r.valid=ok and valid(m) and capped(m) and #warnings==0 and m.netNoLeech>=20
  results[#results+1]=r
  print("BASE_V05",kind,c.base,r.valid,m.TotalDPS,m.netNoLeech,m.PhysicalMaximumHitTaken)
  if r.valid and (not best or m.TotalDPS>best.metrics.TotalDPS) then
   best=r;local f="V05-"..kind.."-lich-conduit-best-base.xml";write("/out/"..f,assert(build:SaveDB("Lich "..kind.." "..c.base)));r.file=f
  end
 end end
 assert(best);picks[kind]=best
 print("BASE_PICK",kind,best.base,best.metrics.TotalDPS,best.metrics.netNoLeech)
end end
write("/out/witch-bases-sweep-v05-"..(filter=="" and "all" or filter)..".json",json.encode({results=results,picks=picks},{indent=true}).."\n")
