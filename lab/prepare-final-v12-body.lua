local inputs=assert(json.decode(read('/out/selected-inputs-v12.json')))
local utility=assert(json.decode(read('/out/utility-items-v12.json')))
local addUtility=dofile('/lab/lab/utility-items-v12.lua')
local rows,errors,finalInputs,auditInputs={},{},{},{}
local grandExpedition={title='Verified Grand Expedition quest rewards — acquired',text='+5% to all Elemental Resistances\n+10 to Spirit\n5% increased maximum Life\n5% increased maximum Mana'}
local questChoices={
 ['questAct 2Valley of the TitansMedallion']='30% increased Charm Charges Gained\n\t+1 Charm Slot',
 ['questAct 3Venom CryptsVenom Draught']='25% increased Mana Regeneration Rate',
 ['questAct 4Eye of HinekoraTribal Medicine']='30% increased Global Armour, Evasion and Energy Shield',
 ["questAct 4Halls Of The DeadTawhoa's Test"]='+5 to Dexterity',
 ["questAct 4Halls Of The DeadTasalio's Test"]='+5 to Intelligence',
 ["questAct 4Halls Of The DeadNgamahu's Test"]='+5 to Strength',
 ['questAct 4Abandoned PrisonGoddess of Justice']='30% increased Life Recovery from Flasks',
}
local defs={};for _,d in ipairs(require('Modules.ConfigOptions')) do if d.var then defs[d.var]=d end end
for k,v in pairs(questChoices) do
 local d=assert(defs[k],'missing actual quest option '..k);local found=false
 for _,o in ipairs(d.list or {}) do if o.val==v then found=true end end
 assert(found,'invalid quest choice '..k)
end
local function equip(slot,item)
 item:BuildAndParseRaw();build.itemsTab:AddItem(item,true)
 build.itemsTab.slots[slot]:SetSelItemId(item.id);frame()
end
local function finishRunes(id)
 if build.characterLevel<100 then return {} end
 local changes={};local selected={}
 for slot,it in pairs(build.calcsTab.mainEnv.player.itemList or {}) do if it.runes then selected[#selected+1]={slot=slot,raw=it:BuildRaw()} end end
 for _,entry in ipairs(selected) do
  local item=new('Item'):Item(entry.raw);local changed=false
  for i,name in ipairs(item.runes or {}) do
   local target=name=='Greater Iron Rune' and 'Perfect Iron Rune' or name=='Greater Inspiration Rune' and 'Perfect Inspiration Rune' or nil
   if id=='MM-01B' and entry.slot=='Body Armour' and (name=='Greater Inspiration Rune' or name=='Perfect Inspiration Rune') then target='Perfect Iron Rune' end
   if target and target~=name then
    assert(data.itemMods.Runes[target],'missing ordinary perfect rune')
    item.runes[i]=target;changed=true;changes[#changes+1]={slot=entry.slot,index=i,from=name,to=target}
   end
  end
  if changed then item:UpdateRunes();equip(entry.slot,item) end
 end
 return changes
end
local function overrideItems(list)
 local proofs={}
 for _,fixture in ipairs(list or {}) do
  local old=assert(build.calcsTab.mainEnv.player.itemList[fixture.slot])
  local item=new('Item'):Item(fixture.raw);assert(item.base.name==fixture.base and item.rarity=='RARE','wrong rare override base')
  local groups,counts={}, {Prefix=0,Suffix=0}
  for _,p in ipairs(fixture.affixes) do
   local m=assert(data.itemMods.Item[p.id]);local weight=0
   for i,tag in ipairs(m.weightKey or {}) do if item.base.tags[tag] then weight=m.weightVal[i];break end end
   assert(weight>0 and m.level<=item.itemLevel and not groups[m.group],'illegal override affix')
   groups[m.group]=true;counts[m.type]=counts[m.type]+1
  end
  assert(counts.Prefix<=3 and counts.Suffix<=3,'override affix count')
  item.enchantModLines=old.enchantModLines;equip(fixture.slot,item)
  proofs[#proofs+1]=fixture
 end
 return proofs
end
local function legalTimeOfNeed()
 local _,g=group('Time of Need');if not g or g.enabled==false then return nil end
 local gem=g.gemList[1];local original=gem.level
 if build.characterLevel>=100 then gem.quality=20 end
 for l=(build.characterLevel>=100 and 20 or original),1,-1 do
  gem.level=l;build.skillsTab:ProcessSocketGroup(g);frame()
  local m=snap()
  if (gem.reqLevel or math.huge)<=build.characterLevel and (gem.reqStr or 0)<=m.Str and (gem.reqDex or 0)<=m.Dex and (gem.reqInt or 0)<=m.Int then return {from=original,to=l} end
 end
 error('no usable Time of Need level')
end
local function maximumConvalescence()
 local _,g=group('Convalescence');if not g or g.enabled==false or build.characterLevel<100 then return nil end
 local gem=g.gemList[1];local original=gem.level;gem.quality=20
 for l=20,1,-1 do
  gem.level=l;build.skillsTab:ProcessSocketGroup(g);frame();local m=snap()
  if (gem.reqLevel or math.huge)<=build.characterLevel and (gem.reqStr or 0)<=m.Str and (gem.reqDex or 0)<=m.Dex and (gem.reqInt or 0)<=m.Int then return {from=original,to=l} end
 end
 error('no usable Convalescence level')
end
local function cleanSkills()
 local changes={}
 for _,g in ipairs(build.skillsTab.socketGroupList) do
  for i=#g.gemList,1,-1 do
   local gem=g.gemList[i]
   if gem.nameSpec=='Shock Siphon' then
    table.remove(g.gemList,i);changes[#changes+1]='Removed legacy-only Shock Siphon'
   elseif gem.nameSpec=='Shock Conduction II' then
    gem.nameSpec='Shock Conduction I';changes[#changes+1]='Replaced unavailable Shock Conduction II with obtainable I'
   end
  end
  build.skillsTab:ProcessSocketGroup(g)
 end
 frame();return changes
end
local function ensureSupport(skill,name)
 local _,g=group(skill);if not g or g.enabled==false then return nil end
 for _,gem in ipairs(g.gemList) do if gem.nameSpec==name then return 'already equipped' end end
 assert(#g.gemList<=5,'no free support socket for '..skill)
 g.gemList[#g.gemList+1]={nameSpec=name,level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true}
 build.skillsTab:ProcessSocketGroup(g);frame()
 local found=false
 for _,a in ipairs(g.displaySkillList or {}) do for _,e in ipairs(a.effectList or {}) do if e.grantedEffect.support and e.grantedEffect.name==name then found=true end end end
 assert(found,'utility support did not apply '..skill..' / '..name)
 return 'Added '..name..' to '..skill
end
local function shadeLifeSupport()
 local _,g=group('Shroud');if not g or g.enabled==false then return nil end
 for _,gem in ipairs(g.gemList) do if gem.nameSpec=='Resilient Shades II' then return 'already equipped' end end
 assert(#g.gemList<=5,'no free Shroud support socket')
 g.gemList[#g.gemList+1]={nameSpec='Resilient Shades II',level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true}
 build.skillsTab:ProcessSocketGroup(g);frame()
 local found=false
 for _,a in ipairs(g.displaySkillList or {}) do for _,e in ipairs(a.effectList or {}) do if e.grantedEffect.name=='Resilient Shades II' then found=true end end end
 assert(found,'Resilient Shades II did not support Shroud')
 return 'Resilient Shades II: survival of Shroud-created Shade only; no main DPS credit'
end
local function baselineConfig()
 return {enemyIsBoss='Pinnacle',enemyLevel=82,enemyDistance=20,resistancePenalty=-60,
  conditionEnemyShocked=false,conditionShockEffect=0,conditionEnemyBlinded=false,
  conditionInStealth=false,conditionLowMana=false,parryActive=false,
  conditionEnemyHeavyStunned=false,conditionKilledRecently=false,windDancerStacks=0,
  multiplierRage=0,bannerPlanted=false,bannerValour=0,multiplierWitheredStackCount=0,
  conditionKilledShockedLast3Seconds=false,conditionEnemyOnShockedGround=false,conditionShockedEnemyRecently=false}
end
for _,rec in ipairs(inputs) do if include(rec.id) then
 local ok,err=xpcall(function()
  newBuild();loadBuildFromXML(read(rec.path),rec.id..' '..rec.mode);frame();select(rec.main)
  local before=snap();local fixes=cleanSkills();local itemOverrides=overrideItems(rec.gearOverrides);local runeChanges=finishRunes(rec.id)
  if dagger(rec.id) then fixes[#fixes+1]=shadeLifeSupport() end
  local addedPoints={}
  for _,nodeId in ipairs(rec.extraNodes or {}) do
   build.spec:BuildAllDependsAndPaths();local node=assert(build.spec.nodes[nodeId])
   assert(not node.alloc and not node.ascendancyName and node.type~='Mastery' and node.path and #node.path==1,'conditional quest extension is not adjacent '..nodeId)
   build.spec:AllocNode(node);frame();select(rec.main)
   addedPoints[#addedPoints+1]={id=nodeId,name=node.dn or node.name,points=count(),metrics=snap()}
  end
  local belt=build.calcsTab.mainEnv.player.itemList.Belt
  assert(belt and belt.rarity=='RARE','selected ordinary belt expected')
  local item=new('Item'):Item(belt:BuildRaw())
  for _,line in ipairs(item.implicitModLines or {}) do line.line=line.line:gsub('Has 3 Charm Slot','Has 2 Charm Slot') end
  assert(not item.catalyst or item.catalyst==0,'belt cannot use jewellery catalyst')
  equip('Belt',item)
  local cfg=baselineConfig();for k,v in pairs(questChoices) do cfg[k]=v end
  setConfig(cfg)
  -- The old Qimah choice has no verified 1.0 equivalent: it is not credited.
  local c,ci=config();local old='questInterlude 2QimahSeven Pillars'
  if defs[old] then ci[old]='None';c:BuildModList();frame() end
  local allowedCustomMods={}
  local grandAlreadyApplied=false
  for _,block in ipairs(c.configSets[c.activeConfigSetId].customModsList or {}) do
   if block.enabled~=false and (block.text or ''):match('%S') then
    assert(rec.grandExpedition and not grandAlreadyApplied and block.title==grandExpedition.title and block.text==grandExpedition.text,'unexpected incoming custom modifier')
    grandAlreadyApplied=true
   end
  end
  if rec.grandExpedition then
   select(rec.main);local pre=snap()
   c.configSets[c.activeConfigSetId].customModsList={{title=grandExpedition.title,text=grandExpedition.text,enabled=true}}
   c:BuildModList();frame();select(rec.main);local post=snap()
   assert(post.Spirit==pre.Spirit+(grandAlreadyApplied and 0 or 10),'Grand Expedition Spirit reward did not apply')
   if not grandAlreadyApplied then assert(post.Life>pre.Life and post.Mana>pre.Mana,'Medved Life and Mana rewards did not apply') end
   allowedCustomMods={{title=grandExpedition.title,text=grandExpedition.text}}
  end
  local solarProof
  if dagger(rec.id) and build.characterLevel>=100 and rec.mode~='compact100' then
   solarProof=dofile('/lab/lab/dagger-solar-v12.lua')(build,select,group,rec.id)
   assert(solarProof.applied and (rec.id~='MM-02A' or solarProof.jagged.applied),'final Solar Spirit package failed: '..tostring(solarProof.error))
  end
  local timeOfNeedLevel=legalTimeOfNeed()
  local convalescenceLevel=maximumConvalescence()
  fixes[#fixes+1]=ensureSupport('Time of Need','Cooldown Recovery II')
  fixes[#fixes+1]=ensureSupport('Convalescence','Rapid Casting II')
  local utilityProof=addUtility(build,utility);assert(utilityProof.charmLimit==3,'expected belt2 + Act2 quest1')
  select(rec.main);local after=snap();local points=count()
  assert(points.ordinary==rec.ordinary and points.asc==8,'final point budget changed')
  assert(after.HitChance>=99 and after.netNoLeech>=20,'final hit/mana gate')
  for _,k in ipairs({'FireResist','ColdResist','LightningResist','ChaosResist'}) do assert(after[k]>=75,'final resistance '..k) end
  assert(after.SpiritUnreserved>=0,'final reservation')
  if not dagger(rec.id) then assert(not build.calcsTab.mainEnv.player.mainSkill.skillModList:Flag(nil,'CannotShock'),'main sword attack must retain Shock') end
  build.skillsTab:UpdateGlobalGemCountAssignments()
  local slots={used=GlobalGemAssignments.GemGroupCount,limit=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'SkillSlots')}
  assert(slots.used<=slots.limit,'final skill slot limit')
  local resourceStress
  if dagger(rec.id) then resourceStress=dofile('/lab/lab/dagger-resource-v12.lua')(build,select,group,rec.id)
  else resourceStress=dofile('/lab/lab/sword-resource-v12.lua')(build,select,group,rec.id) end
  assert(resourceStress.valid,'final complete action budget')
  local filename=rec.filename or (rec.id..'-'..rec.mode..'.xml')
  local notes=table.concat({
   'MELEE MAGES v1.2 | '..rec.id..' | '..rec.mode,
   'PoE 2 1.0. Pinned native engine: 3d6df1a6600976d50131baa5698e606f31e51db5.',
   'Selected main skill: '..rec.main..'. Native component DPS is NOT full rotation DPS.',
   'Budget: '..points.ordinary..' ordinary + 8 ascendancy. Level '..build.characterLevel..'.',
   'Completed campaign choices: Act2 charm charges and slot; Act3 mana regeneration; Act4 global defences, attribute tattoos, life-flask recovery.',
   'Belt has 2 charm slots; completed Act2 Clan Relics gives the third. All flasks and charms are INACTIVE in calculations.',
   'No assumed shock, ambush, rage, planted banner, or on-kill uptime in baseline.',
   rec.grandExpedition and 'REQUIRES all four Grand Expedition boons: Olroth point; Vorana +5% elemental resistances; Uhtred +10 Spirit; Medved +5% maximum Life/Mana. The latter three are an explicit, source-verified custom block because this pinned engine has no quest controls for them. Source: https://poe2db.tw/us/Quest' or 'Grand Expedition permanent bonuses are not credited in this profile.',
   rec.note or '',
   'Roadmap and comparison: https://github.com/Riannoni/poe2/blob/research/melee-audit-20261214/docs/roadmaps-v1.2/'..rec.id..'.md',
   'Native calculations do not prove gameplay TTK, map speed, or global optimality.'
  },'\n')
  build.notesTab.controls.edit:SetText(notes)
  select(rec.main);local xml=assert(build:SaveDB(filename));write('/out/'..filename,xml)
  local expected={level=build.characterLevel,className=rec.className,ascendClassName=rec.ascendancy,
   mainSkill=rec.main,points={ordinary=rec.ordinary,ascendancy=8},config=cfg,metrics={},allowedCustomMods=allowedCustomMods}
  for _,k in ipairs({'TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved'}) do expected.metrics[k]=after[k] end
  local uniqueId=rec.id..'/'..rec.mode
  auditInputs[#auditInputs+1]={id=uniqueId,path='/out/'..filename,expected=expected}
  finalInputs[#finalInputs+1]={id=rec.id,mode=rec.mode,path='/out/'..filename,main=rec.main}
  rows[#rows+1]={id=rec.id,mode=rec.mode,input=rec.path,file=filename,level=build.characterLevel,
   before=before,metrics=after,points=points,addedPoints=addedPoints,itemOverrides=itemOverrides,runeChanges=runeChanges,solarProof=solarProof,timeOfNeedLevel=timeOfNeedLevel,convalescenceLevel=convalescenceLevel,resourceStress=resourceStress,questChoices=questChoices,allowedCustomMods=allowedCustomMods,availabilityFixes=fixes,utility=utilityProof,skillSlots=slots,selection=rec}
  print('PREPARE12',rec.id,rec.mode,after.TotalDPS,after.EnergyShield,after.netNoLeech,slots.used)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,mode=rec.mode,error=tostring(err)};print('PREPARE12_ERROR',rec.id,rec.mode,err) end
end end
write('/out/prepared-v12.json',json.encode({results=rows,errors=errors},{indent=true})..'\n')
write('/out/final-inputs.json',json.encode(finalInputs,{indent=true})..'\n')
write('/out/final-audit-inputs.json',json.encode(auditInputs,{indent=true})..'\n')
assert(#errors==0,'final preparation failed')
print('PREPARE12_DONE',#rows)
