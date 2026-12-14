local report,errors={},{ }
local function save(id,label)
 local file='V12-'..id..'-'..label..'.xml';write('/out/'..file,assert(build:SaveDB(file)));return file
end
local cases={
 'control','upper-rares','weapon-lightning','weapon-elemental','weapon-lightning-elemental',
 'triple-es','triple-es-amulet','howa','essentia-leech','atziri','atziri-heavy',
}
for _,id in ipairs(swordIDs) do if include(id) then
 for _,label in ipairs(cases) do if not label:match('^atziri') or id=='MM-07B' then
  local ok,err=xpcall(function()
   resetSword(id);local proof={};local g=cp(defaultGroups)
   if label~='control' then
    if label=='weapon-lightning' then for _,s in ipairs({'Weapon 1','Weapon 2'}) do replaceGroup(g,s,'LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalLightningDamage') end end
    if label=='weapon-elemental' then for _,s in ipairs({'Weapon 1','Weapon 2'}) do replaceGroup(g,s,'LocalIncreasedPhysicalDamagePercentAndAccuracyRating','IncreasedWeaponElementalDamagePercent') end end
    if label=='weapon-lightning-elemental' then for _,s in ipairs({'Weapon 1','Weapon 2'}) do replaceGroup(g,s,'LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalLightningDamage');replaceGroup(g,s,'LocalPhysicalDamagePercent','IncreasedWeaponElementalDamagePercent') end end
    if label:match('^triple%-es') then
     for _,s in ipairs({'Body Armour','Helmet','Gloves'}) do replaceGroup(g,s,'IncreasedLife','LocalIncreasedEnergyShieldAndBase') end
     replaceGroup(g,'Boots','IncreasedLife','LocalEnergyShield')
     if label=='triple-es-amulet' then replaceGroup(g,'Amulet','IncreasedLife','GlobalEnergyShieldPercent') end
    end
    -- Rare jewellery pays for the actual resistance loss from each unique.
    if label=='howa' or label=='essentia-leech' or label:match('^atziri') then
     replaceGroup(g,'Ring 1','Intelligence','FireResistance')
    end
    if label=='essentia-leech' then replaceGroup(g,'Ring 1','Dexterity','LifeLeechPermyriad') end
    if label:match('^atziri') then replaceGroup(g,'Ring 2','Dexterity','ColdResistance') end
    highRares(g,proof)
    if label=='howa' then unique('Gloves','Hand of Wisdom and Action\nSpiral Wraps\nItem Level: 85\nQuality: 20\nImplicits: 0\n+25 to Dexterity\n+25 to Intelligence\n1% increased Attack Speed per 20 Dexterity\nAdds 1 to 10 Lightning Damage to Attacks per 20 Intelligence',proof,'Greater Iron Rune') end
    if label=='essentia-leech' then unique('Gloves','Essentia Sanguis\nFurtive Wraps\nItem Level: 85\nQuality: 20\nImplicits: 0\n70% increased Evasion and Energy Shield\nAdds 1 to 50 Lightning damage to Attacks\n+25 to Intelligence\n+35% to Lightning Resistance\nLife Leech is Converted to Energy Shield Leech',proof,'Greater Iron Rune') end
    if label:match('^atziri') then
     unique('Helmet',"Atziri's Disdain\nGold Circlet\nItem Level: 85\nQuality: 20\nImplicits: 0\n+100 to maximum Mana\n20% increased Rarity of Items found\nGain 15% of maximum Life as Extra maximum Energy Shield\n10% of Damage taken bypasses Energy Shield",proof,'Legacy of Greymake')
     if label=='atziri-heavy' then anoint('Heavy Buffer',proof) end
    end
   end
   local attrOK,attrs=fixAttrs();local m=swordSnapshot();local n=count();assert(n.ordinary==110 and n.asc==8)
   local r={id=id,case=label,metrics=m,valid=eligible(m) and attrOK,count=n,proof=proof,attributeChanges=attrs,charged=actionData('Charged Slash')}
   select('Charged Slash');r.file=save(id,label);report[#report+1]=r
   print('IDEAL_SWORDS12',id,label,r.valid,m.TotalDPS,m.EnergyShield,m.PhysicalMaximumHitTaken,m.netNoLeech)
   write('/out/ideal-swords-v12.json',json.encode({results=report,errors=errors},{indent=true})..'\n')
  end,debug.traceback)
  if not ok then errors[#errors+1]={id=id,case=label,error=tostring(err)};print('IDEAL_SWORDS12_ERROR',id,label,err) end
 end end
end end
write('/out/ideal-swords-v12.json',json.encode({results=report,errors=errors},{indent=true})..'\n')
print('IDEAL_SWORDS12_DONE',#report,#errors)
if #errors>0 then os.exit(1) end
