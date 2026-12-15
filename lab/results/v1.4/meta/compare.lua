-- Run from PoB/src with read-only mounts of lab and PoB, writable /out.
local function get(p) local f=assert(io.open(p));local buf=f:read("*a");f:close();return buf end
assert(loadstring(get('/lab/lab/common-v06.lua')..'\n'..[=[
local jobs=json.decode(read('/out/jobs.json'))
local rows,errors,swaps={},{},{}
local printf=ConPrintf
ConPrintf=function(msg,...) if not msg:match('minionTypes:') then printf(msg,...) end end
local function checkcase(j)
 newBuild()
 loadBuildFromXML(read(j.path),j.id..'-'..j.mode)
 local m=snap()
 if m.effect~=j.main then m=select(j.main,1,1) end
 local ge=build.calcsTab.mainEnv.player.mainSkill
 assert(m.effect==j.main and not ge.disableReason and not (ge.skillFlags and ge.skillFlags.disable),ge.disableReason or tostring(m.effect))
 local env=build.calcsTab.mainEnv
 local player=env.player
 local c,input=config()
 local r={id=j.id,mode=j.mode,owner=j.owner,metrics=m,points=count(),set=env.weaponSet,level=build.characterLevel,ascendancy=build.spec.curAscendClassName,problems={},gear={},config={},sha256=j.sha256,muted=j.muted,links=j.supports,originalSet=j.originalSet}
 assert(tostring(env.weaponSet)==j.activeSet,'wrong weapon set')
 for k,v in pairs(input) do if type(v)=='number' or type(v)=='string' or type(v)=='boolean' then r.config[k]=v end end
 if j.mode~='source' then
  assert(c.enemyLevel==82 and input.enemyIsBoss=='Pinnacle' and input.enemyDistance==20 and input.resistancePenalty==-60, 'encounter not applied')
 end
 for slot,it in pairs(player.itemList or {}) do
  if it.base then
   if slot:match('Weapon') then r.gear[slot]={name=it.base.name,type=it.type,quality=it.quality} end
   local req=it.requirements or {}
   if req.level and req.level>r.level then table.insert(r.problems,slot..' level') end
   for _,s in ipairs({'Str','Dex','Int'}) do
    if (req[s:lower()..'Mod'] or 0)>(m[s] or 0) then table.insert(r.problems,slot..' '..s) end
   end
   for _,kind in ipairs({'explicitModLines','runeModLines'}) do
    for _,v in ipairs(it[kind] or {}) do
     if not v.bonded and not v.disabled and (v.extra or not v.modList or #v.modList==0) then table.insert(r.problems,slot..' parse '..tostring(v.line)) end
    end
   end
  end
 end
 for _,s in ipairs({'Str','Dex','Int'}) do if (m['Req'..s] or 0)>(m[s] or 0) then table.insert(r.problems,s..' missing') end end
 for _,g in ipairs(build.skillsTab.socketGroupList or {}) do
  local enabled=({g.enabledInWeaponSet1,g.enabledInWeaponSet2,g.enabledInWeaponSet3})[env.weaponSet]
  if g.enabled~=false and enabled~=false and not g.source then
   for _,v in ipairs(g.gemList or {}) do if v.enabled~=false and not(v.fromItem or v.fromTree or v.fromNode) then
    if not v.gemData then table.insert(r.problems,'unknown '..v.nameSpec) end
    if not v.reqLevel or v.reqLevel>r.level then table.insert(r.problems,'level '..v.nameSpec) end
    for _,s in ipairs({'Str','Dex','Int'}) do if (v['req'..s] or 0)>(m[s] or 0) then table.insert(r.problems,v.nameSpec..' '..s) end end
   end end
  end
 end
 if (m.SpiritUnreserved or -1)<0 then table.insert(r.problems,'Spirit') end
 local _,mainGroup=group(j.main)
 r.gemLevel=mainGroup.gemList[1].level
 local effective={}
 for _,e in ipairs(ge.effectList or {}) do if e.grantedEffect.support then effective[e.grantedEffect.name]=true end end
 for _,name in ipairs(j.supports) do if not effective[name] then table.insert(r.problems,'unsupported '..name) end end
 r.supports=effective
 table.sort(r.problems)
 rows[#rows+1]=r
 write('/out/current.json',json.encode({results=rows,errors=errors,swaps=swaps}))
 print('ROW',j.id,j.mode,r.level,m.TotalDPS,m.PhysicalMaximumHitTaken,#r.problems,os.clock());io.flush()
 if j.owner=='local' and j.id:find('practical90') then
  for _,donor in ipairs(jobs) do
   if donor.owner=='external' and donor.mode=='matched' and donor.main==j.main then
    local x,all=setSupports(j.main,donor.supports)
    local lineage={}
    build.skillsTab:UpdateGlobalGemCountAssignments()
    local cap=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'MaxLineageCount')
    for k,item in pairs(GlobalGemAssignments) do
     if type(item)=='table' and item.support and item.lineage and item.count>cap then lineage[#lineage+1]=k end
    end
    table.sort(lineage)
    swaps[#swaps+1]={id=j.id,donor=donor.id,TotalDPS=x.TotalDPS,baseline=m.TotalDPS,netNoLeech=x.netNoLeech,
      supported=all,validSnapshot=not not valid(x),lineageIssues=lineage}
   end
  end
 end
end
table.sort(jobs,function(a,b) if a.mode~=b.mode then return a.mode<b.mode end;return a.id<b.id end)
for _,j in ipairs(jobs) do
 local ok,err=xpcall(function() checkcase(j) end,debug.traceback)
 if not ok then errors[#errors+1]={id=j.id,mode=j.mode,message=tostring(err)};print('ERR',j.id,j.mode,err) end
end
write('/out/meta.json',json.encode({engine='3d6df1a6600976d50131baa5698e606f31e51db5',results=rows,errors=errors,swaps=swaps}))
if #errors>0 then os.exit(1) end
]=],'compare'))()

