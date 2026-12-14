-- Final, deliberately small search. Input is a reviewed manifest:
-- {campaignQuestPoints:24,olrothQuestPoints:1,questEvidence:'URL',
-- grandExpeditionRewards:{Olroth:true,Vorana:true,Uhtred:true,Medved:true},results:
-- [{id:'MM-07B',mode:'universal',file:'V12-...-weapon-finish.xml'}, ...]}.
-- The original 120-point profiles remain untouched as controls.
local source=assert(json.decode(read('/out/ideal-swords-v12-final-inputs.json')))
assert(source.campaignQuestPoints==24 and source.olrothQuestPoints==1,'verified 24 campaign + 1 Olroth quest points required')
assert(type(source.questEvidence)=='string' and #source.questEvidence>0,'quest source gate')
for _,name in ipairs({'Olroth','Vorana','Uhtred','Medved'}) do assert(source.grandExpeditionRewards and source.grandExpeditionRewards[name]==true,'unconfirmed Grand Expedition reward '..name) end
local rows,errors={},{ }
local resourceBudget=dofile('/lab/lab/sword-resource-v12.lua')
local scope={maxFrontierCandidates=8,maxAddedPath=3,leafSwaps=0,campaignOrdinary=123,completeOrdinary=124,globalOptimum=false,questEvidence=source.questEvidence}
local geTitle='Verified Grand Expedition quest rewards — acquired'
local geText='+5% to all Elemental Resistances\n+10 to Spirit\n5% increased maximum Life\n5% increased maximum Mana'
local function noCustomMods()
 local c,input=config();local cfg=c.configSets[c.activeConfigSetId]
 assert(not input.customMods or input.customMods:match('^%s*$'),'campaign input must not already have custom mods')
 for _,block in ipairs(cfg.customModsList or {}) do assert((block.text or ''):match('^%s*$'),'campaign input must not already have Grand Expedition or custom mods') end
end
local function applyGrandExpedition()
 noCustomMods();local c,input=config();local cfg=c.configSets[c.activeConfigSetId]
 local before=swordSnapshot()
 cfg.customModsList={{title=geTitle,enabled=true,text=geText}};input.customMods=nil;c:BuildModList();frame()
 local after=swordSnapshot();assert(after.Spirit==before.Spirit+10 and after.Life>before.Life and after.Mana>before.Mana,'Grand Expedition rewards did not all apply')
 return {title=geTitle,text=geText,source='https://poe2db.tw/us/Quest',acquired={'Olroth','Vorana','Uhtred','Medved'},olrothPointHandledInTree=true}
end
local function score(m,b,mode)
 if not eligible(m) then return -1 end
 local d=m.TotalDPS/b.TotalDPS;local h=m.PhysicalMaximumHitTaken/b.PhysicalMaximumHitTaken;local e=m.EnergyShield/b.EnergyShield
 return mode=='recovery' and (h*e^.20*d^.20) or (d*h^.20*e^.10)
end
local function safe(n)
 return n and not n.ascendancyName and not n.unlockConstraint and not n.variantRequirement and n.type~='ClassStart' and n.type~='AscendClassStart' and n.type~='Keystone' and n.type~='Mastery' and not n.isMultipleChoice and not n.isMultipleChoiceOption and not n.isMultipleChoiceVariant
end
local function heuristic(n,mode)
 if n.type=='Socket' then return 75 end
 local s=table.concat(n.sd or n.stats or {},' '):lower();local v=0
 if s:find('energy shield',1,true) then v=v+(mode=='recovery' and 75 or 28) end
 if s:find('attack speed',1,true) or s:find('skill speed',1,true) then v=v+65 end
 if s:find('lightning damage',1,true) or s:find('elemental damage',1,true) or s:find('melee damage',1,true) or s:find('attack damage',1,true) then v=v+40 end
 if s:find('critical',1,true) then v=v+50 end
 if s:find('mana regeneration',1,true) or s:find('cost efficiency',1,true) then v=v+35 end
 if s:find('maximum mana',1,true) then v=v+15 end
 if s:find('damage',1,true) then v=v+8 end
 if s:find('life',1,true) and not s:find('leech',1,true) then v=v+12 end
 if s:find('spell',1,true) or s:find('minion',1,true) or s:find('totem',1,true) or s:find('trap',1,true) or s:find('mine',1,true) then v=v-80 end
 if s:find('penetrat',1,true) then v=v-20 end
 if s:find('on kill',1,true) or s:find('recently',1,true) then v=v-20 end
 return v
end
local function candidates(remaining,mode)
 local out={}
 for id,n in pairs(build.spec.nodes) do
  local cost=n.path and #n.path or 999
  if not n.alloc and safe(n) and not n.isAttribute and cost>=1 and cost<=math.min(remaining,3) then
   local pathOK=true;for _,p in ipairs(n.path) do if not safe(p) then pathOK=false end end
   local h=heuristic(n,mode)/cost
   if pathOK and h>0 then out[#out+1]={id=id,name=n.dn or n.name,cost=cost,heuristic=h} end
  end
 end
 table.sort(out,function(a,b)return a.heuristic==b.heuristic and a.id<b.id or a.heuristic>b.heuristic end)
 while #out>8 do table.remove(out) end;return out
end
local function jewel(nodeId,mode)
 local base=mode=='recovery' and 'Sapphire' or 'Emerald'
 local mods=mode=='recovery' and {'JewelEnergyShield','JewelElementalDamage','JewelManaRegeneration','JewelCriticalDamage'} or {'JewelLightningDamage','JewelElementalDamage','JewelAttackSpeed','JewelCriticalDamage'}
 local item=new('Item'):Item('Rarity: RARE\nV12 Final Ordinary Jewel\n'..base..'\nItem Level: 80\nImplicits: 0\n');item.explicitModLines={};local proof={};local groups,counts={}, {Prefix=0,Suffix=0}
 for _,id in ipairs(mods) do
  local m=assert(data.itemMods.Jewel[id]);assert(positive(m,item.base) and m.level<=80,'jewel pool '..id);assert(not groups[m.group]);groups[m.group]=true;counts[m.type]=counts[m.type]+1
  local lines={};for _,line in ipairs(m) do local s=rollMax(line);lines[#lines+1]=s;item.explicitModLines[#item.explicitModLines+1]={line=s,modTags=m.modTags,[m.type]=true} end
  proof[#proof+1]={id=id,group=m.group,type=m.type,level=m.level,lines=lines}
 end
 assert(counts.Prefix==2 and counts.Suffix==2);item:BuildAndParseRaw();parsed(item.explicitModLines,'final jewel');equip('Jewel '..nodeId,item)
 return {node=nodeId,base=base,affixes=proof,raw=item:BuildRaw()}
end
local function allocate(id,mode)
 local spec=build.spec;local before={};for k in pairs(spec.allocNodes) do before[k]=true end
 spec:AllocNode(assert(spec.nodes[id]));spec:BuildAllDependsAndPaths();frame();local added,jewels={},{}
 for k,n in pairs(spec.allocNodes) do if not before[k] then
  if n.isAttribute then spec:SwitchAttributeNode(k,assert(spec:GetAttributeIndexForNodeId(k,'Intelligence'))) end
  added[#added+1]={id=k,name=n.dn or n.name,stats=n.sd or n.stats,type=n.type}
 end end
 spec:BuildAllDependsAndPaths();frame()
 for _,n in ipairs(added) do if n.type=='Socket' then jewels[#jewels+1]=jewel(n.id,mode) end end
 local attrOK,attrs=fixAttrs();table.sort(added,function(a,b)return a.id<b.id end)
 return attrOK,added,jewels,attrs
end
local function export(rec,suffix)
 local file='V12-'..rec.id..'-'..rec.mode..'-'..suffix..'.xml';select('Charged Slash');write('/out/'..file,assert(build:SaveDB(file)));return file
end
local function finishArmourRunes()
 local changes={}
 for _,slot in ipairs({'Body Armour','Helmet','Gloves','Boots'}) do
  local item=new('Item'):Item(equipped(slot):BuildRaw());local changed=false
  for index,name in ipairs(item.runes or {}) do
   local target=name=='Greater Iron Rune' and 'Perfect Iron Rune' or name=='Greater Inspiration Rune' and 'Perfect Inspiration Rune' or nil
   if target then
    assert(data.itemMods.Runes[target] and data.itemMods.Runes[target].armour,'missing ordinary perfect armour rune')
    item.runes[index]=target;changed=true;changes[#changes+1]={slot=slot,index=index,from=name,to=target}
   end
  end
  if changed then item:UpdateRunes();item:BuildAndParseRaw();equip(slot,item) end
 end
 return changes
end
local function finishSkills()
 setSupports('Blade Conduit',{'Efficiency II','Persistent Ground II','Shock','Lasting Shock','Innervate'})
 addSkill('Shock and Awe',20);local _,g=group('Shock and Awe');g.gemList[1].level=20;g.gemList[1].quality=20;g.gemList[1].corruptLevel=0;g.gemList[1].corrupted=false
 build.skillsTab:ProcessSocketGroup(g);frame()
 setSupports('Shock and Awe',{'Efficiency II','Prolonged Duration II','Lightning Attunement','Elemental Armament II'})
 -- Equipped and bound, but its Glory-gated global buff is inactive in the
 -- baseline. The pinned engine lacks the flat-lightning buff mapping.
 g.gemList[1].enableGlobal1=false;build.skillsTab:ProcessSocketGroup(g);frame()
 setConfig({conditionKilledShockedLast3Seconds=false,conditionKilledRecently=false})
 fixAttrs();build.skillsTab:UpdateGlobalGemCountAssignments()
 local slots={used=GlobalGemAssignments.GemGroupCount,limit=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'SkillSlots')}
 assert(slots.used<=slots.limit,'final sword skill slot limit')
 return {skillSlots=slots,boundActions=7,shockAndAweBuffActive=false,innervateActivationAssumed=false,source='https://mobalytics.gg/poe-2/builds/woolie-cyclone-duelist'}
end
local function upgradeGem(id)
 local original=assert(build:SaveDB('corruption-control'));local _,initialGroup=group('Charged Slash');local initialGem=initialGroup.gemList[1];local initial=swordSnapshot()
 local initialSupports={};for i=2,#initialGroup.gemList do initialSupports[#initialSupports+1]=initialGroup.gemList[i].nameSpec end
 local initialStress=resourceBudget(build,select,group,id)
 local control={naturalLevel=initialGem.level,corruptLevel=initialGem.corruptLevel or 0,corrupted=initialGem.corrupted==true,quality=initialGem.quality,effectiveBaseLevel=initialGem.level+(initialGem.corruptLevel or 0),supports=initialSupports,metrics=initial,resourceStress=initialStress,valid=eligible(initial) and initialStress.valid}
 local tested={};local best=control.valid and control or nil
 local function evaluate(corruption,supports,repair)
  loadBuildFromXML(original,'corruption');frame();local _,g=group('Charged Slash');local gem=g.gemList[1]
  -- The PoB UI stores a natural level 20 plus corruptLevel=1, not an ordinary
  -- level 21 plus another corruption level. Quality remains exactly 20.
  gem.level=20;gem.quality=20;gem.corrupted=corruption==1;gem.corruptLevel=corruption
  build.skillsTab:ProcessSocketGroup(g);frame();setSupports('Charged Slash',supports);local attrOK,attrs=fixAttrs();local m=swordSnapshot();local active=build.calcsTab.mainEnv.player.mainSkill
  local stress=resourceBudget(build,select,group,id)
  local r={naturalLevel=20,corruptLevel=corruption,corrupted=corruption==1,quality=20,effectiveBaseLevel=20+corruption,nativeEffectLevel=active.activeEffect.level,supports=cp(supports),resourceRepair=repair,metrics=m,resourceStress=stress,attributes=attrs,valid=attrOK and eligible(m) and stress.valid}
  tested[#tested+1]=r
  if r.valid and (not best or m.TotalDPS>best.metrics.TotalDPS) then best=r end
 end
 for _,corruption in ipairs({0,1}) do evaluate(corruption,initialSupports,false) end
 -- A narrowly scoped correction if the new seventh action makes all current
 -- damage links fail the complete-action mana gate. No support permutation.
 if not best then
  local repair=cp(initialSupports);local hasEfficiency=false;for _,name in ipairs(repair) do if name=='Efficiency II' then hasEfficiency=true end end
  if not hasEfficiency then
   local changed=false
   for _,target in ipairs({'Lightning Mastery','Chaos Attunement','Rapid Attacks II'}) do
    for i,name in ipairs(repair) do if not changed and name==target then repair[i]='Efficiency II';changed=true end end
   end
   if changed then for _,corruption in ipairs({0,1}) do evaluate(corruption,repair,true) end end
  end
 end
 assert(best,'neither ordinary nor corrupted level20 is valid')
 loadBuildFromXML(original,'corruption');frame();local _,g=group('Charged Slash');local gem=g.gemList[1]
 gem.level=best.naturalLevel;gem.quality=best.quality;gem.corrupted=best.corrupted;gem.corruptLevel=best.corruptLevel;build.skillsTab:ProcessSocketGroup(g);frame();setSupports('Charged Slash',best.supports);fixAttrs()
 return {control=control,tested=tested,pick=best}
end
local function innervateProbe(rec)
 local xml=assert(build:SaveDB('innervate-control'));local before=swordSnapshot();local c=config();local cfg=c.configSets[c.activeConfigSetId]
 local title='Conditional model sensitivity — Innervate proc active'
 local value='Gain 25% of Damage as Extra Lightning Damage'
 local mods,extra=modLib.parseMod(value);assert(mods and #mods>0 and not extra,'Innervate sensitivity modifier parser')
 cfg.customModsList[#cfg.customModsList+1]={title=title,enabled=true,text=value};c:BuildModList();frame()
 local after=swordSnapshot();local out={off=before,on=after,ratio=after.TotalDPS/before.TotalDPS,
  title=title,text=value,source='https://poe2db.tw/us/Innervate',conditional=true,
  condition='Blade Conduit with Innervate has shocked or electrocuted a target within the last 5 seconds. Its 50% less shock chance and support-slot cost are present in both off/on builds.',
  note='Explicit isolated model sensitivity for a stale activation gate. No kill checkbox, measured proc uptime, or extra Shock effect is assumed. This custom block must not enter the core profile.'}
 build.notesTab.controls.edit:SetText(table.concat({'CONDITIONAL MODEL SENSITIVITY: Innervate proc active',out.condition,out.note,'Source: '..out.source,'The ordinary complete124 profile has no Innervate custom damage block.'},'\n'))
 out.file=export(rec,'innervate-proc-sensitivity');loadBuildFromXML(xml,rec.id);frame();return out
end
local function enabled(name,value)
 local _,g=group(name);if g then g.enabled=value;build.skillsTab:ProcessSocketGroup(g);frame() end
end
local function bannerProbe(rec)
 local xml=assert(build:SaveDB('final-map-control'));local out={mapping=swordSnapshot(),conditions='Full Glory collected, Banner manually placed, player inside Aura; duration-limited. No permanent uptime assumed.',knownGap='Native WarBannerPlayer lacks the +25% increased Attack Speed stat mapping; native off/on measures damage and accuracy only.'}
 enabled('Herald of Thunder',false);addSkill('War Banner',20);local _,g=group('War Banner');g.gemList[1].level=20;g.gemList[1].quality=20;g.gemList[1].corrupted=false;g.gemList[1].corruptLevel=0;build.skillsTab:ProcessSocketGroup(g);frame()
 setSupports('War Banner',{'Prolonged Duration II','Magnified Area II',"Daresso's Passion"});fixAttrs()
 setConfig({bannerPlanted=false});out.off=swordSnapshot();out.banner=actionData('War Banner');out.offValid=eligible(out.off)
 build.notesTab.controls.edit:SetText(table.concat({'BOSS LOADOUT: Banner equipped, not planted. Herald replaced to preserve Spirit and skill slots.',out.conditions,out.knownGap,'Shock and Awe and Innervate proc bonuses are not enabled in this sensitivity.'},'\n'));out.offFile=export(rec,'boss-banner-off')
 setConfig({bannerPlanted=true});out.on=swordSnapshot();out.onValid=eligible(out.on);out.nativeRatio=out.on.TotalDPS/out.off.TotalDPS
 build.notesTab.controls.edit:SetText(table.concat({'CONDITIONAL BOSS WINDOW: Banner planted, player inside Aura.',out.conditions,out.knownGap,'Shock and Awe and Innervate proc bonuses are not enabled. Native missing attack speed also understates the real mana cost in this window.'},'\n'));out.onFile=export(rec,'boss-banner-on-conditional')
 loadBuildFromXML(xml,rec.id);frame();return out
end
for _,rec in ipairs(assert(source.results)) do if include(rec.id) then
 local ok,err=xpcall(function()
  loadBuildFromXML(read('/out/'..rec.file),rec.id);frame();assert(build.characterLevel==100,'finalize expects level100');assert(count().ordinary==120 and count().asc==8,'finalize expects120+8 control');noCustomMods()
  local quests=finishSwordQuestOptions();local row={id=rec.id,mode=rec.mode,input=rec.file,quests=quests,control120=swordSnapshot(),steps={}}
  row.runeFinish=finishArmourRunes();row.skillFinish=finishSkills();row.afterFinish120=swordSnapshot()
  for _,goal in ipairs({123,124}) do
   if goal==124 then row.grandExpedition=applyGrandExpedition() end
   while count().ordinary<goal do
    local before=count().ordinary;local remaining=goal-before;local base=swordSnapshot();local xml=assert(build:SaveDB('last-points'));local tested,best={},nil
    for _,candidate in ipairs(candidates(remaining,rec.mode)) do
     loadBuildFromXML(xml,rec.id);frame();local attrOK,added,jewels,attrs=allocate(candidate.id,rec.mode);local m=swordSnapshot();local points=count().ordinary-before
     local valid=attrOK and eligible(m) and points>=1 and points<=remaining
     local s=valid and score(m,base,rec.mode) or -1;local rank=s>0 and s^(1/points)-1 or -1
     local r={node=candidate.id,name=candidate.name,metrics=m,valid=valid,score=s,rank=rank,points=points,added=added,jewels=jewels,attributes=attrs};tested[#tested+1]=r
     if valid and (not best or rank>best.rank) then best=r end
    end
    assert(best,'no valid final point extension');loadBuildFromXML(xml,rec.id);frame();allocate(best.node,rec.mode)
    row.steps[#row.steps+1]={before=before,after=count().ordinary,goal=goal,pick=best,tested=tested}
    print('IDEAL_SWORDS12_FINAL_POINT',rec.id,rec.mode,count().ordinary,best.node,swordSnapshot().TotalDPS)
   end
   assert(count().ordinary==goal)
   if goal==123 then
    -- Campaign completion must be independently usable without the Grand
    -- Expedition mana reward. Validate its gem and complete utility budget,
    -- then restore the common control so the 124-point choice is independent.
    local campaignControl=assert(build:SaveDB('campaign-pre-gem-control'))
    local campaignGem=upgradeGem(rec.id);local campaignStress=resourceBudget(build,select,group,rec.id)
    row.campaign123={metrics=swordSnapshot(),file=export(rec,'campaign123'),count=count(),gem=campaignGem,resourceStress=campaignStress}
    assert(campaignStress.valid,'campaign123 complete-action resource gate')
    loadBuildFromXML(campaignControl,rec.id);frame()
   end
  end
  row.gem=upgradeGem(rec.id);row.final=swordSnapshot();row.resourceStress=resourceBudget(build,select,group,rec.id);row.count=count();row.charged=actionData('Charged Slash');row.earthrend=actionData('Earthrend');row.herald=actionData('Herald of Thunder');row.conduit=actionData('Blade Conduit');row.convalescence=actionData('Convalescence');row.shockAndAwe=actionData('Shock and Awe')
  assert(eligible(row.final) and row.resourceStress.valid and row.count.ordinary==124 and row.count.asc==8)
  row.file=export(rec,'complete124');row.banner=bannerProbe(rec);row.innervate=innervateProbe(rec);rows[#rows+1]=row
  write('/out/ideal-swords-v12-finalize.json',json.encode({results=rows,errors=errors,scope=scope},{indent=true})..'\n')
  print('IDEAL_SWORDS12_FINAL',rec.id,rec.mode,row.final.TotalDPS,row.final.EnergyShield,row.final.PhysicalMaximumHitTaken,row.final.netNoLeech,row.gem.pick.corruptLevel,row.banner.nativeRatio)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,mode=rec.mode,error=tostring(err)};print('IDEAL_SWORDS12_FINAL_ERROR',rec.id,rec.mode,err) end
end end
write('/out/ideal-swords-v12-finalize.json',json.encode({results=rows,errors=errors,scope=scope},{indent=true})..'\n')
print('IDEAL_SWORDS12_FINAL_DONE',#rows,#errors);if #errors>0 then os.exit(1) end
