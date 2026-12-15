-- A small, declared automation/curse experiment on untouched v1.2 inputs.
-- Does not estimate full sword/shade rotation DPS or free trigger uptime.
local rows,errors,audits={}, {}, {}
local resourceDagger=dofile('/lab/lab/dagger-resource-v12.lua')
local resourceSword=dofile('/lab/lab/sword-resource-v12.lua')
local builds={'MM-01B','MM-02A','MM-03B','MM-06B','MM-07B'}
local modes={'practical90','ideal100'}
local curseNames={Despair=true,Vulnerability=true,Enfeeble=true,['Temporal Chains']=true,['Elemental Weakness']=true,Blasphemy=true,['Cast on Critical']=true,['Cast on Elemental Ailment']=true}
local function scalar(t)
 local r={};for k,v in pairs(t or {}) do if type(k)=='string' and (type(v)=='number' and v==v and math.abs(v)<math.huge or type(v)=='boolean' or type(v)=='string') then r[k]=v end end;return r
end
local function rawMetrics()
 local r=snap();local o=build.calcsTab.mainOutput
 for _,k in ipairs({'Time','CastRate','CurseDelay','CurseEffectMod','EnemyCurseLimit','SkillTriggerRate','TriggerTime','EnergyPerSecond','MaxEnergy','EnergyShieldLeechRateTotal'}) do if type(o[k])=='number' then r[k]=o[k] end end
 r.hand={MainHand=scalar(o.MainHand),OffHand=scalar(o.OffHand)}
 r.enemy=scalar(build.calcsTab.mainEnv.enemy and build.calcsTab.mainEnv.enemy.output)
 return r
end
local function activeGroup(name)
 for i,g in ipairs(build.skillsTab.socketGroupList) do if g.enabled~=false and g.gemList[1] and g.gemList[1].nameSpec==name then return i,g end end
end
local function deactivate(name)
 for _,g in ipairs(build.skillsTab.socketGroupList) do if g.gemList[1] and g.gemList[1].nameSpec==name then g.enabled=false;build.skillsTab:ProcessSocketGroup(g) end end;frame()
end
local function removeSupport(name,support)
 local _,g=activeGroup(name);if not g then return false end
 for i=#g.gemList,2,-1 do if g.gemList[i].nameSpec==support then table.remove(g.gemList,i);build.skillsTab:ProcessSocketGroup(g);frame();return true end end
 return false
end
local function gem(name,level,q) return {nameSpec=name,level=level,quality=q or 0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true} end
local function makeCurse(meta,curse,supports,q)
 for name in pairs(curseNames) do deactivate(name) end
 local _,g=group(meta)
 if not g then build.skillsTab:PasteSocketGroup(meta..' 20/0  1');frame();_,g=group(meta) end
 assert(g,'unknown meta '..meta);g.enabled=true;g.gemList={gem(meta,20,q)}
 if meta~=curse then g.gemList[#g.gemList+1]=gem(curse,20,q) end
 for _,name in ipairs(supports) do g.gemList[#g.gemList+1]=gem(name,1,0) end
 build.skillsTab:ProcessSocketGroup(g);frame()
 local gi=activeGroup(meta);local actual,details={},nil
 for j,a in ipairs(g.displaySkillList or {}) do
  if a.activeEffect.grantedEffect.name==curse then
   build.mainSocketGroup=gi;g.mainActiveSkill=j;frame()
   local selected=build.calcsTab.mainEnv.player.mainSkill
   for _,e in ipairs(selected.effectList or {}) do if e.grantedEffect.support then actual[e.grantedEffect.name]=true end end
   details={metrics=rawMetrics(),triggeredBy=selected.triggeredBy and selected.triggeredBy.grantedEffect.id or nil,
    isAura=not not selected.skillTypes[SkillType.Aura],infoMessage=selected.infoMessage,infoTrigger=selected.infoTrigger,skillData=scalar(selected.skillData),appliedSupports=actual}
  end
 end
 assert(details,'curse did not create an active effect')
 local missing={};for _,name in ipairs(supports) do if not actual[name] then missing[#missing+1]=name end end
 details.missingSupports=missing;details.compatible=#missing==0;return details
end
local function bodySpirit(q)
 local old=assert(build.calcsTab.mainEnv.player.itemList['Body Armour']);assert(old.rarity=='RARE','body not rare')
 local item=new('Item'):Item(old:BuildRaw());local removed
 for i,m in ipairs(item.explicitModLines) do if m.line:match('^%+%d+ to maximum Life$') then removed=m.line;table.remove(item.explicitModLines,i);break end end
 if not removed then return {applied=false,reason='No ordinary flat-life prefix available; no existing ES prefix was silently removed'} end
 local best,bid
 for id,m in pairs(data.itemMods.Item) do if m.group=='BaseSpirit' and m.type=='Prefix' and m.level<=math.min(item.itemLevel or 85,85) then
  local legal=false;for i,k in ipairs(m.weightKey or {}) do if item.base.tags[k] then legal=not k:match('^genesis_tree_') and (m.weightVal[i] or 0)>0;break end end
  if legal and (not best or m.level>best.level or m.level==best.level and id>bid) then best=m;bid=id end
 end end
 assert(best,'no ordinary body Spirit prefix')
 local lines={};for _,line in ipairs(best) do
  local text=line:gsub('%((%-?%d+%.?%d*)%-(%-?%d+%.?%d*)%)',function(lo,hi) return tostring(q and tonumber(hi) or math.floor((tonumber(lo)+tonumber(hi))/2)) end)
  lines[#lines+1]=text;item.explicitModLines[#item.explicitModLines+1]={line=text,modTags=best.modTags,Prefix=true}
 end
 item:BuildAndParseRaw();for _,m in ipairs(item.explicitModLines) do assert(not m.extra and m.modList and #m.modList>0,'unparsed body modifier') end
 build.itemsTab:AddItem(item,true);build.itemsTab.slots['Body Armour']:SetSelItemId(item.id);frame()
 return {applied=true,removed=removed,affixId=bid,group=best.group,affixLevel=best.level,lines=lines,roll=q and 'maximum' or 'midpoint',raw=item:BuildRaw()}
end
local function requirements(main)
 select(main);local m=snap();local problems={}
 for _,g in ipairs(build.skillsTab.socketGroupList) do if g.enabled~=false then
  for _,v in ipairs(g.gemList) do if v.enabled~=false and not (v.fromItem or v.fromTree or v.fromNode or g.source) then
   if not v.gemData then problems[#problems+1]='Unknown gem '..v.nameSpec end
   if not v.reqLevel or v.reqLevel>build.characterLevel then problems[#problems+1]='Gem level requirement '..v.nameSpec end
   for _,s in ipairs({'Str','Dex','Int'}) do if (v['req'..s] or 0)>(m[s] or 0) then problems[#problems+1]=v.nameSpec..' needs '..s..' '..v['req'..s]..' actual '..m[s] end end
  end end
 end end
 build.skillsTab:UpdateGlobalGemCountAssignments()
 local slots={used=GlobalGemAssignments.GemGroupCount,limit=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'SkillSlots')}
 if slots.used>slots.limit then problems[#problems+1]='Skill slot overflow' end
 return {ok=#problems==0,problems=problems,slots=slots}
end
local function auditManifest(id,filename,main,m)
 local c,input=config();local cfg={};for k,v in pairs(input) do if type(v)=='number' or type(v)=='string' or type(v)=='boolean' then cfg[k]=v end end
 cfg.enemyLevel=build.calcsTab.mainEnv.configInput.enemyLevel or 82
 local custom={};local set=c.configSets[c.activeConfigSetId]
 for _,v in ipairs(set.customModsList or {}) do if v.enabled~=false and v.text and v.text:match('%S') then custom[#custom+1]={title=v.title,text=v.text} end end
 local expected={level=build.characterLevel,className=build.spec.curClassName,ascendClassName=build.spec.curAscendClassName,mainSkill=main,points={ordinary=count().ordinary,ascendancy=count().asc},config=cfg,metrics={},allowedCustomMods=custom}
 for _,k in ipairs({'TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved'}) do expected.metrics[k]=m[k] end
 audits[#audits+1]={id=id,path='/out/'..filename,expected=expected}
end
for _,id in ipairs(builds) do for _,mode in ipairs(modes) do
 local isDagger=dagger(id);local main=isDagger and 'Shadow Assault' or 'Charged Slash';local offense=isDagger and 'Despair' or 'Elemental Weakness'
 local cases={
  {name='manual-offense',curse=offense,meta=offense,supports={'Heightened Curse','Efficiency II','Prolonged Duration II','Rapid Casting II','Focused Curse'}},
  {name='manual-enfeeble',curse='Enfeeble',meta='Enfeeble',supports={'Heightened Curse','Efficiency II','Prolonged Duration II','Rapid Casting II','Focused Curse'}},
  {name='aura-enfeeble-body-spirit',curse='Enfeeble',meta='Blasphemy',supports={},body=true},
  {name='aura-offense-body-spirit',curse=offense,meta='Blasphemy',supports={},body=true},
 }
 if not isDagger then
  cases[#cases+1]={name='aura-enfeeble-herald-vitality',curse='Enfeeble',meta='Blasphemy',supports={},dropHerald=true,dropVitality=true}
  if id=='MM-07B' then
   cases[#cases+1]={name='crit-enfeeble-body-no-herald',curse='Enfeeble',meta='Cast on Critical',supports={'Efficiency II','Prolonged Duration II'},body=true,dropHerald=true}
   cases[#cases+1]={name='ailment-enfeeble-body-no-herald',curse='Enfeeble',meta='Cast on Elemental Ailment',supports={'Efficiency II','Prolonged Duration II'},body=true,dropHerald=true}
  end
 end
 for _,case in ipairs(cases) do
  local ok,err=xpcall(function()
   loadBuildFromXML(read('/out/input/'..id..'-'..mode..'.xml'),id..'/'..case.name);frame();select(main)
   local before=rawMetrics();local baseResource=(isDagger and resourceDagger or resourceSword)(build,select,group,id)
   local changes={};if case.dropHerald then deactivate('Herald of Thunder');changes[#changes+1]='Removed Herald of Thunder; on-kill mapping effect lost' end
   if case.dropVitality then local yes=removeSupport('Time of Need','Vitality I');changes[#changes+1]=yes and 'Removed Vitality I; passive life regeneration lost' or 'Vitality I absent' end
   local body=case.body and bodySpirit(mode=='ideal100') or nil
   -- A full nine-slot dagger setup cannot acquire a tenth skill. This explicit
   -- alternative retains EK's Impale but relinquishes the supplemental Jagged Edge.
   if isDagger then local req=requirements(main);if req.slots.used>=req.slots.limit then
    local _,j=activeGroup('Jagged Edge');if j then deactivate('Jagged Edge');changes[#changes+1]='Removed Jagged Edge to pay skill slot/Spirit; supplemental impale effect lost, EK Impale retained' end
   end end
   local curse=makeCurse(case.meta,case.curse,case.supports,mode=='ideal100' and 20 or 0)
   local req=requirements(main);select(main);local after=rawMetrics();local resources=(isDagger and resourceDagger or resourceSword)(build,select,group,id)
   local cm=curse.metrics;local period=(cm.Duration or 0)*.9;local added,castFraction=0,0;local reasons={}
   if not req.ok then for _,p in ipairs(req.problems) do reasons[#reasons+1]=p end end
   if not curse.compatible then reasons[#reasons+1]='Support did not apply' end
   if after.SpiritUnreserved<0 then reasons[#reasons+1]='Insufficient Spirit' end
   if case.meta=='Blasphemy' then
    if not curse.isAura or curse.triggeredBy~='SupportBlasphemyPlayer' then reasons[#reasons+1]='Curse did not become Blasphemy aura' end
   elseif case.meta=='Cast on Critical' or case.meta=='Cast on Elemental Ailment' then
    if not cm.SkillTriggerRate or cm.SkillTriggerRate<=0 or not cm.EnergyPerSecond or cm.EnergyPerSecond<=0 then reasons[#reasons+1]='No native automatic energy source; self-cast fallback is not automation'
    else added=cm.ManaPerSecondCost or 0 end
   else
    if period<=0 then reasons[#reasons+1]='Unknown curse duration' else added=(cm.ManaCost or 0)/period;castFraction=(cm.Time or 0)/period end
   end
   resources.basePanelNet=resources.netAfterUtility;resources.curseAdditionalManaPerSecond=added;resources.netAfterUtility=resources.netAfterUtility-added
   resources.curseOpeningCost=case.meta=='Blasphemy' and 0 or cm.ManaCost or 0
   resources.burstCost=resources.burstCost+resources.curseOpeningCost;resources.manaAfterZeroRecoveryBurst=resources.availableMana-resources.burstCost
   if resources.netAfterUtility<20 then reasons[#reasons+1]='Full-panel resource stress margin below20 mana/s' end
   if resources.manaAfterZeroRecoveryBurst<0 then reasons[#reasons+1]='Opening exceeds available mana' end
   if resources.conduitThreshold and resources.manaAfterZeroRecoveryBurst<=resources.conduitThreshold then reasons[#reasons+1]='Opening crosses Necromantic Conduit35% mana threshold' end
   local ratio=after.TotalDPS/before.TotalDPS;local phys=after.PhysicalMaximumHitTaken/before.PhysicalMaximumHitTaken
   if ratio<=1.005 and phys<=1.02 then reasons[#reasons+1]='No material native damage or single-hit defence gain' end
   local file=id..'-'..mode..'-'..case.name..'.xml';select(main)
   build.notesTab.controls.edit:SetText('v1.3 conditional automation/curse candidate. Source v1.2 '..id..'/'..mode..'. Curse must actually reach the target. Native component DPS and max hit are not a full rotation or gameplay TTK. Changes: '..table.concat(changes,'; ')..'. See automation-transfer-v13.json for resources, prefix proof, coverage assumptions and independent audit status.')
   write('/out/'..file,assert(build:SaveDB(file)))
   local accepted=#reasons==0
   rows[#rows+1]={id=id,mode=mode,case=case.name,file=file,before=before,after=after,baseResource=baseResource,resourceStress=resources,curse=curse,requirements=req,changes=changes,bodyPrefix=body,damageRatio=ratio,physicalMaxHitRatio=phys,manualCastFraction=castFraction,manualSteadyComponentRatio=ratio*(1-castFraction),manualRefreshPeriod=period,acceptedPreaudit=accepted,rejectionReasons=reasons,automation=case.meta~=case.curse}
   write('/out/automation-transfer-v13-progress.json',json.encode({results=rows,errors=errors},{indent=true})..'\n')
   if accepted then auditManifest(id..'/'..mode..'/'..case.name,file,main,after) end
   print('TRANSFER13',id,mode,case.name,accepted,after.TotalDPS,after.PhysicalMaximumHitTaken,after.SpiritUnreserved,resources.netAfterUtility,table.concat(reasons,'; '))
  end,debug.traceback)
  if not ok then errors[#errors+1]={id=id,mode=mode,case=case.name,error=err};print('TRANSFER13_ERROR',id,case.name,tostring(err)) end
 end
end end
write('/out/automation-transfer-v13.json',json.encode({engineCommit='3d6df1a6600976d50131baa5698e606f31e51db5',results=rows,errors=errors,scope='Conditional native curse/automation substitutions. Trigger rates are native one-source snapshots, not proof of actual complete rotation uptime. No final recommendation until fresh independent reimport.'},{indent=true})..'\n')
write('/out/automation-audit-inputs.json',json.encode(audits,{indent=true})..'\n')
if #errors>0 then os.exit(1) end
