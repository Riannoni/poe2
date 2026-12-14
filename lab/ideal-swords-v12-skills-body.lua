-- Joint upper-rare, actual +melee gloves and support screen. Utility package
-- exports component damage without inventing target overlap or buff uptime.
local rows,errors,picks,packages={},{},{},{}
local function activeSups(name)
 local _,g=group(name);local r={};for i=2,#g.gemList do if g.gemList[i].enabled~=false then r[#r+1]=g.gemList[i].nameSpec end end;return r
end
local function setLevel(name,level,q)
 local _,g=group(name);assert(g,name);g.gemList[1].level=level;g.gemList[1].quality=q or 0;g.enabled=true;build.skillsTab:ProcessSocketGroup(g);frame()
end
local function setEnabled(name,yes)
 local _,g=group(name);if g then g.enabled=yes;build.skillsTab:ProcessSocketGroup(g);frame() end
end
local function export(id,label)
 local file='V12-'..id..'-'..label..'.xml';select('Charged Slash');write('/out/'..file,assert(build:SaveDB(file)));return file
end
local function checkpoint()
 write('/out/ideal-swords-v12-skills.json',json.encode({results=rows,errors=errors,picks=picks,packages=packages},{indent=true})..'\n')
end
local gears={'melee-gloves','triple-es','triple-es-amulet','atziri-heavy'}
for _,id in ipairs(swordIDs) do if include(id) then
 local choices={}
 for _,gear in ipairs(gears) do if gear~='atziri-heavy' or id=='MM-07B' then
  local ok,err=xpcall(function()
   loadBuildFromXML(read('/out/V12-'..id..'-weapon-elemental.xml'),id);frame();select('Charged Slash')
   local proof={};local g=cp(defaultGroups)
   for _,s in ipairs({'Weapon 1','Weapon 2'}) do replaceGroup(g,s,'LocalIncreasedPhysicalDamagePercentAndAccuracyRating','IncreasedWeaponElementalDamagePercent') end
   replaceGroup(g,'Gloves','LightningResistance','GlobalIncreaseMeleeSkillGemLevel')
   if gear:match('^triple%-es') then
    replaceGroup(g,'Body Armour','IncreasedLife','LocalIncreasedEnergyShieldAndBase')
    for _,s in ipairs({'Helmet','Gloves'}) do replaceGroup(g,s,'IncreasedLife','LocalIncreasedEnergyShieldAndLife') end
    replaceGroup(g,'Boots','IncreasedLife','LocalEnergyShield')
    if gear=='triple-es-amulet' then replaceGroup(g,'Amulet','IncreasedLife','GlobalEnergyShieldPercent') end
   elseif gear=='atziri-heavy' then
    replaceGroup(g,'Ring 1','Intelligence','FireResistance');replaceGroup(g,'Ring 2','Dexterity','ColdResistance')
   end
   highRares(g,proof)
   if gear=='atziri-heavy' then
    unique('Helmet',"Atziri's Disdain\nGold Circlet\nItem Level: 85\nQuality: 20\nImplicits: 0\n+100 to maximum Mana\n20% increased Rarity of Items found\nGain 15% of maximum Life as Extra maximum Energy Shield\n10% of Damage taken bypasses Energy Shield",proof,'Legacy of Greymake');anoint('Heavy Buffer',proof)
   end
   local original=activeSups('Charged Slash');local base=assert(build:SaveDB('gear'))
   local options={{name='original',supports=original}}
   local targets={'Rapid Attacks II',id=='MM-07B' and 'Lightning Mastery' or 'Efficiency II'}
   for _,target in ipairs(targets) do for _,replacement in ipairs({'Elemental Focus','Chaos Attunement','Lightning Mastery'}) do
    local s,has={},false;for i,v in ipairs(original) do s[i]=v;if v==replacement then has=true end;if v==target then s[i]=replacement end end
    if not has then options[#options+1]={name=target..'-to-'..replacement,supports=s} end
   end end
   for _,option in ipairs(options) do
    loadBuildFromXML(base,id);frame()
    local _,compatible=setSupports('Charged Slash',option.supports)
    local attrOK,attrs=fixAttrs();local m=swordSnapshot();local active=build.calcsTab.mainEnv.player.mainSkill
    local r={id=id,gear=gear,case=option.name,proof=proof,supports=option.supports,metrics=m,compatible=compatible,cannotShock=active.skillModList:Flag(nil,'CannotShock'),attributeChanges=attrs,count=count()}
    r.valid=eligible(m) and compatible and attrOK
    r.file=export(id,gear..'-'..option.name:gsub('[^%w]+','-'))
    rows[#rows+1]=r;if r.valid then choices[#choices+1]=r end
    print('IDEAL_SWORDS12_SKILLS',id,gear,option.name,r.valid,m.TotalDPS,m.EnergyShield,m.PhysicalMaximumHitTaken,m.netNoLeech)
    checkpoint()
   end
  end,debug.traceback)
  if not ok then errors[#errors+1]={id=id,gear=gear,error=tostring(err)};print('IDEAL_SWORDS12_SKILLS_ERROR',id,gear,err) end
 end end
 -- Two explicit Pareto choices: balanced primary damage subject to ES/physical
 -- floors; defensive choice subject to at least 90% of the balanced damage.
 local balanced,defensive
 for _,r in ipairs(choices) do
  if r.metrics.EnergyShield>=3282 and r.metrics.PhysicalMaximumHitTaken>=(id=='MM-03B' and 8850 or id=='MM-06B' and 6923 or 6782) then
   if not balanced or r.metrics.TotalDPS>balanced.metrics.TotalDPS then balanced=r end
  end
 end
 if balanced then
  for _,r in ipairs(choices) do if r.metrics.TotalDPS>=balanced.metrics.TotalDPS*.9 then
   if not defensive or r.metrics.PhysicalMaximumHitTaken>defensive.metrics.PhysicalMaximumHitTaken then defensive=r end
  end end
  picks[id]={balanced=balanced,defensive=defensive}
  for _,mode in ipairs({'balanced','defensive'}) do
   local choice=picks[id][mode]
   if choice then
    local ok,err=xpcall(function()
     loadBuildFromXML(read('/out/'..choice.file),id);frame()
     setEnabled('War Banner',false);addSkill('Herald of Thunder',15);setLevel('Herald of Thunder',15,20)
     setSupports('Herald of Thunder',{'Shock Siphon'})
     setEnabled('Intimidate',false);setEnabled('Parry',false);setEnabled('Sword Slash',false)
     addSkill('Earthrend',20);setLevel('Earthrend',20,20)
     setSupports('Earthrend',{'Efficiency II','Lightning Attunement','Living Lightning II','Galvanising Blades II','Prolonged Duration II'})
     setLevel('Blade Conduit',15,20);setSupports('Blade Conduit',{'Efficiency II','Persistent Ground II','Shock Conduction II','Lasting Shock'})
     setLevel('Sand Scour',10,20);setSupports('Sand Scour',{'Efficiency II','Rage II','Defensive Stance','Cleaving Stance'})
     local data={id=id,mode=mode,choice=choice.file,main=swordSnapshot(),charged=actionData('Charged Slash'),earthrend=actionData('Earthrend'),conduit=actionData('Blade Conduit'),sand=actionData('Sand Scour'),herald=actionData('Herald of Thunder'),buttons={'Sand Scour (hold for Ready Stance)','Charged Slash','Earthrend','Blade Conduit','Convalescence',id=='MM-03B' and 'Temporal Rift' or 'Rending Dash'},notes={'Component snapshots only; do not sum overlapping projectiles/beams or assume maximum living minions.','Galvanising Blades II is exported but its buff is unsupported in pinned PoB, and adds zero to quoted native primary DPS.','Blade Conduit ground and Sand Scour blind/rage remain unforced; separate conditional scenarios must declare uptime.'}}
     data.file=export(id,mode..'-package90');packages[#packages+1]=data;checkpoint()
    end,debug.traceback)
    if not ok then errors[#errors+1]={id=id,mode=mode,error=tostring(err)};print('IDEAL_SWORDS12_PACKAGE_ERROR',id,mode,err) end
   end
  end
 end
end end
checkpoint();print('IDEAL_SWORDS12_SKILLS_DONE',#rows,#packages,#errors)
if #errors>0 then os.exit(1) end
