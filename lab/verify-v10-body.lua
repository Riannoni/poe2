local selected={"MM-07B","MM-01B","MM-03B","MM-02A","MM-06B"}
local files={"final-v10-MM-01B_MM-02A.json","final-v10-MM-03B.json","final-v10-MM-06B_MM-07B.json"}
local profiles={}
for _,p in ipairs(files) do
 for _,r in ipairs(assert(json.decode(read("/out/"..p))).results) do profiles[r.id]=r end
end
for _,r in ipairs(assert(json.decode(read("/out/recheck-v10-MM-03B.json"))).results) do profiles[r.id].profiles.standard=r.profiles.standard end
local results={}
for _,id in ipairs(selected) do if include(id) then
 for _,mode in ipairs({"standard","boss"}) do
  local p=profiles[id].profiles[mode];assert(p.valid and p.file)
  loadBuildFromXML(read("/out/"..p.file),id);frame()
  local n=dagger(id) and "Viper Strike" or mainName(id)
  local m=select(n)
  local a,b=build.spec:CountAllocNodes()
  assert(a==110 and b==8)
  for _,k in ipairs({"TotalDPS","ManaRegenRecovery","ManaPerSecondCost","PhysicalMaximumHitTaken","TotalEHP","SpiritUnreserved"}) do assert(math.abs(m[k]-p.base[k])<.001,id.." "..mode.." "..k.." mismatch") end
  assert(valid(m) and m.FireResist>=75 and m.ColdResist>=75 and m.LightningResist>=75 and m.ChaosResist>=75 and m.HitChance>=99 and m.netNoLeech>=20)
  local groups={}
  for _,g in ipairs(build.skillsTab.socketGroupList) do
   if g.enabled~=false and g.gemList[1] then
    local s={};for _,x in ipairs(g.gemList) do if x.enabled~=false then s[#s+1]={name=x.nameSpec,level=x.level,quality=x.quality} end end
    groups[#groups+1]={source=g.source,gems=s}
   end
  end
  results[#results+1]={id=id,mode=mode,file=p.file,metrics=m,points={ordinary=a,asc=b},groups=groups}
  print("VERIFY10",id,mode,m.TotalDPS,m.netNoLeech,m.SpiritUnreserved,a,b)
 end
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/verify-v10-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=results},{indent=true}).."\n")
print("VERIFY10_DONE",#results)
