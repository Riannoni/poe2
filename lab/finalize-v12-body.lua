local inputs=assert(json.decode(read('/out/final-inputs.json')))
local rows,errors={},{}
local function scalars(t)
 local r={};for k,v in pairs(t or {}) do
  if type(v)=='number' and v==v and math.abs(v)<math.huge or type(v)=='string' or type(v)=='boolean' then r[tostring(k)]=v end
 end;return r
end
local function detailed()
 local o=assert(build.calcsTab.mainOutput);local env=assert(build.calcsTab.mainEnv)
 local a=assert(env.player.mainSkill);local m=snap()
 for _,k in ipairs({'EnergyShieldLeechRateTotal','EnergyShieldLeechRate','LifeLeechRateTotal','LifeOnHit','ManaOnHit','CastTime','Duration','Cooldown','EffectiveMovementSpeedMod','ManaRegen','EnergyShieldRecoveryRateMod'}) do if type(o[k])=='number' then m[k]=o[k] end end
 return {metrics=m,mainHand=scalars(o.MainHand),offHand=scalars(o.OffHand),skillData=scalars(a.skillData),skillFlags=scalars(a.skillFlags),cannotShock=a.skillModList:Flag(nil,'CannotShock'),minion=env.minion and scalars(env.minion.output) or nil}
end
local function fresh(rec)
 loadBuildFromXML(read(rec.path),rec.id..' '..rec.mode);frame()
 return select(rec.main,rec.effect or 1,rec.stat or 1)
end
local function gear()
 local r={}
 for slot,it in pairs(build.calcsTab.mainEnv.player.itemList or {}) do
  r[#r+1]={slot=slot,name=it.name,base=it.base and it.base.name,rarity=it.rarity,quality=it.quality,runes=it.runes,requirements=scalars(it.requirements),raw=it:BuildRaw()}
 end
 table.sort(r,function(a,b)return a.slot<b.slot end);return r
end
local function skills()
 local r={}
 for i,g in ipairs(build.skillsTab.socketGroupList or {}) do if g.gemList[1] then
  local x={index=i,enabled=g.enabled~=false,source=g.source,gems={}}
  for _,gem in ipairs(g.gemList) do
   x.gems[#x.gems+1]={name=gem.nameSpec,level=gem.level,quality=gem.quality,qualityId=gem.qualityId,corrupted=gem.corrupted,corruptLevel=gem.corruptLevel,enabled=gem.enabled~=false,reqLevel=gem.reqLevel,reqStr=gem.reqStr,reqDex=gem.reqDex,reqInt=gem.reqInt}
  end;r[#r+1]=x
 end end;return r
end
for _,rec in ipairs(inputs) do if include(rec.id) then
 local ok,err=xpcall(function()
  local base=fresh(rec);local initialConfig,ci=config()
  local r={id=rec.id,mode=rec.mode,path=rec.path,main=rec.main,level=build.characterLevel,points=count(),baseline=detailed(),config=scalars(ci),items=gear(),skills=skills(),actions={},conditional={},tree={}}
  r.customModifiers={};for _,b in ipairs(initialConfig.configSets[initialConfig.activeConfigSetId].customModsList or {}) do if b.enabled~=false and (b.text or ''):match('%S') then r.customModifiers[#r.customModifiers+1]={title=b.title,text=b.text} end end
  build.skillsTab:UpdateGlobalGemCountAssignments()
  r.skillSlots={used=GlobalGemAssignments.GemGroupCount,limit=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'SkillSlots')}
  assert(r.skillSlots.used<=r.skillSlots.limit,'equipped skill gem slot limit exceeded')
  for id,n in pairs(build.spec.allocNodes) do
   r.tree[#r.tree+1]={id=id,name=n.dn or n.name,type=n.type,ascendancy=n.ascendancyName,x=n.x,y=n.y,stats=n.sd,allocMode=n.allocMode}
  end
  table.sort(r.tree,function(a,b)return a.id<b.id end)
  local groups={}
  for i,g in ipairs(build.skillsTab.socketGroupList) do if g.enabled~=false and g.gemList[1] then
   local effects={}
   for j,a in ipairs(g.displaySkillList or {}) do
    local ss={};for s,st in ipairs(a.activeEffect.grantedEffect.statSets or {}) do ss[#ss+1]={index=s,label=st.label} end
    if #ss==0 then ss={{index=1,label=a.activeEffect.grantedEffect.name}} end
    effects[#effects+1]={index=j,name=a.activeEffect.grantedEffect.name,sets=ss}
   end
   groups[#groups+1]={name=g.gemList[1].nameSpec,effects=effects}
  end end
  for _,g in ipairs(groups) do for _,a in ipairs(g.effects) do for _,s in ipairs(a.sets) do
   fresh(rec);select(g.name,a.index,s.index)
   local d=detailed();d.group=g.name;d.effect=a.name;d.effectIndex=a.index;d.statIndex=s.index;d.label=s.label
   r.actions[#r.actions+1]=d
  end end end
  -- Explicit sensitivity states. They never alter saved input XML or baseline.
  local states=dagger(rec.id) and {
   {name='Ambush snapshot only',config={conditionInStealth=true}},
   {name='Regular map enemy',config={enemyIsBoss='None'}},
  } or {
   {name='20 percent shock sensitivity',config={conditionEnemyShocked=true,conditionShockEffect=20}},
   {name='Regular map enemy',config={enemyIsBoss='None'}},
  }
  if rec.id=='MM-02A' or rec.id=='MM-03B' then
   states[#states+1]={name='Sands minimum sensitivity',config={},custom='1% increased Skill Speed'}
   states[#states+1]={name='Sands maximum sensitivity',config={},custom='60% increased Skill Speed'}
  end
  for _,s in ipairs(states) do
   fresh(rec);setConfig(s.config)
   if s.custom then local c=config();local blocks=c.configSets[c.activeConfigSetId].customModsList or {};blocks[#blocks+1]={title='Unsupported Sands of Time: explicit sensitivity only',enabled=true,text=s.custom};c.configSets[c.activeConfigSetId].customModsList=blocks;c:BuildModList();frame() end
   select(rec.main);local d=detailed();d.name=s.name;d.assumedConfig=s.config;d.customSensitivity=s.custom;r.conditional[#r.conditional+1]=d
  end
  local back=fresh(rec)
  assert(math.abs(back.TotalDPS-base.TotalDPS)<.001,'collector changed baseline')
  rows[#rows+1]=r
  print('FINALIZE12',rec.id,rec.mode,base.TotalDPS,base.EnergyShield,base.netNoLeech,#r.actions)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,mode=rec.mode,error=tostring(err)};print('FINALIZE12_ERROR',rec.id,rec.mode,err) end
end end
write('/out/final-evidence-v12.json',json.encode({schemaVersion=1,engineCommit='3d6df1a6600976d50131baa5698e606f31e51db5',results=rows,errors=errors,limitations={
 'Selected main skill and individual components are not full rotation DPS.',
 'Conditional snapshots are sensitivities, with no claimed uptime.',
 'Item raw strings, requirements and actual effects support independent reproducibility; market cost and gameplay timings require separate evidence.',
}},{indent=true})..'\n')
assert(#errors==0,'native final evidence collection failed')
print('FINALIZE12_DONE',#rows)
