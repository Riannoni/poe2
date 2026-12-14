-- Maximum ordinary rares and complete unique substitutions. No fake buffs.
local fixtures=assert(json.decode(read('/out/ideal-daggers-v12-gear.json')))
local report,errors,picks={},{},{}
local function good(m)
 return valid(m) and (m.FireResist or 0)>=75 and (m.ColdResist or 0)>=75 and
 (m.LightningResist or 0)>=75 and (m.ChaosResist or 0)>=75 and (m.HitChance or 0)>=99 and m.netNoLeech>=20
end
local function reload(xml,id) loadBuildFromXML(xml,id);frame();select('Shadow Assault',1,1) end
local function equip(slotName,item)
 assert(build.itemsTab:IsItemValidForSlot(item,slotName),slotName)
 build.itemsTab:AddItem(item,true);build.itemsTab.slots[slotName]:SetSelItemId(item.id);frame()
end
local function rare(it)
 local slot=build.itemsTab.slots[it.slot];local old=slot and build.itemsTab.items[slot.selItemId]
 local item=new('Item'):Item(it.raw)
 -- Preserve real augments, never copy ordinary affixes from the replaced item.
 if old then
  item.itemSocketCount=old.itemSocketCount;item.runes={}
  for i,n in ipairs(old.runes or {}) do item.runes[i]=n end
  item.enchantModLines={}
  for _,m in ipairs(old.enchantModLines or {}) do if m.line:match('^Allocates ') then item.enchantModLines[#item.enchantModLines+1]={line=m.line,enchant=true} end end
  item:UpdateRunes()
 end
 item:BuildAndParseRaw();equip(it.slot,item)
end
local function rares(items) for _,it in ipairs(items or {}) do rare(it) end end
local function unique(slotName,raw)
 local slot=assert(build.itemsTab.slots[slotName]);local old=build.itemsTab.items[slot.selItemId]
 local item=new('Item'):Item('Rarity: UNIQUE\n'..raw)
 assert(item.base,'unique base not found')
 if old and (old.itemSocketCount or 0)>0 then
  item.itemSocketCount=old.itemSocketCount;item.runes={}
  for i,n in ipairs(old.runes or {}) do item.runes[i]=n end;item:UpdateRunes()
 end
 item:BuildAndParseRaw();equip(slotName,item)
end
local function anoint(name,id)
 local slot=build.itemsTab.slots.Amulet;local old=build.itemsTab.items[slot.selItemId]
 local item=new('Item'):Item(old:BuildRaw());item.enchantModLines={}
 item.enchantModLines[1]={line='Allocates '..name,enchant=true};item:BuildAndParseRaw();equip('Amulet',item)
 assert(build.calcsTab.mainEnv.grantedPassives[id],'anoint failed')
end
local function supports(skill,list)
 local m,ok=setSupports(skill,list);assert(ok,'support incompatibility '..skill..' '..table.concat(list,', '));return m
end
local function allActions(name)
 local _,g=group(name);local r={}
 for j,a in ipairs(g.displaySkillList or {}) do
  for s,st in ipairs(a.activeEffect.grantedEffect.statSets or {{label=name}}) do
   local ok,m=pcall(select,name,j,s)
   if ok then
    local o=build.calcsTab.mainOutput;local a=build.calcsTab.mainEnv.player.mainSkill
    local function scalar(t)
     local z={};for k,v in pairs(t or {}) do if type(v)=='number' and v==v and math.abs(v)<math.huge or type(v)=='boolean' or type(v)=='string' then z[k]=v end end;return z
    end
    r[#r+1]={effectIndex=j,statIndex=s,label=st.label,metrics=m,mainHand=scalar(o.MainHand),offHand=scalar(o.OffHand),skillFlags=scalar(a.skillFlags),skillData=scalar(a.skillData)}
   end
  end
 end
 return r
end
local function metadata()
 local out={}
 for _,name in ipairs({'Weapon 1','Weapon 2','Body Armour','Helmet','Gloves','Boots','Ring 1','Ring 2','Amulet','Belt'}) do
  local slot=build.itemsTab.slots[name];local item=slot and build.itemsTab.items[slot.selItemId]
  if item then out[name]={raw=item:BuildRaw(),unparsed={}}
   for _,kind in ipairs({'explicitModLines','implicitModLines','enchantModLines','runeModLines'}) do
    for _,m in ipairs(item[kind] or {}) do if not m.bonded and (m.extra or not m.modList or #m.modList==0) then
     out[name].unparsed[#out[name].unparsed+1]={kind=kind,line=m.line,extra=m.extra}
    end end
   end
  end
 end
 return out
end
local function save(id,label)
 select('Shadow Assault',1,1);local p='/out/IDEAL12-'..id..'-'..label..'.xml'
 write(p,assert(build:SaveDB(p)));return p
end
local function record(id,label,extra)
 local main=select('Shadow Assault',1,1);local map=select('Blade of Night',1,1)
 local _,vg=group('Viper Strike');local viper=vg and vg.enabled~=false and select('Viper Strike',1,1) or nil
 local r={id=id,label=label,main=main,map=map,viperControl=viper,points=count(),valid=good(main) and good(map),extra=extra,
 shadow=allActions('Shadow Assault'),blade=allActions('Blade of Night'),gear=metadata()}
 r.path=save(id,label);report[#report+1]=r
 print('IDEAL12_PREMIUM',id,label,r.valid,main.TotalDPS,main.EnergyShield,main.PhysicalMaximumHitTaken,main.netNoLeech)
 return r
end
local function jewels(slotName)
 local item=new('Item'):Item('Rarity: RARE\nIdeal12 Resource Jewel\nSapphire\nItem Level: 80\nImplicits: 0\n')
 local groups,counts={}, {Prefix=0,Suffix=0};local proof={};item.explicitModLines={}
 for _,id in ipairs({'JewelEnergyShield','JewelChaosDamage','JewelManaRegeneration','JewelCriticalDamage'}) do
  local mod=assert(data.itemMods.Jewel[id]);local w=0
  for i,k in ipairs(mod.weightKey or {}) do if item.base.tags[k] then w=mod.weightVal[i];break end end
  assert(w>0 and mod.level<=80 and not groups[mod.group]);groups[mod.group]=true;counts[mod.type]=counts[mod.type]+1
  local lines={}
  for _,line in ipairs(mod) do
   local rolled=line:gsub('%((%-?%d+%.?%d*)%-(%-?%d+%.?%d*)%)',function(lo,hi) return hi end)
   item.explicitModLines[#item.explicitModLines+1]={line=rolled,modTags=mod.modTags,[mod.type]=true};lines[#lines+1]=rolled
  end
  proof[#proof+1]={id=id,group=mod.group,kind=mod.type,lines=lines,spawnWeight=w}
 end
 assert(counts.Prefix==2 and counts.Suffix==2);item:BuildAndParseRaw();equip(slotName,item);return proof
end
local function level100(id)
 build.characterLevel=100;build.characterLevelAutoMode=false
 if build.controls.characterLevel then build.controls.characterLevel:SetText('100') end;frame()
 local plan=assert(fixtures.pointPlans[id]);assert(#plan==10)
 for _,p in ipairs(plan) do
  local n=assert(build.spec.nodes[p.id]);assert(not n.alloc and not n.ascendancyName and not n.unlockConstraint and not n.variantRequirement,'restricted node')
  assert(n.path and #n.path==1,'non-adjacent planned node '..p.id)
  build.spec:AllocNode(n);frame()
 end
 local c=count();assert(c.ordinary==120 and c.asc==8,'120/8 budget failed')
 local proof={}
 for _,p in ipairs(plan) do if build.spec.nodes[p.id].type=='Socket' then proof[tostring(p.id)]=jewels('Jewel '..p.id) end end
 proof['25809']=jewels('Jewel 25809')
 -- Actual corrupted +1 skill gems, one legal corruption outcome; no +quality too.
 for _,name in ipairs({'Shadow Assault','Blade of Night','Viper Strike','Ethereal Knives','Grim Bargain','Eclipse'}) do
  local _,g=group(name);if g then g.gemList[1].corrupted=true;g.gemList[1].corruptLevel=1;build.skillsTab:ProcessSocketGroup(g) end
 end
 frame();return {points=plan,jewels=proof,gemCorruption='+1 level on level20 quality20 gems'}
end
local uniques={
 {name='atziri-disdain',slot='Helmet',repair='helmet',raw="Atziri's Disdain\nGold Circlet\nQuality: 20\nImplicits: 0\n{tags:mana}+100 to maximum Mana\n20% increased Rarity of Items found\nGain 15% of maximum Life as Extra maximum Energy Shield\n10% of Damage taken bypasses Energy Shield"},
 {name='vestige-darkness',slot='Helmet',repair='helmet',raw="Vestige of Darkness\nTenebrous Crown\nQuality: 20\nImplicits: 0\n200% increased Armour and Energy Shield\n+30 to Strength and Intelligence\nPhysical damage from Hits Contributes to Chill Magnitude and Freeze Buildup\nEnemies in your Presence are Blinded\nThe Bodach haunts your Presence"},
 {name='ming-heart',slot='Ring 1',repair='ring',raw="Ming's Heart\nAmethyst Ring\nCatalyst: Chayula's\nCatalystQuality: 20\nImplicits: 1\n{tags:chaos}+13% to Chaos Resistance\n{tags:chaos}Gain 40% of Damage as Extra Chaos Damage\n{tags:life}20% reduced maximum Life\n{tags:defences}30% reduced Global Armour, Evasion and Energy Shield"},
 {name='dream-fragments',slot='Ring 1',repair='ring',raw="Dream Fragments\nSapphire Ring\nCatalyst: Neural\nCatalystQuality: 20\nImplicits: 1\n{tags:cold}+30% to Cold Resistance\n{tags:mana}15% increased maximum Mana\n{tags:mana}50% increased Mana Regeneration Rate\nYou cannot be Chilled or Frozen"},
 {name='veilpiercer',slot='Ring 1',repair='ring',raw="Veilpiercer\nAmethyst Ring\nCatalyst: Neural\nCatalystQuality: 20\nImplicits: 1\n{tags:chaos}+13% to Chaos Resistance\n{tags:mana}+100 to maximum Mana\n{tags:attribute}+25 to Intelligence\nCurses you inflict can affect Hexproof Enemies\nCurses you inflict spread to enemies within 3 metres when Cursed enemy dies\nGain 1 Dark Whisper every second there is a Cursed Enemy in your Presence\n40% increased Damage with Hits against targets in your Presence"},
 {name='essentia-sanguis',slot='Gloves',repair='gloves',leech=true,raw="Essentia Sanguis\nFurtive Wraps\nQuality: 20\nImplicits: 0\n70% increased Evasion and Energy Shield\nAdds 1 to 50 Lightning damage to Attacks\n+25 to Intelligence\n+35% to Lightning Resistance\nLife Leech is Converted to Energy Shield Leech"},
 {name='maligaro-virtuosity',slot='Gloves',repair='gloves',raw="Maligaro's Virtuosity\nFine Bracers\nQuality: 20\nImplicits: 0\n80% increased Evasion Rating\n30% increased Critical Hit Chance\n5% increased Attack Speed\n+20 to Dexterity\nYour Critical Hit Chance cannot be Rerolled\nYour Critical Damage Bonus is 250%"},
}
local skillsets={
 {name='resource',s={'Chaos Attunement','Close Combat II','Efficiency II','Heft','Rapid Attacks II'}},
 {name='crescendo',s={'Crescendo II','Close Combat II','Efficiency II','Heft','Rapid Attacks II'}},
 {name='physical-resource',s={'Brutality II','Close Combat II','Efficiency II','Heft','Rapid Attacks II'}},
 {name='physical-chaos-full',s={'Brutality II','Chaos Attunement','Close Combat II','Heft','Rapid Attacks II'}},
 {name='physical-chaos-resource',s={'Brutality II','Chaos Attunement','Close Combat II','Efficiency II','Rapid Attacks II'}},
 {name='physical-crescendo-resource',s={'Brutality II','Crescendo II','Close Combat II','Efficiency II','Rapid Attacks II'}},
 {name='lightning-full',s={'Chaos Attunement','Lightning Attunement','Close Combat II','Heft','Rapid Attacks II'}},
 {name='area-full',s={'Chaos Attunement','Concentrated Area','Close Combat II','Heft','Rapid Attacks II'}},
 {name='area-resource',s={'Chaos Attunement','Concentrated Area','Efficiency II','Heft','Rapid Attacks II'}},
}
for _,id in ipairs({'MM-01B','MM-02A'}) do if include(id) then
 local ok,err=xpcall(function()
  local source=read('/out/IDEAL12-'..id..'-resource-core.xml');reload(source,id)
  local control=record(id,'practical90-shadow',{})
  rares(fixtures.common);rares(fixtures.weapons[1].items)
  local allRare90=assert(build:SaveDB('rare90'))
  record(id,'rare-max90',{})
  local pointProof=level100(id)
  local allRare100=assert(build:SaveDB('rare100'))
  record(id,'rare-max100',pointProof)
  for _,w in ipairs(fixtures.weapons) do
   reload(allRare100,id);rares(w.items);record(id,'weapon100-'..w.name,{fixture=w.name,affixes=w.items})
  end
  for _,p in ipairs(fixtures.alternatives) do
   reload(allRare100,id);rares(p.items);record(id,'armour100-'..p.name,{affixes=p.items})
  end
  for _,u in ipairs(uniques) do
   reload(allRare100,id);rares(fixtures.repairs[u.repair]);if u.leech then rares(fixtures.repairs.leech) end
   unique(u.slot,u.raw);record(id,'unique100-'..u.name,{unique=u.name,repair=u.repair,leechSource=u.leech and 'full replacement rare ring with LifeLeechPermyriad' or nil})
   if u.name=='atziri-disdain' and id=='MM-01B' then
    anoint('Heavy Buffer',27491);record(id,'unique100-atziri-heavy-buffer',{recipe={'DilutedLiquidGreed','LiquidParanoia','ConcentratedLiquidIsolation'}})
   end
  end
  for _,s in ipairs(skillsets) do
   reload(allRare100,id);supports('Shadow Assault',s.s);record(id,'support100-'..s.name,{supports=s.s})
  end
  -- Main complete-cycle candidate: Darkness implicit, still +4 levels on BOTH
  -- weapons. Its resource benefits are not converted to fabricated native DPS.
  reload(allRare100,id);rares(fixtures.weapons[2].items)
  supports('Shadow Assault',{'Crescendo II','Close Combat II','Efficiency II','Heft','Rapid Attacks II'})
  supports('Blade of Night',{'Chaos Attunement','Magnified Area II','Efficiency II','Heft','Rapid Attacks II'})
  local candidate=record(id,'premium100-shadow',{darkness=54,shades=5,buttons=6,source='Game resource caps, not native calculated outputs'})
  picks[id]={practical=control.path,premium=candidate.path,valid=candidate.valid}
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=id,error=tostring(err)};print('IDEAL12_PREMIUM_ERROR',id,err) end
end end
write('/out/ideal-daggers-v12-premium.json',json.encode({results=report,errors=errors,picks=picks,fixtures=fixtures,notes={
 'Full ordinary rare replacements; one Neural catalyst per jewellery item.',
 'Level100 has exactly ten additional connected ordinary points, total120; not a claim about all campaign quest points.',
 'Unique stats replace all former rare stats; repairs occupy actual ordinary affix slots.',
 'Crescendo and Eclipse require event/uptime measurement. Native direct hit DPS is not the complete build DPS.',
 'Independent final requirement/item reimport audit is required.'}},{indent=true})..'\n')
print('IDEAL12_PREMIUM_DONE',#report,#errors)
if #errors>0 then os.exit(1) end
