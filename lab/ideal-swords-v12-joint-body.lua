-- Follow-up to test a joint HowA + global elemental weapon prefixes + ES
-- armour architecture, paying resistance and attribute opportunity costs.
local source=assert(json.decode(read('/out/ideal-swords-v12-level100.json')))
local variantLevel=tonumber(os.getenv('LAB_SWORD_JOINT_LEVEL') or '100')
assert(variantLevel==90 or variantLevel==100,'LAB_SWORD_JOINT_LEVEL must be 90 or 100')
local caseFilter=os.getenv('LAB_SWORD_JOINT_CASES') or ''
local labels={};for _,name in ipairs({'utility-finish','rare-intelligence','breach-mana','howa-combined','howa-intelligence','howa-astramentis'}) do
 if caseFilter=='' or (','..caseFilter..','):find(','..name..',',1,true) then labels[#labels+1]=name end
end
assert(#labels>0,'no matching LAB_SWORD_JOINT_CASES')
local reportPath='/out/ideal-swords-v12-joint'..(variantLevel==90 and '-practical90' or '')..'.json'
local rows,errors={},{ }
local function groupsFor(rec,slot)
 local result
 for _,r in ipairs(rec.gearProof) do if r.slot==slot and r.groups then result=cp(r.groups) end end
 return assert(result,'missing affix provenance '..slot)
end
local function optionalReplace(a,from,to)
 for i,v in ipairs(a) do if v==from then a[i]=to;return true end end;return false
end
local function currentSups(name)
 local _,g=group(name);local r={};for i=2,#g.gemList do if g.gemList[i].enabled~=false then r[#r+1]=g.gemList[i].nameSpec end end;return r
end
local function setLevel(name,level,q)
 local _,g=group(name);g.gemList[1].level=level;g.gemList[1].quality=q;build.skillsTab:ProcessSocketGroup(g);frame()
end
local function utilityFinish()
 setLevel('Convalescence',15,20);setSupports('Convalescence',{'Cooldown Recovery II','Prolonged Duration II','Efficiency II'})
 setSupports('Blade Conduit',{'Efficiency II','Persistent Ground II','Shock','Lasting Shock','Magnified Area II'})
 setSupports('Sand Scour',{'Efficiency II','Rage II','Defensive Stance','Cleaving Stance','Culling Strike II'})
 -- Shock Siphon and Shock Conduction II remain parseable legacy gems but
 -- cannot be obtained. Herald gains available clear/CC supports instead.
 local _,herald=group('Herald of Thunder')
 if herald and herald.enabled~=false then
  setSupports('Herald of Thunder',{'Lightning Attunement','Elemental Armament II','Lightning Mastery','Magnified Area II','Electrocute'})
 elseif herald then
  -- The Astramentis branch intentionally disables Herald to pay its Spirit
  -- loss. Strip legacy supports without selecting a disabled active effect.
  herald.gemList={herald.gemList[1]};build.skillsTab:ProcessSocketGroup(herald);frame()
 end
 fixAttrs()
end
local function equipmentFinish(rec,proof)
 local belt=groupsFor(rec,'Belt');local seen=false;for _,g in ipairs(belt) do if g=='BeltIncreasedCharmDuration' then seen=true end end
 if not seen then belt[#belt+1]='BeltIncreasedCharmDuration' end
 rare('Belt',belt,proof)
 -- Upper ordinary base implicits. Live 1.0 belt cap is two charm slots;
 -- pinned base data still says (1-3). A separate real Act 2 reward supplies
 -- the third slot in the final postprocessor; it is not an item modifier.
 -- Enchants, anoints, socketed runes and catalysts remain separate modifiers.
 for _,slot in ipairs(slots) do
  local old=equipped(slot)
  if old.rarity=='RARE' and type(old.base.implicit)=='string' and old.base.implicit~='' then
   local item=new('Item'):Item(old:BuildRaw());item.implicitModLines={};local index=0
   for line in old.base.implicit:gmatch('[^\n]+') do
    index=index+1;local value=rollMax(line)
    if slot=='Belt' and value:match('^Has %d+ Charm Slot') then value='Has 2 Charm Slot' end
    item.implicitModLines[#item.implicitModLines+1]={line=value,modTags=old.base.implicitModTypes and old.base.implicitModTypes[index]}
   end
   item:BuildAndParseRaw();equip(slot,item);proof[#proof+1]={slot=slot,ordinaryBaseImplicit=true,base=item.baseName,liveBeltCharmCap=slot=='Belt' and 2 or nil,raw=item:BuildRaw()}
  end
 end
end
local function breachRings(rec,withHowa,proof)
 for _,slot in ipairs({'Ring 1','Ring 2'}) do
  local g=groupsFor(rec,slot)
  if withHowa and slot=='Ring 1' then optionalReplace(g,'Intelligence','FireResistance') end
  local item=new('Item'):Item('Rarity: RARE\nV12 Breach Mana Ring\nBreach Ring\nItem Level: 85\nImplicits: 1\n+20% to Maximum Quality')
  equip(slot,item);rare(slot,g,proof)
  item=new('Item'):Item(equipped(slot):BuildRaw());item.catalyst=2;item.catalystQuality=40;item:BuildAndParseRaw();equip(slot,item)
  proof[#proof+1]={slot=slot,catalyst='Neural',quality=40,baseMaximumQuality=40,raw=item:BuildRaw()}
 end
end
local function optimizeMain()
 local xml=assert(build:SaveDB('joint-support'));local _,g=group('Charged Slash');local original=currentSups('Charged Slash');local options={{level=g.gemList[1].level,supports=original},{level=20,supports=original}}
 local mastery=false;for _,s in ipairs(original) do if s=='Lightning Mastery' then mastery=true end end
 if not mastery then local a,changed={},false;for i,s in ipairs(original) do a[i]=s;if s=='Efficiency II' then a[i]='Lightning Mastery';changed=true end end;if changed then options[#options+1]={level=20,supports=a} end end
 local tested,best={},nil
 for _,o in ipairs(options) do
  loadBuildFromXML(xml,'joint-support');frame();setLevel('Charged Slash',o.level,20);local _,compatible=setSupports('Charged Slash',o.supports);local attrOK=fixAttrs();local m=swordSnapshot();local r={level=o.level,supports=o.supports,metrics=m,valid=compatible and attrOK and eligible(m)};tested[#tested+1]=r
  if r.valid and (not best or m.TotalDPS>best.metrics.TotalDPS) then best=r end
 end
 loadBuildFromXML(xml,'joint-support');frame()
 if best then setLevel('Charged Slash',best.level,20);setSupports('Charged Slash',best.supports);fixAttrs() end
 return tested,best
end
local function allSurplusToInt()
 local changes={}
 for attempt=1,70 do
  local m=swordSnapshot();local target
  for _,kind in ipairs({{'Strength','Str','ReqStr'},{'Dexterity','Dex','ReqDex'}}) do
   if m[kind[2]]-(m[kind[3]] or 0)>=5 then target=kind;break end
  end
  if not target then break end
  local ids={};for id,n in pairs(build.spec.allocNodes) do if n.isAttribute and (n.dn==target[1] or n.name==target[1]) then ids[#ids+1]=id end end
  table.sort(ids);if not ids[1] then break end
  local id=ids[1];local old=assert(build:SaveDB('attributes'))
  build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,'Intelligence')));build.spec:BuildAllDependsAndPaths();frame()
  local after=swordSnapshot()
  if not eligible(after) or after.PhysicalMaximumHitTaken<6000 or after.Life<2000 then loadBuildFromXML(old,'attributes');frame();break end
  changes[#changes+1]={id=id,from=target[1],to='Intelligence',damage=after.TotalDPS,mana=after.netNoLeech,physicalMaxHit=after.PhysicalMaximumHitTaken}
 end
 return changes
end
local function snapshotMinionModes(name)
 local _,g=group(name);local out={}
 for j,a in ipairs(g.displaySkillList or {}) do if a.activeEffect.grantedEffect.name=='Living Lightning' then
  select(name,j,1);local active=build.calcsTab.mainEnv.player.mainSkill;local minion=build.calcsTab.mainEnv.minion
  if minion then
   local src=active.activeEffect.srcInstance;local opts={}
   for index,skill in ipairs(minion.activeSkillList) do opts[#opts+1]={index=index,name=skill.activeEffect.grantedEffect.name,id=skill.activeEffect.grantedEffect.id} end
   for _,opt in ipairs(opts) do
    src.skillMinionSkill=opt.index;src.skillMinionSkillCalcs=opt.index;frame()
    local mn=build.calcsTab.mainEnv.minion;local m={}
    if mn then for _,k in ipairs({'TotalDPS','AverageDamage','Speed','HitChance','MinionLimit','Time','HitTime'}) do if type(mn.output[k])=='number' then m[k]=mn.output[k] end end end
    out[#out+1]={effectIndex=j,effectId=a.activeEffect.grantedEffect.id,minionSkill=opt,metrics=m}
   end
   -- The matching attack, not the default MeleeStep, is the useful selection.
   for _,opt in ipairs(opts) do if opt.id=='LivingLightningZapAttack' or opt.id=='LivingLightningZapAttackTwo' then src.skillMinionSkill=opt.index;src.skillMinionSkillCalcs=opt.index;frame();break end end
  end
 end end
 return out
end
for _,rec in ipairs(source.results) do if include(rec.id) then
 for _,label in ipairs(labels) do
  local ok,err=xpcall(function()
   local inputFile=variantLevel==90 and assert(rec.practicalFile,'missing practical90 input') or rec.file
   loadBuildFromXML(read('/out/'..inputFile),rec.id);frame();assert(build.characterLevel==variantLevel,'wrong input level');local quests=finishSwordQuestOptions();select('Charged Slash');local proof,attributes={},{}
   if label~='utility-finish' then
    local g=groupsFor(rec,'Body Armour');if optionalReplace(g,'LightningResistance','Intelligence') then rare('Body Armour',g,proof) end
   end
   if label:match('^howa') then
    local g=groupsFor(rec,'Ring 1');if optionalReplace(g,'Intelligence','FireResistance') then rare('Ring 1',g,proof) end
    unique('Gloves','Hand of Wisdom and Action\nSpiral Wraps\nItem Level: 85\nQuality: 20\nImplicits: 0\n+25 to Dexterity\n+25 to Intelligence\n1% increased Attack Speed per 20 Dexterity\nAdds 1 to 10 Lightning Damage to Attacks per 20 Intelligence',proof,'Greater Iron Rune')
    if label=='howa-astramentis' then
     unique('Amulet','Astramentis\nStellar Amulet\nItem Level: 85\nCatalyst: Adaptive\nCatalystQuality: 20\nImplicits: 1\n{tags:attribute}+7 to all Attributes\n{tags:attribute}+100 to all Attributes\n{tags:physical,attack}-4 Physical Damage taken from Attack Hits',proof)
     anoint(rec.id=='MM-07B' and rec.mode=='recovery' and 'Heavy Buffer' or 'Brain Storm',proof)
     local _,herald=group('Herald of Thunder');herald.enabled=false;build.skillsTab:ProcessSocketGroup(herald);frame()
     breachRings(rec,true,proof)
    end
    if label=='howa-intelligence' or label=='howa-astramentis' then attributes=allSurplusToInt() end
   end
   if label=='breach-mana' then breachRings(rec,false,proof) end
   equipmentFinish(rec,proof);utilityFinish();local checks,pick=optimizeMain();local m=swordSnapshot();local valid=eligible(m);local main=build.calcsTab.mainEnv.player.mainSkill
   local r={id=rec.id,mode=rec.mode,level=variantLevel,case=label,input=inputFile,quests=quests,proof=proof,attributeChanges=attributes,supportChecks=checks,supportPick=pick,metrics=m,valid=valid,cannotShock=main.skillModList:Flag(nil,'CannotShock'),count=count(),convalescence=actionData('Convalescence'),conduit=actionData('Blade Conduit'),sand=actionData('Sand Scour'),herald=actionData('Herald of Thunder'),livingLightning=snapshotMinionModes('Earthrend')}
   local file='V12-'..rec.id..'-'..rec.mode..'-'..(variantLevel==90 and 'practical90-' or '')..label..'.xml';select('Charged Slash');write('/out/'..file,assert(build:SaveDB(file)));r.file=file
   rows[#rows+1]=r;write(reportPath,json.encode({results=rows,errors=errors,level=variantLevel},{indent=true})..'\n')
   print('IDEAL_SWORDS12_JOINT',r.id,r.mode,label,r.valid,m.TotalDPS,m.EnergyShield,m.PhysicalMaximumHitTaken,m.netNoLeech,m.Int)
  end,debug.traceback)
  if not ok then errors[#errors+1]={id=rec.id,mode=rec.mode,case=label,error=tostring(err)};print('IDEAL_SWORDS12_JOINT_ERROR',rec.id,rec.mode,label,err) end
 end
end end
write(reportPath,json.encode({results=rows,errors=errors,level=variantLevel},{indent=true})..'\n')
print('IDEAL_SWORDS12_JOINT_DONE',#rows,#errors);if #errors>0 then os.exit(1) end
