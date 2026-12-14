-- Independent fresh-import audit. Run from the pinned PoB src directory.
-- Does not call the optimisation helpers or change any imported configuration.
-- Input: [{id,path,expected?}]. expected may contain metrics, config, points,
-- level, className, ascendClassName, mainSkill and numeric metric tolerances.
-- allowedCustomMods is an exact array of {title,text} blocks; a boolean bypass
-- is deliberately unsupported. Every listed block must be present exactly once.
local json = require("dkjson")
dofile("HeadlessWrapper.lua")

local INPUT = os.getenv("LAB_AUDIT_INPUTS") or "/out/audit-inputs.json"
local OUTPUT = os.getenv("LAB_AUDIT_OUTPUT") or "/out/reimport-audit-v11.json"
local function read(path)
 local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s
end
local function write(path,s)
 local f=assert(io.open(path,"wb"));assert(f:write(s));assert(f:close())
end
local function finite(n) return type(n)=="number" and n==n and math.abs(n)<math.huge end
local function array() return setmetatable({}, {__jsontype="array"}) end
local function scalarcopy(t)
 local r={};for k,v in pairs(t or {}) do
  if type(k)=="string" and (finite(v) or type(v)=="boolean" or type(v)=="string") then r[k]=v end
 end;return r
end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local function fresh(xml,id) newBuild();loadBuildFromXML(xml,id);frame() end
local function attributes(tag)
 local a={};for k,quote,v in tag:gmatch("([%w_:]+)%s*=%s*(['\"])(.-)%2") do a[k]=v end;return a
end
local function near(a,b,absTol,relTol)
 return finite(a) and finite(b) and math.abs(a-b)<=math.max(absTol or .00001,(relTol or .0000001)*math.max(math.abs(a),math.abs(b)))
end
local function add(r,name,status,detail)
 r.checks[#r.checks+1]={name=name,status=status,detail=detail}
 if status=="fail" then r.failed=r.failed+1 elseif status=="warn" then r.warnings=r.warnings+1 end
end
local function check(r,name,ok,detail) add(r,name,ok and "pass" or "fail",detail) end
local coreKeys={"TotalDPS","AverageDamage","Speed","HitChance","CritChance","Mana","ManaUnreserved","ManaCost","ManaPerSecondCost","ManaRegenRecovery","Life","LifeUnreserved","EnergyShield","Spirit","SpiritUnreserved","Str","Dex","Int","ReqStr","ReqDex","ReqInt","FireResist","ColdResist","LightningResist","ChaosResist","PhysicalMaximumHitTaken","FireMaximumHitTaken","ColdMaximumHitTaken","LightningMaximumHitTaken","ChaosMaximumHitTaken","TotalEHP"}
local baselineConfig={
 enemyIsBoss="Pinnacle",enemyLevel=82,enemyDistance=20,resistancePenalty=-60,
 conditionEnemyShocked=false,conditionShockEffect=0,conditionEnemyBlinded=false,
 conditionInStealth=false,conditionLowMana=false,parryActive=false,
 conditionEnemyHeavyStunned=false,conditionKilledRecently=false,windDancerStacks=0,
 multiplierRage=0,bannerPlanted=false,bannerValour=0,multiplierWitheredStackCount=0,
 conditionKilledShockedLast3Seconds=false,conditionEnemyOnShockedGround=false,
 conditionShockedEnemyRecently=false,
}
local cohort={
 ["MM-01B"]={className="Witch",ascendClassName="Lich",mainSkill="Viper Strike"},
 ["MM-02A"]={className="Sorceress",ascendClassName="Chronomancer",mainSkill="Viper Strike"},
 ["MM-03B"]={className="Sorceress",ascendClassName="Chronomancer",mainSkill="Charged Slash"},
 ["MM-06B"]={className="Sorceress",ascendClassName="Stormweaver",mainSkill="Charged Slash"},
 ["MM-07B"]={className="Witch",ascendClassName="Lich",mainSkill="Charged Slash"},
}

local function auditStats(r,xml,expected)
 local output=assert(build.calcsTab.mainOutput,"no native mainOutput")
 r.metrics=scalarcopy(output)
 local missing=array();for _,key in ipairs(coreKeys) do if not finite(output[key]) then missing[#missing+1]=key end end
 check(r,"required_output_fields",#missing==0,missing)
 if finite(output.ManaRegenRecovery) and finite(output.ManaPerSecondCost) then
  r.metrics.netNoLeech=output.ManaRegenRecovery-output.ManaPerSecondCost
 end
 local saved,mismatch,unavailable={},array(),array()
 for tag in xml:gmatch("<PlayerStat%s+.-/>") do
  local a=attributes(tag);local value=tonumber(a.value)
  if a.stat and value then saved[a.stat]=value end
 end
 local compared=0
 local nativeStats={}
 for _,def in ipairs(build.displayStats or {}) do
  if def.stat then
   local value=output[def.stat]
   if def.childStat and type(value)=="table" then value=value[def.childStat] end
   if finite(value) then nativeStats[def.stat..(def.childStat or "")]=value end
  end
 end
 for key,value in pairs(saved) do
  if key:sub(1,5)~="Spec:" then
   local actual=output[key];if not finite(actual) then actual=nativeStats[key] end
   if not finite(actual) then unavailable[#unavailable+1]=key
   else
    compared=compared+1
    if not near(value,actual,expected.absoluteTolerance,expected.relativeTolerance) then
     mismatch[#mismatch+1]={stat=key,saved=value,actual=actual,delta=actual-value}
    end
   end
  end
 end
 local missingSaved=array()
 for _,key in ipairs(coreKeys) do if saved[key]==nil then missingSaved[#missingSaved+1]=key end end
 r.savedStats={compared=compared,mismatches=mismatch,unavailableOutputs=unavailable,missingCore=missingSaved}
 check(r,"saved_core_stats_present",#missingSaved==0,missingSaved)
 check(r,"saved_stats_match_reimport",compared>0 and #mismatch==0 and #unavailable==0,r.savedStats)
 for key,value in pairs(expected.metrics or {}) do
  check(r,"expected_metric:"..key,near(output[key],value,expected.absoluteTolerance,expected.relativeTolerance),{expected=value,actual=output[key] or json.null})
 end
 return output
end

local function auditConfig(r,expected)
 local c=build.configTab;local set=assert(c.configSets[c.activeConfigSetId]);local input=set.input;local placeholder=set.placeholder or {}
 local definitions={};for _,def in ipairs(require("Modules.ConfigOptions")) do if def.var then definitions[def.var]=def end end
 local function effective(key)
  local d=definitions[key];if not d then return nil,"unknown" end
  local v=input[key]
  if d.type=="check" then return v==true,v==nil and "default" or "input" end
  if d.type=="count" and (v==nil or v==0) and placeholder[key]~=nil then return placeholder[key],"placeholder" end
  if v~=nil then return v,"input" end
  return c:GetDefaultState(key),placeholder[key]~=nil and "placeholder" or "default"
 end
 r.config={effective={},sources={},input=scalarcopy(input),placeholders=scalarcopy(placeholder),customMods=array()}
 local wanted={};for k,v in pairs(baselineConfig) do wanted[k]=v end;for k,v in pairs(expected.config or {}) do wanted[k]=v end
 for key,value in pairs(wanted) do
  local actual,source=effective(key)
  if key=="enemyLevel" then actual=c.enemyLevel;source="native-resolved" end
  r.config.effective[key]=actual==nil and json.null or actual;r.config.sources[key]=source
  check(r,"config:"..key,actual==value,{expected=value,actual=actual==nil and json.null or actual,source=source})
 end
 for _,block in ipairs(set.customModsList or {}) do
  if block.enabled~=false and block.text and block.text:match("%S") then r.config.customMods[#r.config.customMods+1]={title=block.title,text=block.text} end
 end
 if #r.config.customMods==0 and type(input.customMods)=="string" and input.customMods:match("%S") then r.config.customMods[1]={text=input.customMods} end
 local allowed=expected.allowedCustomMods or array()
 local mismatches=array();local seen={};local valid=type(allowed)=="table"
 if expected.allowCustomMods~=nil then mismatches[#mismatches+1]="allowCustomMods boolean bypass is unsupported; supply exact allowedCustomMods blocks" end
 if not valid then mismatches[#mismatches+1]="allowedCustomMods must be an array";allowed=array() end
 for key,block in pairs(allowed) do
  if type(key)~="number" or key%1~=0 or key<1 or key>#allowed or type(block)~="table" or type(block.title)~="string" or type(block.text)~="string" or not block.text:match("%S") then
   mismatches[#mismatches+1]={index=key,reason="whitelist entries require exact nonempty title/text blocks"}
  else
   local signature=block.title.."\0"..block.text
   if seen[signature] then mismatches[#mismatches+1]={index=key,reason="duplicate whitelist block"} end
   seen[signature]=true
  end
 end
 local matched={}
 for index,block in ipairs(r.config.customMods) do
  local found=nil
  for j,want in ipairs(allowed) do
   if type(want)=="table" and not matched[j] and block.title==want.title and block.text==want.text then found=j;break end
  end
  if found then matched[found]=true else mismatches[#mismatches+1]={index=index,reason="unapproved or changed enabled custom modifier block",actual=block} end
 end
 for index,block in ipairs(allowed) do
  if not matched[index] then mismatches[#mismatches+1]={index=index,reason="required approved block missing",expected=block} end
 end
 r.config.customModPolicy="exact-block-whitelist"
 r.config.allowedCustomMods=allowed
 check(r,"no_unaccounted_custom_modifiers",#mismatches==0,{actual=r.config.customMods,allowed=allowed,mismatches=mismatches})
 local parseRows,parseErrors=array(),array()
 for blockIndex,block in ipairs(r.config.customMods) do
  local lineNumber=0
  for line in block.text:gmatch("([^\n]*)\n?") do
   lineNumber=lineNumber+1
   -- Match ConfigTab:BuildModList's actual custom-modifier parser path. A
   -- whitelisted sentence is insufficient if this pinned parser ignores it.
   local strippedLine=StripEscapes(line):match("^%s*(.-)%s*$")
   if strippedLine:match("%S") then
    local ok,mods,extra=pcall(modLib.parseMod,strippedLine)
    local count=ok and type(mods)=="table" and #mods or 0
    local parsed=ok and count>0 and not extra
    local row={blockIndex=blockIndex,lineNumber=lineNumber,line=strippedLine,parsed=not not parsed,modCount=count,extra=extra or json.null,mods=array()}
    if ok and type(mods)=="table" then
     for _,mod in ipairs(mods) do row.mods[#row.mods+1]={name=mod.name,type=mod.type,value=mod.value} end
    elseif not ok then row.error=tostring(mods) end
    parseRows[#parseRows+1]=row
    if not parsed then parseErrors[#parseErrors+1]=row end
   end
  end
 end
 r.config.customModifierLineParser="pinned-native-modLib.parseMod"
 r.config.customModifierLines=parseRows
 check(r,"custom_modifier_lines_parse",#parseErrors==0,{lines=parseRows,failures=parseErrors})
 local enabled=array()
 for key,def in pairs(definitions) do
  local value,source=effective(key)
  if (key:find("^condition") or key:find("^multiplier") or key:find("[Ss]tacks$") or key:find("^buff")) and (value==true or finite(value) and value~=0) then
   enabled[#enabled+1]={key=key,value=value,source=source,guarded=def.ifOption or json.null}
  end
 end
 table.sort(enabled,function(a,b)return a.key<b.key end);r.config.nonzeroConditionControls=enabled
 -- Placeholders may be gated by another option. They are reported, not assumed active.
end

local function auditTree(r,xml,expected)
 local spec=assert(build.spec);local used,asc,secondary,sockets,w1,w2,w3=spec:CountAllocNodes()
 r.tree={ordinary=used,ascendancy=asc,secondaryAscendancy=secondary,sockets=sockets,weaponSet1=w1,weaponSet2=w2,weaponSet3=w3,version=spec.treeVersion,nodes=array()}
 local want=expected.points or {ordinary=110,ascendancy=8}
 check(r,"passive_point_count",used==want.ordinary and asc==(want.ascendancy or want.asc),{actual=r.tree.ordinary,ascendancy=asc,expected=want})
 local disconnected,locked,foreign=array(),array(),array()
 for id,node in pairs(spec.allocNodes) do
  r.tree.nodes[#r.tree.nodes+1]={id=id,name=node.dn or node.name,type=node.type,mode=node.allocMode or 0,ascendancy=node.ascendancyName}
  if node.type~="ClassStart" and node.type~="AscendClassStart" and not node.isFreeAllocate and not node.connectedToStart and #(node.intuitiveLeapLikesAffecting or {})==0 then disconnected[#disconnected+1]=id end
  if node.unlockConstraint then
   for _,required in ipairs(node.unlockConstraint.nodes or {}) do
    if not spec.allocNodes[required] then locked[#locked+1]={id=id,missing=required,constraint=node.unlockConstraint.ascendancyName} end
   end
  end
  if node.variantRequirement and (not node.variantRequirement.effectId or not spec:IsNodeVariantVisible(node)) then locked[#locked+1]={id=id,reason="hidden variant"} end
  if node.ascendancyName and node.ascendancyName~=spec.curAscendClassName and node.ascendancyName~=spec.curSecondaryAscendClassName then
   foreign[#foreign+1]={id=id,ascendancy=node.ascendancyName,current=spec.curAscendClassName}
  end
 end
 table.sort(r.tree.nodes,function(a,b)return a.id<b.id end)
 check(r,"passive_connectivity",#disconnected==0,disconnected)
 check(r,"passive_unlock_constraints",#locked==0,locked)
 check(r,"ascendancy_node_ownership",#foreign==0,foreign)
 local treeTag=xml:match("<Tree%s+[^>]*>");local active=treeTag and tonumber(attributes(treeTag).activeSpec) or 1
 local idx,savedNodes=0,nil
 for tag in xml:gmatch("<Spec%s+[^>]*>") do idx=idx+1;if idx==active then savedNodes=attributes(tag).nodes;break end end
 local lost=array();local originalCount=0
 if savedNodes then for id in savedNodes:gmatch("%d+") do originalCount=originalCount+1;if not spec.allocNodes[tonumber(id)] then lost[#lost+1]=tonumber(id) end end end
 check(r,"saved_passives_preserved",savedNodes~=nil and originalCount>0 and #lost==0,{savedCount=originalCount,lost=lost})
end

local function auditRequirementsAndSkills(r,output)
 local env=assert(build.calcsTab.mainEnv);local player=assert(env.player)
 r.skills=array();r.items=array();r.requirements={level=build.characterLevel,gems=array(),items=array()}
 local effectByGroup={}
 local function groupInfo(g)
  local info=effectByGroup[g]
  if not info then
   info={supports={},effects=array(),operationalEffects={},assignedEffects=array()}
   effectByGroup[g]=info
  end
  return info
 end
 local function collect(context)
  if not context or not context.player then return end
  for _,skill in ipairs(context.weaponSetValidationSkillList or context.player.activeSkillList or {}) do
   local g=skill.socketGroup
   if g then
    local info=groupInfo(g)
    local assignedSet=build.skillsTab:GetSocketGroupWeaponSet(g)
    if context.weaponSet==assignedSet then
     for _,effect in ipairs(skill.effectList or {}) do
      if effect.grantedEffect and effect.grantedEffect.support then info.supports[effect.grantedEffect.id or effect.grantedEffect.name]=true end
     end
    end
    local effect=skill.activeEffect and skill.activeEffect.grantedEffect
    local sourceGem=skill.activeEffect and skill.activeEffect.srcInstance
    local sourceEffect=sourceGem and (sourceGem.grantedEffect or sourceGem.gemData and sourceGem.gemData.grantedEffect)
    local row={name=effect and effect.name,id=effect and effect.id,weaponSet=context.weaponSet,disabled=skill.skillFlags and skill.skillFlags.disable or false,reason=skill.disableReason,sourceGem=sourceGem and sourceGem.nameSpec,grantedBySupport=sourceEffect and sourceEffect.support or false}
    info.effects[#info.effects+1]=row
    -- Validate a skill in its assigned weapon set, not in an unrelated set
    -- where a different weapon happens to make the same skill usable.
    if context.weaponSet==assignedSet then
     info.assignedEffects[#info.assignedEffects+1]=row
     if effect and not row.disabled and not row.reason then info.operationalEffects[effect.id or effect.name]=true end
    end
   end
  end
 end
 collect(env);for _,context in pairs(env.weaponSetEnvs or {}) do collect(context) end
 local unknown,unsupported,requirementErrors=array(),array(),array()
 local unusable,socketErrors,familyErrors=array(),array(),array()
 local levelKnown=true
 for i,g in ipairs(build.skillsTab.socketGroupList or {}) do
  local enabled=g.enabled~=false or i==build.mainSocketGroup
  local info=groupInfo(g)
  local row={index=i,source=g.source,enabled=enabled,weaponSet=build.skillsTab:GetSocketGroupWeaponSet(g),gems=array(),effects=info.effects}
  local supportCount,seenSupportIDs,seenFamilies=0,{},{}
  local groupUnusableStart=#unusable
  for j,gem in ipairs(g.gemList or {}) do
   local ge=gem.grantedEffect or gem.gemData and gem.gemData.grantedEffect
   local granted=gem.fromItem or gem.fromNode or gem.fromTree or g.source~=nil
   local gr={name=gem.nameSpec,id=ge and ge.id,enabled=gem.enabled~=false,level=gem.level,quality=gem.quality,support=ge and ge.support or false,granted=not not granted,requirementLevel=gem.reqLevel,requirementStr=gem.reqStr,requirementDex=gem.reqDex,requirementInt=gem.reqInt,families=ge and ge.gemFamily or nil}
   row.gems[#row.gems+1]=gr
   if enabled and gem.enabled~=false then
    if not ge then unknown[#unknown+1]={group=i,gem=j,name=gem.nameSpec,error=gem.errMsg} end
    if ge and ge.support then
     gr.applied=info.supports[ge.id or ge.name]==true
     if not gr.applied then unsupported[#unsupported+1]={group=i,gem=j,name=gem.nameSpec,source=g.source,weaponSet=row.weaponSet} end
     -- Hidden supports supplied by an active/meta gem are not physical
     -- support sockets (e.g. Blasphemy's hidden aura conversion).
     if not ge.hidden then
      supportCount=supportCount+1
      local supportID=ge.id or ge.name
      if seenSupportIDs[supportID] then familyErrors[#familyErrors+1]={group=i,gem=j,name=gem.nameSpec,duplicateOf=seenSupportIDs[supportID],reason="duplicate support gem"} end
      seenSupportIDs[supportID]=gem.nameSpec
      -- These are the same gemFamily arrays used by native addBestSupport.
      -- Compare all entries: some gems belong to more than one category.
      for _,family in ipairs(ge.gemFamily or {}) do
       if seenFamilies[family] then familyErrors[#familyErrors+1]={group=i,gem=j,name=gem.nameSpec,conflictsWith=seenFamilies[family],family=family} end
       seenFamilies[family]=gem.nameSpec
      end
     end
    elseif ge then
     gr.operational=info.operationalEffects[ge.id or ge.name]==true
     if not gr.operational then unusable[#unusable+1]={group=i,gem=j,name=gem.nameSpec,effect=ge.id,weaponSet=row.weaponSet,reason="enabled active gem has no usable primary effect in its assigned weapon set"} end
    end
    if not granted and ge then
     local req={group=i,name=gem.nameSpec,level=gem.reqLevel,Str=gem.reqStr,Dex=gem.reqDex,Int=gem.reqInt};r.requirements.gems[#r.requirements.gems+1]=req
     if not finite(gem.reqLevel) then levelKnown=false;requirementErrors[#requirementErrors+1]={kind="gem",name=gem.nameSpec,reason="missing native reqLevel"}
     elseif gem.reqLevel>build.characterLevel then requirementErrors[#requirementErrors+1]={kind="gem",name=gem.nameSpec,stat="level",required=gem.reqLevel,actual=build.characterLevel} end
     for _,stat in ipairs({"Str","Dex","Int"}) do
      local need=gem["req"..stat]
      if finite(need) and (not finite(output[stat]) or output[stat]<need) then requirementErrors[#requirementErrors+1]={kind="gem",name=gem.nameSpec,stat=stat,required=need,actual=output[stat]} end
     end
    end
   end
  end
  if enabled then
   if #info.assignedEffects==0 then unusable[#unusable+1]={group=i,weaponSet=row.weaponSet,reason="enabled group has no active effects in its assigned weapon set"} end
   for _,effect in ipairs(info.assignedEffects) do
    -- A valid persistent shell must not conceal a disabled granted action
    -- such as Convalescence's active effect. Trigger-support alternatives
    -- are not primary equipped skills and are audited separately as effects.
    if not effect.grantedBySupport and (effect.disabled or effect.reason) then unusable[#unusable+1]={group=i,name=effect.sourceGem,effect=effect.id,weaponSet=effect.weaponSet,reason=effect.reason or "native skillFlags.disable"} end
   end
   if supportCount>5 then socketErrors[#socketErrors+1]={group=i,used=supportCount,limit=5} end
   row.operational=#unusable==groupUnusableStart
  end
  row.supportSlots={used=supportCount,limit=5}
  r.skills[#r.skills+1]=row
 end
 check(r,"all_enabled_skills_resolve",#unknown==0,unknown)
 check(r,"all_enabled_supports_apply",#unsupported==0,unsupported)
 check(r,"all_enabled_auxiliary_skills_operational",#unusable==0,unusable)
 check(r,"support_socket_limit",#socketErrors==0,socketErrors)
 check(r,"support_family_exclusivity",#familyErrors==0,familyErrors)
 build.skillsTab:UpdateGlobalGemCountAssignments()
 r.skillSlots={used=GlobalGemAssignments.GemGroupCount,limit=player.modDB:Sum("BASE",nil,"SkillSlots")}
 check(r,"skill_gem_slot_limit",finite(r.skillSlots.used) and finite(r.skillSlots.limit) and r.skillSlots.used>=0 and r.skillSlots.limit>=0 and r.skillSlots.used<=r.skillSlots.limit,r.skillSlots)
 local lineageErrors=array();local lineageLimit=player.modDB:Sum("BASE",nil,"MaxLineageCount")
 for name,info in pairs(GlobalGemAssignments) do
  if type(info)=="table" and info.support and info.lineage and info.count>lineageLimit then lineageErrors[#lineageErrors+1]={name=name,used=info.count,limit=lineageLimit,groups=info.groups} end
 end
 check(r,"lineage_support_limits",#lineageErrors==0,lineageErrors)
 local unparsed=array()
 for slot,item in pairs(player.itemList or {}) do
  local req=item.requirements
  local row={slot=slot,id=item.id,name=item.name,base=item.base and item.base.name,rarity=item.rarity,requirements=scalarcopy(req),runes=item.runes,quality=item.quality}
  r.items[#r.items+1]=row
  r.requirements.items[#r.requirements.items+1]={slot=slot,requirements=scalarcopy(req)}
  if not req or not finite(req.level) then levelKnown=false;requirementErrors[#requirementErrors+1]={kind="item",slot=slot,reason="missing native level requirement"}
  elseif req.level>build.characterLevel then requirementErrors[#requirementErrors+1]={kind="item",slot=slot,stat="level",required=req.level,actual=build.characterLevel} end
  for _,stat in ipairs({"Str","Dex","Int"}) do
   local need=req and req[stat:lower().."Mod"]
   if finite(need) and (not finite(output[stat]) or output[stat]<need) then requirementErrors[#requirementErrors+1]={kind="item",slot=slot,stat=stat,required=need,actual=output[stat]} end
  end
  for _,kind in ipairs({"explicitModLines","runeModLines"}) do
   for _,line in ipairs(item[kind] or {}) do
    if not line.bonded and not line.disabled and (line.extra or not line.modList or #line.modList==0) then unparsed[#unparsed+1]={slot=slot,kind=kind,line=line.line} end
   end
  end
 end
 table.sort(r.items,function(a,b)return a.slot<b.slot end)
 r.requirements.completeLevelData=levelKnown
 check(r,"actual_gem_and_item_requirements",#requirementErrors==0 and levelKnown,requirementErrors)
 check(r,"equipped_item_modifiers_parse",#unparsed==0,unparsed)
 local statsOK=true
 for _,stat in ipairs({"Str","Dex","Int"}) do statsOK=statsOK and finite(output[stat]) and finite(output["Req"..stat]) and output[stat]>=output["Req"..stat] end
 check(r,"aggregate_attribute_requirements",statsOK,{Str=output.Str,Dex=output.Dex,Int=output.Int,ReqStr=output.ReqStr,ReqDex=output.ReqDex,ReqInt=output.ReqInt})
 local main=player.mainSkill;local ge=main and main.activeEffect and main.activeEffect.grantedEffect
 r.mainSkill={name=ge and ge.name,id=ge and ge.id,disabled=main and main.skillFlags and main.skillFlags.disable or false,reason=main and main.disableReason,weaponSet=env.weaponSet,group=build.mainSocketGroup}
 check(r,"main_skill_enabled",main~=nil and not r.mainSkill.disabled and not r.mainSkill.reason,r.mainSkill)
end

local campaignFixtures=assert(json.decode(read('/out/progression-fixtures.json')))
local function auditCampaign(r,expected)
 local limits=assert(expected.availability);local bad=array();local persistent={}
 for i,g in ipairs(build.skillsTab.socketGroupList or {}) do
  if g.enabled~=false and not g.source then
   local supports=0
   for j,gem in ipairs(g.gemList or {}) do if gem.enabled~=false then
    local gd=campaignFixtures.gems[gem.nameSpec]
    if not gd then bad[#bad+1]={group=i,name=gem.nameSpec,reason='missing pinned gem tier'}
    elseif gd.type=='Support' then
     supports=supports+1
     if gd.tier<1 or gd.tier>limits.supportTier then bad[#bad+1]={group=i,name=gem.nameSpec,tier=gd.tier,allowed=limits.supportTier} end
    else
     if gd.tier<1 or gd.tier>limits.gem then bad[#bad+1]={group=i,name=gem.nameSpec,tier=gd.tier,allowed=limits.gem} end
     if gem.level>limits.gem then bad[#bad+1]={group=i,name=gem.nameSpec,level=gem.level,allowedGemLevel=limits.gem} end
    end
    if gem.nameSpec=='Clarity I' or gem.nameSpec=='Clarity II' or gem.nameSpec=='Vitality I' or gem.nameSpec=='Vitality II' then
     local family=gem.nameSpec:match('^(%S+)');persistent[family]=(persistent[family] or 0)+1
    end
   end end
   if supports>limits.supportSlots then bad[#bad+1]={group=i,used=supports,limit=limits.supportSlots,reason='stage support sockets'} end
  end
 end
 check(r,'campaign_gem_tiers_and_sockets',#bad==0,{limits=limits,problems=bad})
 local dup=array();for name,n in pairs(persistent) do if n>1 then dup[#dup+1]={family=name,count=n} end end
 check(r,'persistent_support_single_copy',#dup==0,{counts=persistent,duplicates=dup})
end

local function audit(rec)
 local xml=read(rec.path);local expected=rec.expected or {};local defaults=cohort[rec.id] or {}
 local r={id=rec.id,path=rec.path,checks=array(),failed=0,warnings=0}
 fresh(xml,rec.id.." independent reimport")
 r.character={level=build.characterLevel,className=build.spec.curClassName,ascendClassName=build.spec.curAscendClassName}
 for _,key in ipairs({"className","ascendClassName"}) do
  local want=expected[key] or defaults[key];if want then check(r,"character:"..key,r.character[key]==want,{expected=want,actual=r.character[key]}) end
 end
 check(r,"character:level",build.characterLevel==(expected.level or 90),r.character)
 local output=auditStats(r,xml,expected)
 auditConfig(r,expected);auditTree(r,xml,expected);auditRequirementsAndSkills(r,output);auditCampaign(r,expected)
 local wantSkill=expected.mainSkill or defaults.mainSkill
 if wantSkill then check(r,"main_skill_identity",r.mainSkill.name==wantSkill,{expected=wantSkill,actual=r.mainSkill.name}) end
 check(r,"nonnegative_spirit",finite(output.SpiritUnreserved) and output.SpiritUnreserved>=0,{actual=output.SpiritUnreserved or json.null})
 check(r,"can_pay_one_action",finite(output.ManaCost) and finite(output.ManaUnreserved) and output.ManaCost<=output.ManaUnreserved,{cost=output.ManaCost,available=output.ManaUnreserved})
 check(r,"campaign_mana_reported",finite(r.metrics.netNoLeech),{netNoLeech=r.metrics.netNoLeech or json.null,sustainableWithoutFlask=finite(r.metrics.netNoLeech) and r.metrics.netNoLeech>=0,scope="Campaign sustain is reported honestly; flask use is allowed and negative net is not a legality failure."})
 local finalMap=expected.availability and (expected.availability.stage=="A6" or expected.availability.stage=="M75");local resOK=true;for _,key in ipairs({"FireResist","ColdResist","LightningResist"}) do resOK=resOK and finite(output[key]) and (not finalMap or output[key]>=75) end
 check(r,"campaign_elemental_resistances",resOK,{fire=output.FireResist,cold=output.ColdResist,lightning=output.LightningResist,chaos=output.ChaosResist})
 check(r,"campaign_hit_chance_reported",finite(output.HitChance) and output.HitChance>0,{actual=output.HitChance or json.null,scope="Campaign accuracy is reported; perfect hit chance is not assumed."})
 local saved=assert(build:SaveDB(rec.id.." audit roundtrip"));local before=r.metrics
 fresh(saved,rec.id.." audit roundtrip")
 local after=assert(build.calcsTab.mainOutput);local changed=array()
 for _,key in ipairs(coreKeys) do if not near(before[key],after[key]) then changed[#changed+1]={stat=key,before=before[key] or json.null,after=after[key] or json.null} end end
 check(r,"native_save_reload_stable",#changed==0,changed)
 r.status=r.failed==0 and "pass" or "fail"
 return r
end

local report={schemaVersion=1,audit="fresh-native-campaign-reimport-v12",auditRulesVersion=2,engineCommit="3d6df1a6600976d50131baa5698e606f31e51db5",input=INPUT,results=array(),errors=array(),limitations={
 "A native PoB import audit is not an in-game playtest or proof of market availability.",
 "Raw item parsing cannot prove affix spawn pools, tier provenance or acquisition budget; use the pinned gear fixture validation too.",
 "Native raw-item level requirements may omit affix-level provenance; endgame gear provenance must be checked separately.",
 "Mana margin covers only the selected spam action, not curse/warcry/trigger/Eclipse rotations or downtime.",
 "Native effectList proves support compatibility, not implementation completeness of every granted effect or passive.",
 "Skill-slot, support-socket, family and lineage checks use the pinned engine definitions; active combat button count is a separate comfort choice, not a legality cap.",
 "Nonzero conditional placeholders can be gated off; they are not automatically asserted active.",
 "Campaign budgets follow explicit stage reward assumptions. Exact point counts, level requirements, skill tiers and per-stage support slots are checked; live quest completion is not inferred.",
}}
local ok,err=xpcall(function()
 local inputs,pos,decodeError=json.decode(read(INPUT));assert(inputs,decodeError);assert(type(inputs)=="table" and #inputs>0,"empty input list")
 local seen={};local filter=os.getenv("LAB_VARIANTS") or ""
 for _,rec in ipairs(inputs) do
  assert(type(rec)=="table" and type(rec.id)=="string" and type(rec.path)=="string","malformed input record")
  if filter=="" or (","..filter..","):find(","..rec.id..",",1,true) then
   assert(not seen[rec.id],"duplicate id: "..rec.id);seen[rec.id]=true
   local good,result=xpcall(function()return audit(rec)end,debug.traceback)
   if good then report.results[#report.results+1]=result;print("REIMPORT11",rec.id,result.status,result.failed,result.warnings)
   else report.errors[#report.errors+1]={id=rec.id,path=rec.path,error=tostring(result)};print("REIMPORT11_ERROR",rec.id,tostring(result)) end
  end
 end
 assert(#report.results+#report.errors>0,"no inputs selected")
end,debug.traceback)
if not ok then report.errors[#report.errors+1]={error=tostring(err)} end
local failures=#report.errors;for _,r in ipairs(report.results) do if r.status~="pass" then failures=failures+1 end end
report.status=failures==0 and "pass" or "fail"
write(OUTPUT,json.encode(report,{indent=true}).."\n")
print("REIMPORT11_DONE",#report.results,#report.errors,report.status)
if failures>0 then os.exit(1) end
