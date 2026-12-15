-- Original author files are immutable inputs. These are native diagnostics,
-- not budget-normalized rankings, gameplay TTK, or silent repairs of donors.
local inputs=json.decode(read('/out/community-inputs-v13.json'));local rows,errors={},{}
local function scalar(t)
 local r={};for k,v in pairs(t or {}) do if type(k)=='string' and (type(v)=='number' and v==v and math.abs(v)<math.huge or type(v)=='boolean' or type(v)=='string') then r[k]=v end end;return r
end
local function diagnostic(rec,kind,changes)
 loadBuildFromXML(read('/out/community/'..rec.file),rec.name..' '..kind);frame()
 if changes then setConfig(changes) end
 local selectedGroup=build.mainSocketGroup;local originalMain=snap();local cfg,input=config()
 local report={id=rec.id,name=rec.name,variant=kind,source=rec.source,sourceFile=rec.file,sourceRole=rec.role,normalization=changes or {},
  character={level=build.characterLevel,className=build.spec.curClassName,ascendancy=build.spec.curAscendClassName},points=count(),main=originalMain,config=scalar(input),effectiveConfig=scalar(build.calcsTab.mainEnv.configInput),groups={},requirements={},itemWarnings={}}
 local m=originalMain
 for _,g in ipairs(build.skillsTab.socketGroupList or {}) do if g.enabled~=false then
  for _,v in ipairs(g.gemList or {}) do if v.enabled~=false and not (v.fromItem or v.fromTree or v.fromNode or g.source) then
   local issues={};if not v.gemData then issues[#issues+1]='unknown gem' end
   if not v.reqLevel or v.reqLevel>build.characterLevel then issues[#issues+1]='level' end
   for _,s in ipairs({'Str','Dex','Int'}) do if (v['req'..s] or 0)>(m[s] or 0) then issues[#issues+1]=s end end
   if #issues>0 then report.requirements[#report.requirements+1]={gem=v.nameSpec,issues=issues,required={level=v.reqLevel,Str=v.reqStr,Dex=v.reqDex,Int=v.reqInt},actual={level=build.characterLevel,Str=m.Str,Dex=m.Dex,Int=m.Int},weaponSet1=g.enabledInWeaponSet1,weaponSet2=g.enabledInWeaponSet2} end
  end end
 end end
 for slot,it in pairs(build.calcsTab.mainEnv.player.itemList or {}) do
  if it.base then
   local req=it.requirements or {};local issues={}
   if req.level and req.level>build.characterLevel then issues[#issues+1]='level' end
   for _,s in ipairs({'Str','Dex','Int'}) do local v=req[s:lower()];if v and v>(m[s] or 0) then issues[#issues+1]=s end end
   if #issues>0 then report.requirements[#report.requirements+1]={slot=slot,issues=issues,required=scalar(req)} end
   for _,v in ipairs(it.explicitModLines or {}) do if v.extra or not v.modList then report.itemWarnings[#report.itemWarnings+1]={slot=slot,line=v.line,unparsed=v.extra} end end
  end
 end
 build.skillsTab:UpdateGlobalGemCountAssignments();report.skillSlots={used=GlobalGemAssignments.GemGroupCount,limit=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'SkillSlots')}
 for i,g in ipairs(build.skillsTab.socketGroupList) do if g.enabled~=false and g.gemList[1] then
  local gr={name=g.gemList[1].nameSpec,source=g.source,gems={},effects={}}
  for _,v in ipairs(g.gemList) do if v.enabled~=false then gr.gems[#gr.gems+1]={name=v.nameSpec,level=v.level,quality=v.quality} end end
  for j,a in ipairs(g.displaySkillList or {}) do
   build.mainSocketGroup=i;g.mainActiveSkill=j;frame();local actual=build.calcsTab.mainEnv.player.mainSkill;local out=scalar(build.calcsTab.mainOutput)
   gr.effects[#gr.effects+1]={name=actual.activeEffect.grantedEffect.name,id=actual.activeEffect.grantedEffect.id,metrics=out,infoMessage=actual.infoMessage,infoTrigger=actual.infoTrigger,skillData=scalar(actual.skillData)}
  end
  report.groups[#report.groups+1]=gr
 end end
 report.scope='Native selected component and all active effects under explicit author settings. Requirements are diagnostics in the currently selected weapon set, not a proof that a swap-set item/gem is unusable in its own set. No source XML was repaired. Distinct resource costs and source conditions remain author-specific.'
 rows[#rows+1]=report;print('COMMUNITY13',rec.id,kind,report.character.level,originalMain.effect,originalMain.TotalDPS,#report.requirements,#report.itemWarnings,report.skillSlots.used)
end
for _,rec in ipairs(inputs) do
 for _,variant in ipairs({'author-original','same-encounter'}) do
  local ok,err=xpcall(function()diagnostic(rec,variant,variant=='same-encounter' and {enemyIsBoss='Pinnacle',enemyLevel=82,enemyDistance=20,resistancePenalty=-60} or nil)end,debug.traceback)
  if not ok then errors[#errors+1]={id=rec.id,variant=variant,error=err};print('COMMUNITY13_ERROR',rec.id,variant,tostring(err)) end
 end
end
write('/out/community-benchmark-v13.json',json.encode({engineCommit='3d6df1a6600976d50131baa5698e606f31e51db5',results=rows,errors=errors,limitation='Same encounter does not equal same budget, level, complete rotation, author buffs, character progression, or tested gameplay.'},{indent=true})..'\n')
if #errors>0 then os.exit(1) end
