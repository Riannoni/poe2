-- Bounded amulet anoint and one-jewel experiment. No custom modifiers, assumed
-- ailments, free passive points, or changes to the supplied skill/support sets.
-- Anoint recipes checked against GGG poe2-skilltree-export commit
-- 73854d1d3484e99dac5a4f82f3b6e0ab9ee45c18; affixes read from pinned PoB data.
local inputs=assert(json.decode(read('/out/finish-inputs.json')))
local rows,errors,picks={},{},{}
local anoints={
 {label='none'},
 {label='conservative-casting',id=34300,name='Conservative Casting',recipe={'LiquidDisgust','LiquidDisgust','DilutedLiquidIre'}},
 {label='brain-storm',id=50498,name='Brain Storm',recipe={'ConcentratedLiquidSuffering','DilutedLiquidGuilt','DilutedLiquidGuilt'}},
 {label='soul-meridian',id=52971,name='The Soul Meridian',recipe={'LiquidEnvy','LiquidDisgust','ConcentratedLiquidFear'}},
 {label='efficient-casting',id=16790,name='Efficient Casting',swordsOnly=true,recipe={'DilutedLiquidGreed','LiquidParanoia','LiquidEnvy'}},
}
local jewelPlans={
 ['MM-01B']={socket=25809,anchor=13724,remove={7576},add={25809},base='Sapphire',tag='intjewel',mods={'JewelEnergyShield','JewelChaosDamage','JewelManaRegeneration','JewelCriticalDamage'}},
 ['MM-02A']={socket=25809,anchor=13724,remove={7576},add={25809},base='Sapphire',tag='intjewel',mods={'JewelEnergyShield','JewelChaosDamage','JewelManaRegeneration','JewelCriticalDamage'}},
 ['MM-03B']={socket=22613,anchor=40166,remove={7576,60230},add={32399,22613},base='Emerald',tag='dexjewel',mods={'JewelLightningDamage','JewelElementalDamage','JewelAttackSpeed','JewelCriticalDamage'}},
 ['MM-06B']={socket=22613,anchor=40166,remove={7576,60230},add={32399,22613},base='Emerald',tag='dexjewel',mods={'JewelLightningDamage','JewelElementalDamage','JewelAttackSpeed','JewelCriticalDamage'}},
 ['MM-07B']={socket=22613,anchor=40166,remove={7576,4157},add={32399,22613},base='Emerald',tag='dexjewel',mods={'JewelLightningDamage','JewelElementalDamage','JewelAttackSpeed','JewelCriticalDamage'}},
}
local function boss(id) return dagger(id) and 'Viper Strike' or 'Charged Slash' end
local function fixedCount()
 local n=count();assert(n.ordinary==110 and n.asc==8,'expected exactly 110 ordinary and 8 ascendancy points: '..json.encode(n));return n
end
local function eligible(m)
 return valid(m) and (m.FireResist or 0)>=75 and (m.ColdResist or 0)>=75 and (m.LightningResist or 0)>=75 and (m.ChaosResist or 0)>=75 and (m.HitChance or 0)>=99 and m.netNoLeech>=20
end
local function activeSupports(name)
 select(name)
 local _,g=group(name);local expected,actual,seen={},{},{}
 for _,e in ipairs(build.calcsTab.mainEnv.player.mainSkill.effectList or {}) do
  if e.grantedEffect.support then actual[#actual+1]=e.grantedEffect.name;seen[e.grantedEffect.name]=true end
 end
 for i=2,#g.gemList do
  local gem=g.gemList[i]
  if gem.enabled~=false then expected[#expected+1]=gem.nameSpec;assert(seen[gem.nameSpec],'unsupported active gem '..name..': '..gem.nameSpec) end
 end
 table.sort(actual)
 return {expected=expected,actual=actual}
end
local function allocatedIds()
 local r={};for id in pairs(build.spec.allocNodes) do r[#r+1]=id end;table.sort(r);return r
end
local function parsed(lines,context)
 for _,m in ipairs(lines or {}) do
  assert(not m.extra and m.modList and #m.modList>0,'unparsed '..context..': '..tostring(m.line))
 end
end
local function equip(slotName,item)
 assert(build.itemsTab:IsItemValidForSlot(item,slotName),'item invalid for '..slotName)
 build.itemsTab:AddItem(item,true)
 assert(build.itemsTab.slots[slotName],'missing slot '..slotName):SetSelItemId(item.id)
 frame()
end
local function applyAnoint(a)
 local slot=assert(build.itemsTab.slots.Amulet)
 local old=assert(build.itemsTab.items[slot.selItemId],'missing equipped amulet')
 local item=new('Item'):Item(old:BuildRaw())
 for i=#item.enchantModLines,1,-1 do
  if item.enchantModLines[i].line:match('^Allocates ') then table.remove(item.enchantModLines,i) end
 end
 if a.id then
  local node=assert(build.spec.nodes[a.id],'missing anoint node')
  assert((node.dn or node.name)==a.name,'anoint id/name mismatch')
  assert(not node.ascendancyName and not node.unlockConstraint and not node.variantRequirement,'restricted anoint')
  assert(not build.spec.allocNodes[a.id],'anoint duplicates an allocated passive: '..a.name)
  item.enchantModLines[#item.enchantModLines+1]={line='Allocates '..a.name,enchant=true}
 end
 item:BuildAndParseRaw();parsed(item.enchantModLines,'amulet enchant');equip('Amulet',item)
 if a.id then
  assert(build.calcsTab.mainEnv.grantedPassives[a.id],'anoint did not grant actual node '..a.name)
  assert(item:BuildRaw():find('{enchant}Allocates '..a.name,1,true),'anoint not serialized as enchant')
 end
 fixedCount()
end
local function positiveWeight(mod,base)
 for i,key in ipairs(mod.weightKey or {}) do
  if base.tags[key] then return (mod.weightVal[i] or 0)>0 end
 end
 return false
end
local function midpoint(line)
 return (line:gsub('%((%-?%d+%.?%d*)%-(%-?%d+%.?%d*)%)',function(lo,hi)
  return tostring(math.floor((tonumber(lo)+tonumber(hi))/2))
 end))
end
local function jewel(plan)
 local item=new('Item'):Item('Rarity: RARE\nV11 Research Jewel\n'..plan.base..'\nItem Level: 80\nImplicits: 0\n')
 assert(item.base and item.base.tags[plan.tag],'wrong jewel base')
 local counts={Prefix=0,Suffix=0};local groups,proof={},{}
 item.explicitModLines={}
 for _,id in ipairs(plan.mods) do
  local mod=assert(data.itemMods.Jewel[id],'missing generated jewel affix '..id)
  assert(positiveWeight(mod,item.base),'zero spawn weight '..id)
  assert(mod.level<=80,'affix level exceeds item level')
  assert(counts[mod.type]~=nil,'not a prefix or suffix '..id)
  counts[mod.type]=counts[mod.type]+1
  assert(not groups[mod.group],'duplicate jewel affix group '..mod.group);groups[mod.group]=true
  local lines={}
  for _,line in ipairs(mod) do
   local rolled=midpoint(line);assert(not rolled:find('%('),'unresolved affix range '..rolled)
   lines[#lines+1]=rolled
   item.explicitModLines[#item.explicitModLines+1]={line=rolled,modTags=mod.modTags,[mod.type]=true}
  end
  proof[#proof+1]={id=id,type=mod.type,group=mod.group,lines=lines,level=mod.level}
 end
 assert(counts.Prefix==2 and counts.Suffix==2,'jewel must be 2P2S')
 item:BuildAndParseRaw();parsed(item.explicitModLines,'jewel');return item,proof
end
local function applyJewel(plan)
 local spec=build.spec;assert(spec.allocNodes[plan.anchor],'missing planned path anchor')
 local before=allocatedIds()
 for i,id in ipairs(plan.remove) do
  local n=assert(spec.allocNodes[id],'missing removable passive '..id)
  assert(not n.ascendancyName and not n.isAttribute and n.type=='Normal','unsafe passive removal')
  local linked=0;for _,p in ipairs(n.linked or {}) do if p.alloc then linked=linked+1 end end
  assert(linked==1,'removal is not a leaf '..id)
  spec:DeallocNode(n);frame();assert(count().ordinary==110-i,'leaf removal removed extra nodes')
 end
 for i,id in ipairs(plan.add) do
  local n=assert(spec.nodes[id],'missing new node '..id)
  assert(not n.alloc and not n.ascendancyName and not n.unlockConstraint and not n.variantRequirement,'restricted or already allocated path node')
  assert(n.path and #n.path==1,'new node is not directly connected '..id)
  spec:AllocNode(n);frame()
  assert(n.alloc and count().ordinary==110-#plan.remove+i,'wrong allocation path')
 end
 fixedCount();assert(spec.allocNodes[plan.socket] and spec.nodes[plan.socket].type=='Socket','unallocated jewel socket')
 local slotName='Jewel '..plan.socket
 assert(build.itemsTab.slots[slotName].selItemId==0,'target jewel socket already occupied')
 local item,proof=jewel(plan);equip(slotName,item)
 assert(build.itemsTab.slots[slotName].selItemId==item.id,'jewel not equipped')
 return {socket=plan.socket,anchor=plan.anchor,removed=plan.remove,added=plan.add,before=before,after=allocatedIds(),affixes=proof,raw=item:BuildRaw()}
end
local function unparsedEquipped()
 local out,seen={},{}
 for _,slot in ipairs(build.itemsTab.orderedSlots) do
  local item=slot.selItemId and build.itemsTab.items[slot.selItemId]
  local active=not slot.inactive and (not slot.nodeId or build.spec.allocNodes[slot.nodeId])
  if item and active and not seen[item.id] then
   seen[item.id]=true
   for _,kind in ipairs({'enchantModLines','implicitModLines','explicitModLines','runeModLines'}) do
    for _,m in ipairs(item[kind] or {}) do
     if not m.bonded and (m.extra or not m.modList or #m.modList==0) then
      out[#out+1]={slot=slot.slotName,kind=kind,line=m.line,extra=m.extra}
     end
    end
   end
  end
 end
 return out
end
local function snapshotCase(rec,a,withJewel,proof)
 local main=select(boss(rec.id));local sups=activeSupports(boss(rec.id));local map,mapSupports
 if dagger(rec.id) then map=select('Blade of Night');mapSupports=activeSupports('Blade of Night') end
 main=select(boss(rec.id))
 local r={id=rec.id,input=rec.path,anoint=a,jewel=withJewel,proof=proof,metrics=main,map=map,supports=sups,mapSupports=mapSupports,count=fixedCount(),unparsed=unparsedEquipped(),nodes=allocatedIds()}
 r.valid=eligible(main) and (not map or eligible(map));return r
end
local function checkReload(rec,r,xml)
 loadBuildFromXML(xml,rec.id);frame();fixedCount()
 local re=snapshotCase(rec,r.anoint,r.jewel,r.proof)
 assert(json.encode(re.nodes)==json.encode(r.nodes),'passive nodes changed on reload')
 for _,k in ipairs({'TotalDPS','EnergyShield','PhysicalMaximumHitTaken','ManaRegenRecovery','ManaPerSecondCost','SpiritUnreserved','HitChance'}) do
  local x,y=r.metrics[k],re.metrics[k]
  if x and y then assert(math.abs(x-y)<=math.max(1e-7,math.abs(x)*1e-9),'metric changed on reload: '..k) end
 end
 if r.map then assert(math.abs(r.map.TotalDPS-re.map.TotalDPS)<=math.max(1e-7,r.map.TotalDPS*1e-9),'map DPS changed on reload') end
 if r.anoint.id then assert(build.calcsTab.mainEnv.grantedPassives[r.anoint.id],'anoint lost on reload') end
 if r.jewel then
  local slot=assert(build.itemsTab.slots['Jewel '..r.proof.socket]);assert(slot.selItemId>0,'jewel lost on reload')
 end
 r.reimport={passed=true,metrics=re.metrics,map=re.map,count=re.count,unparsed=re.unparsed}
 assert(r.valid==re.valid,'eligibility changed on reload')
end
for _,rec in ipairs(inputs) do if include(rec.id) then
 local ok,err=xpcall(function()
  local plan=assert(jewelPlans[rec.id],'unexpected build id '..rec.id)
  local original=read(rec.path);local candidates={}
  for _,a in ipairs(anoints) do if not (a.swordsOnly and dagger(rec.id)) then
   for _,withJewel in ipairs({false,true}) do
    loadBuildFromXML(original,rec.id);frame();fixedCount();select(boss(rec.id))
    applyAnoint(a)
    local proof=withJewel and applyJewel(plan) or nil
    local r=snapshotCase(rec,a,withJewel,proof)
    local name='V11-'..rec.id..'-passive-'..a.label..(withJewel and '-jewel' or '')..'.xml'
    local xml=assert(build:SaveDB(name));checkReload(rec,r,xml)
    if r.valid then write('/out/'..name,xml);r.file=name;candidates[#candidates+1]=r end
    rows[#rows+1]=r
    print('PASSIVE_FINISH11_CASE',rec.id,a.label,withJewel and 'jewel' or 'no-jewel',r.metrics.TotalDPS,r.metrics.netNoLeech,r.valid)
   end
  end end
  table.sort(candidates,function(a,b)return a.metrics.TotalDPS>b.metrics.TotalDPS end)
  picks[rec.id]=candidates[1] or {error='no eligible candidate'}
  assert(candidates[1],'no eligible candidate for '..rec.id)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,error=tostring(err)};print('PASSIVE_FINISH11_ERROR',rec.id,err) end
end end
write('/out/passive-finish-v11.json',json.encode({results=rows,picks=picks,errors=errors,source={pob='3d6df1a6600976d50131baa5698e606f31e51db5',gggTree='73854d1d3484e99dac5a4f82f3b6e0ab9ee45c18'},selection='Highest primary hit DPS among candidates satisfying caps, attributes, spirit and >=20 mana/s without leech for both boss and map. Other valid candidates remain available as defence/mana tradeoffs.'},{indent=true})..'\n')
print('PASSIVE_FINISH11_DONE',#rows,#errors)
if #errors>0 then os.exit(1) end
