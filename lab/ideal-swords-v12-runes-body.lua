-- The input is an explicit shortlist, chosen from the joint Pareto report:
-- [{id='MM-07B',mode='universal',file='V12-...xml'}, ...].
-- This is a bounded endpoint search, not exhaustive item/rune optimization.
local source=assert(json.decode(read('/out/ideal-swords-v12-rune-inputs.json')))
local rows,errors={},{ }
local runeNames={"Fenumus' Rune of Agony","Saqawal's Rune of the Sky",'Soul Core of Citaqualotl','Greater Rune of Alacrity','Perfect Iron Rune','Soul Core of Quipolatl',"Jiquani's Soul Core of Severing",'Perfect Storm Rune'}
local anointNames={'Brain Storm','Deep Trance','Electric Amplification','Wild Storm','Lightning Quick','Lightning Rod','Reaving','Rapier','Catalysis','Heavy Buffer','Acceleration','Throatseeker'}
local scope={runeChoices=#runeNames,maxCoordinatePasses=2,anointChoices=#anointNames,optimizedBases={'Messer','Kalguuran Shortsword'},screenedBases={'Sabre','Machete','Molten Shortsword'},ordinarySocketsOnly=true,globalOptimum=false}
local weaponGroups={'LocalPhysicalDamagePercent','LocalPhysicalDamage','IncreasedWeaponElementalDamagePercent','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance','GlobalIncreaseMeleeSkillGemLevel'}
local weaponSlots={'Weapon 1','Weapon 2'}
local function score(m,b,mode)
 if not eligible(m) then return -1 end
 local d=m.TotalDPS/b.TotalDPS;local h=m.PhysicalMaximumHitTaken/b.PhysicalMaximumHitTaken;local e=m.EnergyShield/b.EnergyShield
 return mode=='recovery' and (h*e^.20*d^.20) or (d*h^.20*e^.10)
end
local function socketsFor(base)
 -- base.socketLimit is the parser's maximum, including corruption. It is not
 -- the ordinary in-game socket budget. No corruption or exceptional sockets.
 return base=='Kalguuran Shortsword' and 2 or 1
end
local function setWeaponBase(slot,name,proof)
 local old=equipped(slot);assert(old.rarity=='RARE')
 local raw=old:BuildRaw();local from='\n'..old.baseName..'\n';local a,b=raw:find(from,1,true);assert(a,'base line missing')
 local item=new('Item'):Item(raw:sub(1,a-1)..'\n'..name..'\n'..raw:sub(b+1))
 assert(item.base and item.base.type=='One Hand Sword' and not item.base.hidden,'ordinary sword base required')
 item.quality=20;item.implicitModLines={};local index=0
 for line in (item.base.implicit or ''):gmatch('[^\n]+') do index=index+1;item.implicitModLines[#item.implicitModLines+1]={line=rollMax(line),modTags=item.base.implicitModTypes and item.base.implicitModTypes[index]} end
 item.itemSocketCount=socketsFor(name)
 local r={};for i=1,item.itemSocketCount do r[i]=old.runes[i] or 'Greater Rune of Alacrity' end;item.runes=r
 item:UpdateRunes();item:BuildAndParseRaw();equip(slot,item);rare(slot,weaponGroups,proof)
end
local function runeLimitOK()
 local counts,limits={},{}
 for _,slot in ipairs(slots) do
  local item=equipped(slot)
  for i=1,item.itemSocketCount or 0 do
   local name=item.runes[i]
   if name and name~='None' then
    local db=assert(data.itemMods.Runes[name],'unknown rune '..name);local _,r=next(db)
    if r.limit then local key=r.limitId or name;counts[key]=(counts[key] or 0)+1;limits[key]=r.limit end
   end
  end
 end
 for key,n in pairs(counts) do if n>limits[key] then return false,key end end
 return true
end
local function setRune(slot,index,name)
 local item=new('Item'):Item(equipped(slot):BuildRaw());assert(index<=socketsFor(item.baseName),'ordinary socket budget')
 assert(data.itemMods.Runes[name] and data.itemMods.Runes[name].weapon,'rune lacks martial weapon effect')
 item.runes[index]=name;item:UpdateRunes();item:BuildAndParseRaw()
 for _,m in ipairs(item.runeModLines) do if not m.bonded then parsed({m},slot..' rune') end end
 equip(slot,item);return runeLimitOK()
end
local function runeProof()
 local out={}
 for _,slot in ipairs(weaponSlots) do
  local item=equipped(slot);local a={slot=slot,base=item.baseName,ordinarySockets=socketsFor(item.baseName),socketCount=item.itemSocketCount,runes={},raw=item:BuildRaw()}
  assert(a.socketCount<=a.ordinarySockets)
  for i=1,item.itemSocketCount do
   local name=item.runes[i];local r=assert(data.itemMods.Runes[name].weapon)
   local lines={};for _,line in ipairs(r) do lines[#lines+1]=line end
   a.runes[#a.runes+1]={index=i,name=name,limit=r.limit,limitId=r.limitId,lines=lines,bondedEnabled=false}
  end
  out[#out+1]=a
 end
 assert(runeLimitOK());return out
end
local function optimizeRunes(mode,base)
 local tested,rounds={},{ }
 for pass=1,2 do
  local changed=false
  for _,slot in ipairs(weaponSlots) do
   local sockets=equipped(slot).itemSocketCount
   for index=1,sockets do
    local xml=assert(build:SaveDB('rune-coordinate'));local current=swordSnapshot();local currentName=equipped(slot).runes[index]
    local best={name=currentName,score=score(current,base,mode),metrics=current}
    for _,name in ipairs(runeNames) do
     if name~=currentName then
      loadBuildFromXML(xml,'rune-coordinate');frame();local allowed,reason=setRune(slot,index,name)
      local r={pass=pass,slot=slot,index=index,name=name,allowed=allowed,limitReason=reason}
      if allowed then
       local attrsOK,attrs=fixAttrs();local m=swordSnapshot();r.metrics=m;r.attributes=attrs;r.score=attrsOK and score(m,base,mode) or -1
       if r.score>best.score+0.00001 then best=r end
      end
      tested[#tested+1]=r
     end
    end
    loadBuildFromXML(xml,'rune-coordinate');frame()
    if best.name~=currentName then assert(setRune(slot,index,best.name));fixAttrs();changed=true end
    rounds[#rounds+1]={pass=pass,slot=slot,index=index,from=currentName,to=best.name,score=best.score}
   end
  end
  if not changed then break end
 end
 return {tested=tested,rounds=rounds,proof=runeProof(),metrics=swordSnapshot()}
end
local function export(rec,suffix)
 local name='V12-'..rec.id..'-'..rec.mode..'-'..suffix..'.xml';select('Charged Slash');write('/out/'..name,assert(build:SaveDB(name)));return name
end
for _,rec in ipairs(source.results or source) do if include(rec.id) then
 local ok,err=xpcall(function()
  local input=read('/out/'..rec.file);loadBuildFromXML(input,rec.id);frame();local quests=finishSwordQuestOptions();input=assert(build:SaveDB('rune-input-with-quests'));local control=swordSnapshot()
  local result={id=rec.id,mode=rec.mode,input=rec.file,quests=quests,control=control,architectures={},otherBases={}}
  local best,bestXml,bestMesserXml
  for _,baseName in ipairs({'Messer','Kalguuran Shortsword'}) do
   loadBuildFromXML(input,rec.id);frame();local proof={}
   for _,slot in ipairs(weaponSlots) do setWeaponBase(slot,baseName,proof) end
   local attrOK=fixAttrs();assert(attrOK,'weapon requirements');assert(runeLimitOK())
   local optimized=optimizeRunes(rec.mode,control);local m=swordSnapshot();local r={base=baseName,affixProof=proof,optimization=optimized,metrics=m,valid=eligible(m),score=score(m,control,rec.mode)}
   r.file=export(rec,baseName=='Messer' and 'runes-messer' or 'runes-kalguuran');result.architectures[#result.architectures+1]=r
   local xml=assert(build:SaveDB('rune-architecture'))
   if baseName=='Messer' then bestMesserXml=xml end
   if r.score>0 and (not best or r.score>best.score) then best=r;bestXml=xml end
  end
  -- The higher physical-damage bases are also checked with the optimized
  -- ordinary one-socket pair. Temporal Blade is a unique-only hidden base.
  for _,baseName in ipairs({'Sabre','Machete','Molten Shortsword'}) do
   loadBuildFromXML(bestMesserXml,rec.id);frame();local proof={}
   for _,slot in ipairs(weaponSlots) do setWeaponBase(slot,baseName,proof) end
   local attrOK=fixAttrs();local m=swordSnapshot();local r={base=baseName,affixProof=proof,runes=runeProof(),metrics=m,valid=attrOK and eligible(m),score=attrOK and score(m,control,rec.mode) or -1}
   result.otherBases[#result.otherBases+1]=r
   if r.score>0 and (not best or r.score>best.score) then best=r;bestXml=assert(build:SaveDB('rune-other-base')) end
  end
  assert(best and bestXml);loadBuildFromXML(bestXml,rec.id);frame()
  local anointBase=assert(build:SaveDB('anoint-base'));local anointBest={name='unchanged',metrics=swordSnapshot(),score=score(swordSnapshot(),control,rec.mode)}
  result.anoints={}
  for _,name in ipairs(anointNames) do
   loadBuildFromXML(anointBase,rec.id);frame();local proof={};anoint(name,proof);local attrOK=fixAttrs();local m=swordSnapshot()
   local r={name=name,metrics=m,valid=attrOK and eligible(m),score=attrOK and score(m,control,rec.mode) or -1,proof=proof};result.anoints[#result.anoints+1]=r
   if r.score>anointBest.score+0.00001 then anointBest=r end
  end
  loadBuildFromXML(anointBase,rec.id);frame();if anointBest.name~='unchanged' then anoint(anointBest.name,{});fixAttrs() end
  bestXml=assert(build:SaveDB('weapon-and-anoint-finish'))
  result.pick={base=best.base,anoint=anointBest.name,metrics=swordSnapshot(),runes=runeProof(),score=score(swordSnapshot(),control,rec.mode)}
  result.file=export(rec,'weapon-finish');result.charged=actionData('Charged Slash');result.earthrend=actionData('Earthrend');result.count=count()
  -- Farrul is a target-specific alternative. It is reported but never picked
  -- as an unconditional mapping upgrade. No extra boss checkbox is enabled.
  result.rareUniqueAlternatives={}
  for _,slot in ipairs(weaponSlots) do
   for index=1,equipped(slot).itemSocketCount do
    loadBuildFromXML(bestXml,rec.id);frame();local allowed,reason=setRune(slot,index,"Farrul's Rune of the Hunt")
    local r={slot=slot,index=index,allowed=allowed,limitReason=reason,condition='rare or unique enemy only'}
    if allowed then fixAttrs();r.metrics=swordSnapshot();r.valid=eligible(r.metrics);r.runes=runeProof() end
    result.rareUniqueAlternatives[#result.rareUniqueAlternatives+1]=r
   end
  end
  rows[#rows+1]=result;write('/out/ideal-swords-v12-runes.json',json.encode({results=rows,errors=errors,scope=scope},{indent=true})..'\n')
  print('IDEAL_SWORDS12_RUNES',rec.id,rec.mode,best.base,result.pick.metrics.TotalDPS,result.pick.metrics.netNoLeech)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,mode=rec.mode,error=tostring(err)};print('IDEAL_SWORDS12_RUNES_ERROR',rec.id,rec.mode,err) end
end end
write('/out/ideal-swords-v12-runes.json',json.encode({results=rows,errors=errors,scope=scope},{indent=true})..'\n')
print('IDEAL_SWORDS12_RUNES_DONE',#rows,#errors);if #errors>0 then os.exit(1) end
