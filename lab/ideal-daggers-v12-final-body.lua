-- Narrow joint substitutions after the legal-rare/unique/support screen.
-- Every saved candidate has a legal belt, six bound combat actions, and a
-- conservative mana budget that pays utility while still charging full SA use.
local finalRows,finalErrors={},{}
local function disable(name)
 local _,g=group(name);if g then g.enabled=false;build.skillsTab:ProcessSocketGroup(g) end;frame()
end
local function flexibleSupports(name,list)
 local _,g=group(name);assert(g,name);g.gemList={g.gemList[1]}
 for _,n in ipairs(list) do g.gemList[#g.gemList+1]={nameSpec=n,level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true} end
 build.skillsTab:ProcessSocketGroup(g);frame()
 local actual={}
 for _,a in ipairs(g.displaySkillList or {}) do
  for _,e in ipairs(a.effectList or {}) do if e.grantedEffect.support then actual[e.grantedEffect.name]=true end end
 end
 for _,n in ipairs(list) do assert(actual[n],'utility support did not apply '..name..' / '..n) end
end
local function setGem(name,l,q,corrupt)
 addSkill(name,l);local _,g=group(name);local gem=g.gemList[1]
 gem.level=l;gem.quality=q or 0;gem.corrupted=not not corrupt;gem.corruptLevel=corrupt and 1 or 0
 build.skillsTab:ProcessSocketGroup(g);frame();return gem
end
local function maxUtility(name,quality)
 local m=select('Shadow Assault');local gem
 for l=20,1,-1 do
  gem=setGem(name,l,quality,false)
  if (gem.reqLevel or math.huge)<=build.characterLevel and (gem.reqStr or 0)<=m.Str and (gem.reqDex or 0)<=m.Dex and (gem.reqInt or 0)<=m.Int then return l end
 end
 error('no legal utility gem level '..name)
end
local function alternative(name)
 for _,a in ipairs(fixtures.alternatives) do if a.name==name then rares(a.items);return end end
 error('alternative not found '..name)
end
local function weapon(name)
 for _,a in ipairs(fixtures.weapons) do if a.name==name then rares(a.items);return end end
 error('weapon not found '..name)
end
local function uniqueByName(name)
 for _,u in ipairs(uniques) do if u.name==name then rares(fixtures.repairs[u.repair]);unique(u.slot,u.raw);return end end
 error('unique not found '..name)
end
local function melding(id)
 local remove=id=='MM-01B' and {36479,36778,62841} or {36479,36778,8908}
 for _,n in ipairs(remove) do assert(build.spec.nodes[n].alloc);build.spec:DeallocNode(build.spec.nodes[n]);frame() end
 assert(count().ordinary==117,'defensive tree removal budget')
 for _,id in ipairs({48030,62436,3215}) do
  local n=assert(build.spec.nodes[id]);assert(not n.alloc and n.path and #n.path==1,'Melding adjacency '..id)
  build.spec:AllocNode(n);frame()
 end
 assert(count().ordinary==120 and count().asc==8,'Melding final budget')
end
local function rotations(id,premium)
 disable('Viper Strike');disable('Nightmare');disable('Despair');disable('Blasphemy');disable('Jagged Edge')
 if id=='MM-02A' then disable('Convalescence') end
 local sa=id=='MM-01B' and {'Brutality II','Chaos Attunement','Close Combat II','Heft','Rapid Attacks II'} or {'Brutality II','Chaos Attunement','Close Combat II','Efficiency II','Rapid Attacks II'}
 supports('Shadow Assault',sa)
 supports('Blade of Night',id=='MM-01B' and {'Brutality II','Chaos Attunement','Magnified Area II','Heft','Rapid Attacks II'} or {'Brutality II','Chaos Attunement','Magnified Area II','Efficiency II','Rapid Attacks II'})
 supports('Ethereal Knives',{'Brutality II','Efficiency II','Rapid Attacks II','Retreat III','Impale'})
 -- High-level Shroud gives its created Shade a realistic life pool. The extra
 -- mana is paid in the event budget; the early low-level option remains valid.
 setGem('Shroud',20,20,premium)
 flexibleSupports('Shroud',{'Conceal','Cooldown Recovery II','Rapid Attacks II','Efficiency II'})
 maxUtility('Time of Need',20)
 flexibleSupports('Time of Need',{'Clarity II','Cooldown Recovery II'})
 if id=='MM-01B' then
  maxUtility('Convalescence',20)
  flexibleSupports('Convalescence',{'Cooldown Recovery II','Prolonged Duration II','Rapid Casting II','Efficiency II'})
 end
 select('Shadow Assault');frame()
end
local function jagged()
 disable('Blasphemy');setGem('Jagged Edge',20,20,false)
 flexibleSupports('Jagged Edge',{'Prolonged Duration II'})
end
local function blasphemy(clarityOne)
 disable('Jagged Edge');disable('Despair')
 if clarityOne then flexibleSupports('Time of Need',{'Clarity I','Cooldown Recovery II'}) end
 local _,g=group('Blasphemy')
 if g then
  g.enabled=true;g.gemList={{nameSpec='Blasphemy',level=20,quality=20,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true},{nameSpec='Despair',level=20,quality=20,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true},{nameSpec='Heightened Curse',level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true}}
  build.skillsTab:ProcessSocketGroup(g);frame()
 else build.skillsTab:PasteSocketGroup('Blasphemy 20/20  1\nDespair 20/20  1\nHeightened Curse 1/0  1');frame();_,g=group('Blasphemy') end
 local support=assert(g.gemList[1].supportEffect,'missing Blasphemy support')
 assert(support.grantedEffect.id=='SupportBlasphemyPlayer','wrong aura support')
 local n=0;for _ in pairs(support.isSupporting or {}) do n=n+1 end;assert(n==1,'aura must contain exactly one curse')
 local found=false
 for _,a in ipairs(g.displaySkillList or {}) do if a.activeEffect.grantedEffect.name=='Despair' then
  assert(a.skillTypes[SkillType.Aura] and a.triggeredBy and a.triggeredBy.grantedEffect.id=='SupportBlasphemyPlayer','Despair did not become an aura');found=true
 end end
 assert(found,'missing Despair aura')
 select('Shadow Assault')
end
local function requirementProof()
 local m=select('Shadow Assault');local problems={}
 for i,g in ipairs(build.skillsTab.socketGroupList or {}) do if g.enabled~=false then
  for _,gem in ipairs(g.gemList or {}) do if gem.enabled~=false and not (gem.fromItem or gem.fromTree or gem.fromNode or g.source) then
   if not gem.reqLevel or gem.reqLevel>build.characterLevel then problems[#problems+1]={name=gem.nameSpec,level=gem.reqLevel} end
   for _,s in ipairs({'Str','Dex','Int'}) do if (gem['req'..s] or 0)>(m[s] or 0) then problems[#problems+1]={name=gem.nameSpec,stat=s,required=gem['req'..s],actual=m[s]} end end
  end end
 end end
 build.skillsTab:UpdateGlobalGemCountAssignments()
 local slots={used=GlobalGemAssignments.GemGroupCount,limit=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'SkillSlots')}
 if slots.used>slots.limit then problems[#problems+1]={skillSlots=slots} end
 return {ok=#problems==0,problems=problems,skillSlots=slots}
end
local function utilityMetrics(name,effect)
 local _,g=group(name);if not g or g.enabled==false then return nil end
 return select(name,effect or 1,1)
end
local function finalRecord(id,label,extra)
 local req=requirementProof();local m=select('Shadow Assault');local map=select('Blade of Night')
 local u={shroud=utilityMetrics('Shroud'),ek=utilityMetrics('Ethereal Knives'),eclipse=utilityMetrics('Eclipse'),blade=map,timeOfNeed=utilityMetrics('Time of Need')}
 if id=='MM-01B' then u.recovery=utilityMetrics('Convalescence',2) else
  u.recovery=utilityMetrics('Temporal Rift');u.convalescence=utilityMetrics('Convalescence',2)
 end
 local period=math.max(u.shroud.Cooldown or 0,1)
 local added=(u.shroud.ManaCost or 0)/period+2*(u.ek.ManaCost or 0)/period+(map.ManaCost or 0)/6+(u.eclipse.ManaCost or 0)/10
 if u.recovery then added=added+(u.recovery.ManaCost or 0)/math.max(u.recovery.Cooldown or 30,1) end
 if u.convalescence then added=added+(u.convalescence.ManaCost or 0)/math.max(u.convalescence.Cooldown or 30,1) end
 local burst=(u.shroud.ManaCost or 0)+2*(u.ek.ManaCost or 0)+(map.ManaCost or 0)+(u.eclipse.ManaCost or 0)+(m.ManaCost or 0)
 if u.recovery then burst=burst+(u.recovery.ManaCost or 0) end
 if u.convalescence then burst=burst+(u.convalescence.ManaCost or 0) end
 local r=record(id,label,extra)
 r.requirements=req;r.utility=u;r.manaStress={shroudPeriod=period,ekUsesPerShroud=2,bladePeriod=6,eclipsePeriodAssumedForCostOnly=10,addedUtilityCostPerSecond=added,netAfterUtility=m.netNoLeech-added,burstCost=burst,availableMana=m.ManaUnreserved,assumption='Conservative resource stress: full SA mana rate plus utilities. No DPS/uptime inferred from this schedule.'}
 r.valid=r.valid and req.ok and r.manaStress.netAfterUtility>=20 and (m.ManaUnreserved or 0)>=burst
 if id=='MM-01B' then
  -- The complete opening is charged immediately with zero regeneration credit.
  -- This stronger bound protects Necromantic Conduit's >35% mana condition.
  r.manaStress.conduitThreshold=.35*m.Mana
  r.manaStress.manaAfterZeroRecoveryBurst=(m.ManaUnreserved or 0)-burst
  r.valid=r.valid and r.manaStress.manaAfterZeroRecoveryBurst>r.manaStress.conduitThreshold
 end
 r.boundActions=id=='MM-01B' and {'Blade of Night','Shroud','Ethereal Knives','Shadow Assault','Eclipse','Convalescence'} or {'Blade of Night','Shroud','Ethereal Knives','Shadow Assault','Eclipse','Temporal Rift'}
 if id=='MM-02A' and u.convalescence then r.boundActions[#r.boundActions+1]='Convalescence' end
 r.path=save(id,label);finalRows[#finalRows+1]=r
 print('IDEAL12_FINAL',id,label,r.valid,m.TotalDPS,m.EnergyShield,m.PhysicalMaximumHitTaken,r.manaStress.netAfterUtility)
 return r
end
for _,id in ipairs({'MM-01B','MM-02A'}) do if include(id) then
 local ok,err=xpcall(function()
  reload(read('/out/IDEAL12-'..id..'-resource-core.xml'),id);rotations(id,false)
  if id=='MM-02A' then jagged() end
  finalRecord(id,'final-practical90',{role='Practical full six-button cycle',darkness=40,shades=5})

  reload(read('/out/IDEAL12-'..id..'-rare-max100.xml'),id)
  -- Replace the exploratory catalyst belt with a full legal three-prefix belt.
  rare(fixtures.common[8]);melding(id)
  rare(fixtures.finalParts['gloves-speed-levels'])
  if id=='MM-01B' then
   uniqueByName('atziri-disdain');anoint('Heavy Buffer',27491)
   rare(fixtures.finalParts['ring2-lightning'])
  else
   rare(fixtures.finalParts['helmet-es-crit']);alternative('Body-Armour-ES-over-life')
  end
  rotations(id,true)
  if id=='MM-02A' then jagged() end
  local joint=assert(build:SaveDB('joint'))
  finalRecord(id,'joint100-honed',{role='Joint balanced equipment, recovery and defensive tree',darkness=40,shades=5})
  reload(joint,id);weapon('Spectral-Kris-physical-level')
  local spectral=assert(build:SaveDB('spectral'))
  finalRecord(id,'joint100-spectral',{role='Balanced Darkness implicit',darkness=54,shades=5})
  for _,mode in ipairs({'Spectral-AdditionalShadeLimit-2','Spectral-MaximumDarkness-2'}) do
   reload(spectral,id);weapon(mode)
   finalRecord(id,'joint100-'..mode,{role='Conditional resource/maximum-shade alternative',darkness=mode:find('MaximumDarkness') and 74 or 54,shades=mode:find('AdditionalShade') and 7 or 5,notNativeDps=true})
  end
  reload(spectral,id);rare(fixtures.finalParts['weapon1-darkness']);rare(fixtures.finalParts['weapon2-shade'])
  finalRecord(id,'joint100-mixed-darkness-shade',{role='Conditional resource alternative',darkness=64,shades=6,notNativeDps=true})
  reload(spectral,id);rare(fixtures.finalParts['gloves-flat-speed-levels'])
  finalRecord(id,'joint100-flat-gloves',{role='More flat physical, less ES',darkness=54,shades=5})
  reload(spectral,id);rare(fixtures.finalParts['amulet-crit']);maxUtility('Time of Need',20)
  finalRecord(id,'joint100-crit-amulet',{role='Replace Strength suffix with critical chance; legal lower Time of Need where needed',darkness=54,shades=5})
  if id=='MM-01B' then
   reload(spectral,id);uniqueByName('vestige-darkness');rare(fixtures.finalParts['ring2-lightning']);anoint('Heavy Buffer',27491);maxUtility('Time of Need',20)
   finalRecord(id,'joint100-vestige',{role='Offensive Presence blind, lower ES',darkness=54,shades=5})
   reload(spectral,id);alternative('body-spirit');blasphemy(false)
   finalRecord(id,'joint100-despair-aura',{role='Life/body prefix traded for automatic curse and Spirit',darkness=54,shades=5})
   reload(spectral,id);alternative('body-spirit');jagged()
   finalRecord(id,'joint100-jagged',{role='Life/body prefix traded for conditional Impale-shard damage',darkness=54,shades=5,notNativeDps=true})
  else
   reload(spectral,id);disable('Jagged Edge');maxUtility('Convalescence',20)
   flexibleSupports('Convalescence',{'Cooldown Recovery II','Prolonged Duration II','Rapid Casting II','Efficiency II'})
   finalRecord(id,'joint100-recovery-seven-buttons',{role='Seven combat buttons: retain both Temporal Rift and Convalescence, trade Jagged Edge reservation',darkness=54,shades=5})
   reload(spectral,id);blasphemy(false)
   finalRecord(id,'joint100-despair-clarity2',{role='Automatic curse, reserve constraint',darkness=54,shades=5})
   reload(spectral,id);blasphemy(true)
   finalRecord(id,'joint100-despair-clarity1',{role='Automatic curse trades some mana regeneration',darkness=54,shades=5})
  end
 end,debug.traceback)
 if not ok then finalErrors[#finalErrors+1]={id=id,error=tostring(err)};print('IDEAL12_FINAL_ERROR',id,err) end
end end
write('/out/ideal-daggers-v12-final.json',json.encode({results=finalRows,errors=finalErrors,notes={
 'Final stage replaces the exploratory belt catalyst with a legal no-catalyst belt.',
 'Six-button Phantom variants trade Convalescence for Jagged Edge/aura; the seven-button recovery variant retains both Rift and Convalescence with actual reservation/cost.',
 'Maximum shades, Darkness, Jagged Edge and Eclipse are declared conditional mechanics, not multiplied into native TotalDPS.',
 'Flasks/charms are added by the common inactive-utility postprocessor before final independent audit.'}},{indent=true})..'\n')
print('IDEAL12_FINAL_DONE',#finalRows,#finalErrors)
assert(#finalErrors==0,'dagger final joint screen failed')
