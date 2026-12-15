local inputs=json.decode(read('/out/selected-inputs-v13.json'));local rows,errors={},{}
local function scalars(t) local r={};for k,v in pairs(t or {}) do if type(v)=='number' and v==v and math.abs(v)<math.huge or type(v)=='string' or type(v)=='boolean' then r[tostring(k)]=v end end;return r end
for _,rec in ipairs(inputs) do
 local ok,err=xpcall(function()
  loadBuildFromXML(read(rec.path),rec.id..' '..rec.mode);frame();select(rec.main)
  local r={id=rec.id,mode=rec.mode,baseProfile=rec.baseProfile,main=rec.main,level=build.characterLevel,metrics=snap(),points=count(),items={},skills={},tree={}}
  for slot,it in pairs(build.calcsTab.mainEnv.player.itemList or {}) do r.items[#r.items+1]={slot=slot,name=it.name,base=it.base and it.base.name,rarity=it.rarity,quality=it.quality,runes=it.runes,requirements=scalars(it.requirements),raw=it:BuildRaw()} end
  table.sort(r.items,function(a,b)return a.slot<b.slot end)
  for i,g in ipairs(build.skillsTab.socketGroupList or {}) do if g.gemList[1] then
   local x={index=i,enabled=g.enabled~=false,source=g.source,gems={}}
   for _,gem in ipairs(g.gemList) do x.gems[#x.gems+1]={name=gem.nameSpec,level=gem.level,quality=gem.quality,qualityId=gem.qualityId,corrupted=gem.corrupted,corruptLevel=gem.corruptLevel,enabled=gem.enabled~=false,reqLevel=gem.reqLevel,reqStr=gem.reqStr,reqDex=gem.reqDex,reqInt=gem.reqInt} end
   r.skills[#r.skills+1]=x
  end end
  for id,n in pairs(build.spec.allocNodes) do r.tree[#r.tree+1]={id=id,name=n.dn or n.name,type=n.type,ascendancy=n.ascendancyName,x=n.x,y=n.y,stats=n.sd,allocMode=n.allocMode} end
  table.sort(r.tree,function(a,b)return a.id<b.id end)
  rows[#rows+1]=r;print('EVIDENCE13',rec.id,rec.mode,r.metrics.TotalDPS)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,mode=rec.mode,error=err} end
end
write('/out/selected-evidence-v13.json',json.encode({engineCommit='3d6df1a6600976d50131baa5698e606f31e51db5',results=rows,errors=errors},{indent=true})..'\n');if #errors>0 then os.exit(1) end
