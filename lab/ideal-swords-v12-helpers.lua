-- All rare changes are generated from actual ordinary affix pools. Upper rolls
-- represent an expensive endpoint, not an affordable/equal-price assumption.
local swordIDs={'MM-07B','MM-03B','MM-06B'}
local slots={'Weapon 1','Weapon 2','Body Armour','Helmet','Gloves','Boots','Ring 1','Ring 2','Amulet','Belt'}
local defaultGroups={
 ['Weapon 1']={'LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance','GlobalIncreaseMeleeSkillGemLevel'},
 ['Weapon 2']={'LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance','GlobalIncreaseMeleeSkillGemLevel'},
 ['Body Armour']={'LocalEnergyShieldPercent','LocalEnergyShield','IncreasedLife','FireResistance','ColdResistance','LightningResistance'},
 Helmet={'LocalEnergyShieldPercent','LocalEnergyShield','IncreasedLife','FireResistance','ColdResistance','LightningResistance'},
 Gloves={'LocalEnergyShieldPercent','LocalEnergyShield','IncreasedLife','FireResistance','LightningResistance','ChaosResistance'},
 Boots={'LocalEnergyShieldPercent','IncreasedLife','MovementVelocity','ColdResistance','LightningResistance','ChaosResistance'},
 ['Ring 1']={'IncreasedLife','IncreasedMana','LightningDamage','Dexterity','Intelligence','ManaRegeneration'},
 ['Ring 2']={'IncreasedLife','IncreasedMana','LightningDamage','Dexterity','ManaRegeneration','ChaosResistance'},
 Amulet={'IncreasedLife','IncreasedMana','BaseSpirit','Strength','GlobalIncreaseMeleeSkillGemLevel','ManaRegeneration'},
 Belt={'IncreasedLife','IncreasedMana','Strength','ChaosResistance','LightningResistance'},
}
local function cp(a) local b={};for k,v in pairs(a) do b[k]=type(v)=='table' and cp(v) or v end;return b end
local function eligible(m)
 return valid(m) and (m.FireResist or 0)>=75 and (m.ColdResist or 0)>=75 and (m.LightningResist or 0)>=75 and (m.ChaosResist or 0)>=75 and (m.HitChance or 0)>=99 and m.netNoLeech>=20
end
local function resetSword(id)
 loadBuildFromXML(read('/lab/lab/results/v1.1/profiles/core/'..id..'.xml'),id);frame();select('Charged Slash')
end
local function equipped(slot)
 return assert(build.itemsTab.items[assert(build.itemsTab.slots[slot]).selItemId],slot)
end
local function equip(slot,item)
 assert(build.itemsTab:IsItemValidForSlot(item,slot),'invalid slot '..slot)
 build.itemsTab:AddItem(item,true);build.itemsTab.slots[slot]:SetSelItemId(item.id);frame()
end
local function parsed(lines,context)
 for _,m in ipairs(lines or {}) do assert(not m.extra and m.modList and #m.modList>0,'unparsed '..context..': '..tostring(m.line)) end
end
local function positive(mod,base)
 for i,k in ipairs(mod.weightKey or {}) do if base.tags[k] then return not k:match('^genesis_tree_') and (mod.weightVal[i] or 0)>0 end end
 return false
end
local function rollMax(line)
 return (line:gsub('%((%-?%d+%.?%d*)%-(%-?%d+%.?%d*)%)',function(lo,hi) return tostring(tonumber(hi)) end))
end
local function rare(slot,groups,proof)
 local old=equipped(slot);assert(old.rarity=='RARE','rare replacement of unique forbidden')
 local item=new('Item'):Item(old:BuildRaw());item.explicitModLines={};local seen,counts={}, {Prefix=0,Suffix=0};local records={}
 for _,g in ipairs(groups) do
  assert(not seen[g],'duplicate affix group');seen[g]=true
  local best,bid
  for id,m in pairs(data.itemMods.Item) do
   if m.group==g and m.level<=85 and positive(m,item.base) and (not best or m.level>best.level or m.level==best.level and id>bid) then best=m;bid=id end
  end
  assert(best,'no ordinary affix '..g..' on '..item.baseName);counts[best.type]=counts[best.type]+1
  local lines={};for _,line in ipairs(best) do local s=rollMax(line);assert(not s:find('%('),'unresolved range '..s);lines[#lines+1]=s;item.explicitModLines[#item.explicitModLines+1]={line=s,modTags=best.modTags,[best.type]=true} end
  records[#records+1]={id=bid,group=g,type=best.type,level=best.level,lines=lines}
 end
 assert(counts.Prefix<=3 and counts.Suffix<=3,'rare affix cap')
 item:BuildAndParseRaw();parsed(item.explicitModLines,slot);equip(slot,item)
 proof[#proof+1]={slot=slot,base=item.baseName,groups=cp(groups),affixes=records,raw=item:BuildRaw()}
end
local function highRares(groups,proof)
 for _,s in ipairs(slots) do rare(s,groups[s],proof) end
end
local function replaceGroup(groups,slot,from,to)
 for i,g in ipairs(groups[slot]) do if g==from then groups[slot][i]=to;return end end
 error('missing group '..slot..' '..from)
end
local function unique(slot,raw,proof,runeName)
 local item=new('Item'):Item('Rarity: UNIQUE\n'..raw)
 assert(item.base,'unknown unique base');parsed(item.explicitModLines,slot)
 if runeName then
  item.itemSocketCount=1;item.runes={runeName};item:UpdateRunes();item:BuildAndParseRaw()
  for _,m in ipairs(item.runeModLines) do if not m.bonded then parsed({m},slot..' rune') end end
 end
 equip(slot,item);proof[#proof+1]={slot=slot,unique=true,raw=item:BuildRaw()}
end
local function anoint(name,proof)
 local item=new('Item'):Item(equipped('Amulet'):BuildRaw())
 for i=#item.enchantModLines,1,-1 do if item.enchantModLines[i].line:match('^Allocates ') then table.remove(item.enchantModLines,i) end end
 item.enchantModLines[#item.enchantModLines+1]={line='Allocates '..name,enchant=true}
 item:BuildAndParseRaw();parsed(item.enchantModLines,'anoint');equip('Amulet',item)
 proof[#proof+1]={anoint=name,raw=item:BuildRaw()}
end
local function fixAttrs()
 local opts={{'Strength','Str','ReqStr'},{'Dexterity','Dex','ReqDex'},{'Intelligence','Int','ReqInt'}};local changed={}
 for i=1,60 do
  local m=select('Charged Slash');local need,donor,surplus
  -- Main-output requirements are not a complete utility-gem audit. Pay the
  -- actual requirements of every enabled gem before moving travel attributes.
  for _,g in ipairs(build.skillsTab.socketGroupList) do if g.enabled~=false then
   for _,gem in ipairs(g.gemList or {}) do if gem.enabled~=false then
    m.ReqStr=math.max(m.ReqStr or 0,gem.reqStr or 0);m.ReqDex=math.max(m.ReqDex or 0,gem.reqDex or 0);m.ReqInt=math.max(m.ReqInt or 0,gem.reqInt or 0)
   end end
  end end
  for _,x in ipairs(opts) do local d=m[x[2]]-(m[x[3]] or 0);if d<0 and not need then need=x end;if d>=5 and (not surplus or d>surplus) then donor=x;surplus=d end end
  if not need then return true,changed end;if not donor then return false,changed end
  local nodes={};for id,n in pairs(build.spec.allocNodes) do if n.isAttribute and (n.dn==donor[1] or n.name==donor[1]) then nodes[#nodes+1]=id end end
  table.sort(nodes);if not nodes[1] then return false,changed end
  local id=nodes[1];build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,need[1])));build.spec:BuildAllDependsAndPaths();frame();changed[#changed+1]={id=id,from=donor[1],to=need[1]}
 end
 return false,changed
end
local function actionData(name)
 local _,g=group(name);local r={}
 if not g or g.enabled==false then return r end
 for j,a in ipairs(g.displaySkillList or {}) do
  local ge=a.activeEffect.grantedEffect
  for s,st in ipairs(ge.statSets or {}) do
   local m=select(name,j,s);local active=build.calcsTab.mainEnv.player.mainSkill;local actual={}
   for _,e in ipairs(active.effectList or {}) do if e.grantedEffect.support then actual[#actual+1]=e.grantedEffect.name end end
   local o=build.calcsTab.mainOutput
   for _,k in ipairs({'EnergyShieldLeechRateTotal','EnergyShieldLeechRate','ShockChance','ShockEffect','ShockDuration','EnemyAilmentThreshold','PhysicalHitAverage','LightningHitAverage','ChaosHitAverage','Time','HitTime','AttackSpeedMod','ActiveLivingLightningLimit','ActiveBladeLimit'}) do if type(o[k])=='number' then m[k]=o[k] end end
   for k,v in pairs(o) do if type(k)=='string' and k:find('Shock',1,true) and type(v)=='number' and v==v and math.abs(v)<math.huge then m[k]=v end end
   local minion=build.calcsTab.mainEnv.minion
   local mm={};if minion and minion.output then for _,k in ipairs({'TotalDPS','AverageDamage','Speed','CritChance','HitChance','MinionLimit'}) do local v=minion.output[k];if type(v)=='number' then mm[k]=v end end end
   r[#r+1]={effect=ge.name,effectId=ge.id,effectIndex=j,statIndex=s,label=st.label,metrics=m,actualSupports=actual,cannotShock=active.skillModList:Flag(nil,'CannotShock'),minion=mm}
  end
 end
 return r
end
local function swordSnapshot()
 local m=select('Charged Slash');local o=build.calcsTab.mainOutput
 for _,k in ipairs({'EnergyShieldLeechRateTotal','EnergyShieldLeechRate','ShockChance','ShockEffect','ShockDuration','EnemyAilmentThreshold'}) do if type(o[k])=='number' then m[k]=o[k] end end
 for k,v in pairs(o) do if type(k)=='string' and k:find('Shock',1,true) and type(v)=='number' and v==v and math.abs(v)<math.huge then m[k]=v end end
 return m
end
local function finishSwordQuestOptions()
 -- Real completed campaign rewards, not custom modifiers. Exact options are
 -- validated against native QuestRewards.lua; unrelated/default quests stay.
 local wanted={
  Medallion='30% increased Charm Charges Gained\n\t+1 Charm Slot',
  ['Venom Draught']='25% increased Mana Regeneration Rate',
  ['Tribal Medicine']='30% increased Global Armour, Evasion and Energy Shield',
  ["Tawhoa's Test"]='+5 to Dexterity',
  ["Tasalio's Test"]='+5 to Intelligence',
  ["Ngamahu's Test"]='+5 to Strength',
  ['Goddess of Justice']='30% increased Life Recovery from Flasks',
 }
 local changes,proof={},{}
 for _,quest in ipairs(data.questRewards) do
  local pick=wanted[quest.Info]
  if pick then
   local found=false;for _,option in ipairs(quest.Options or {}) do if option==pick then found=true end end
   assert(found,'quest option not in native data: '..quest.Info)
   local key='quest'..quest.Description..quest.Area..quest.Info;changes[key]=pick
   proof[#proof+1]={key=key,option=pick,act=quest.Act,area=quest.Area}
  end
 end
 assert(#proof==7,'missing campaign quest definitions');setConfig(changes);return proof
end
