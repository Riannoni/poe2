-- Separate player attacks, Shade Dash and utility events. No continuous full-DPS
-- sum, synthetic Darkness multiplier, persistent Eclipse, or free unique stats.
local inputs=assert(json.decode(read('/out/audit-inputs.json')))
local report,errors={},{ }
local function eligible(m)
 return valid(m) and (m.FireResist or 0)>=75 and (m.ColdResist or 0)>=75 and
  (m.LightningResist or 0)>=75 and (m.ChaosResist or 0)>=75 and
  (m.HitChance or 0)>=99 and (m.netNoLeech or -1)>=20
end
local function load(rec)
 loadBuildFromXML(read(rec.xml or rec.path),rec.id);frame();select('Viper Strike')
end
local function gem(name,level,q,enabled)
 addSkill(name,level)
 local _,g=group(name);g.gemList[1].level=level;g.gemList[1].quality=q or 0
 g.enabled=enabled~=false;build.skillsTab:ProcessSocketGroup(g);frame()
end
local function disable(name)
 local _,g=group(name);if g then g.enabled=false;build.skillsTab:ProcessSocketGroup(g);frame() end
end
local function sups(name,list)
 local m,ok=setSupports(name,list);assert(ok,'incompatible supports for '..name..': '..table.concat(list,', '));return m
end
local function activeSupports(name)
 local _,g=group(name);local r={};for i=2,#g.gemList do r[#r+1]=g.gemList[i].nameSpec end;return r
end
local function captures(name)
 local _,g=group(name);local out={}
 for j,a in ipairs(g.displaySkillList or {}) do
  for s,st in ipairs(a.activeEffect.grantedEffect.statSets or {{label=name}}) do
   local ok,m=pcall(select,name,j,s)
   out[#out+1]={effectIndex=j,statIndex=s,label=st.label,effect=ok and m.effect or nil,metrics=ok and m or nil,error=not ok and tostring(m) or nil}
  end
 end
 return out
end
local function utility(rec)
 disable('Shadow Extraction');disable('Whispers of the Damned');disable('Despair')
 gem('Shadow Assault',20,20)
 gem('Shroud',1,20)
 sups('Shroud',{'Conceal','Cooldown Recovery II','Rapid Attacks II','Efficiency II'})
 gem('Ethereal Knives',20,20)
 sups('Ethereal Knives',{'Efficiency II','Rapid Attacks II','Retreat III','Heft','Impale'})
 gem('Grim Bargain',20,20)
 gem('Eclipse',20,20)
 sups('Eclipse',{'Efficiency II','Rapid Casting II','Glorious Carnage','Mobility','Reprieve'})
 -- Keep no more than six bound combat keys: Nightmare is a separate boss swap.
 gem('Nightmare',20,20)
 sups('Nightmare',{'Chaos Attunement','Close Combat II','Rapid Attacks II','Heft','Prolonged Duration II'})
 disable('Nightmare')
 -- Disable Rage generation in a dedicated Darkness build; no free empty socket.
 local map=activeSupports('Blade of Night')
 for i,n in ipairs(map) do if n=='Rage III' or n=='Rage II' then map[i]='Lightning Attunement' end end
 sups('Blade of Night',map)
end
local options={
 {name='resource-core',s={'Chaos Attunement','Close Combat II','Efficiency II','Heft','Rapid Attacks II'}},
 {name='crescendo-resource',s={'Crescendo II','Close Combat II','Efficiency II','Heft','Rapid Attacks II'}},
 {name='crescendo-chaos',s={'Crescendo II','Chaos Attunement','Close Combat II','Efficiency II','Rapid Attacks II'}},
 {name='crescendo-full',s={'Crescendo II','Chaos Attunement','Close Combat II','Heft','Rapid Attacks II'}},
 {name='concentrated-resource',s={'Chaos Attunement','Concentrated Area','Efficiency II','Heft','Rapid Attacks II'}},
 {name='concentrated-crescendo',s={'Crescendo II','Concentrated Area','Efficiency II','Heft','Rapid Attacks II'}},
 {name='concentrated-full',s={'Chaos Attunement','Concentrated Area','Close Combat II','Heft','Rapid Attacks II'}},
 {name='lightning-full',s={'Chaos Attunement','Lightning Attunement','Close Combat II','Heft','Rapid Attacks II'}},
 {name='physical-resource',s={'Brutality II','Close Combat II','Efficiency II','Heft','Rapid Attacks II'}},
 {name='crit-resource',s={'Chaos Attunement','Close Combat II','Efficiency II','Supercritical','Rapid Attacks II'}},
 {name='heavy-resource',s={'Chaos Attunement','Close Combat II','Efficiency II','Heavy Swing','Rapid Attacks II'}},
 {name='shade-life',s={'Chaos Attunement','Close Combat II','Efficiency II','Resilient Shades II','Rapid Attacks II'}},
 {name='impaling-blade',s={'Chaos Attunement','Close Combat II','Efficiency II','Impaling Blade II','Rapid Attacks II'}},
 {name='impale',s={'Chaos Attunement','Close Combat II','Efficiency II','Impale','Rapid Attacks II'}},
}
local function save(rec,label)
 select('Shadow Assault',1,1)
 local path='/out/IDEAL12-'..rec.id..'-'..label..'.xml'
 write(path,assert(build:SaveDB(path)));return path
end
local function record(rec,kind,label,details)
 local a=select('Shadow Assault',1,1);local map=select('Blade of Night',1,1)
 local vip=select('Viper Strike',1,1)
 local r={id=rec.id,kind=kind,label=label,details=details,main=a,map=map,viperControl=vip,
  points=count(),supports=activeSupports('Shadow Assault'),valid=eligible(a) and eligible(map),
  shadow=captures('Shadow Assault'),blade=captures('Blade of Night')}
 select('Shadow Assault',1,1)
 r.path=save(rec,label);report[#report+1]=r
 print('IDEAL12_DAGGER',rec.id,kind,label,r.valid,a.TotalDPS,a.netNoLeech)
 return r
end
local function weapon(slotName,baseName,implicit,suffixReplacement)
 local slot=assert(build.itemsTab.slots[slotName]);local old=assert(build.itemsTab.items[slot.selItemId])
 local raw=old:BuildRaw()
 raw=raw:gsub('\nHoned Dagger\n','\n'..baseName..'\n')
 raw=raw:gsub('\nLevelReq: %d+','') -- requirements must come from the new actual base
 local item=new('Item'):Item(raw)
 item.implicitModLines={}
 if implicit then item.implicitModLines[1]={line=implicit} end
 if suffixReplacement then
  local found=false
  for _,m in ipairs(item.explicitModLines) do
   if m.line=='61% increased Critical Hit Chance' then m.line=suffixReplacement;found=true end
  end
  assert(found,'missing replaceable local crit suffix')
 end
 item:BuildAndParseRaw();assert(item.base.name==baseName)
 build.itemsTab:AddItem(item,true);slot:SetSelItemId(item.id);frame()
 return item:BuildRaw()
end
for _,rec in ipairs(inputs) do if dagger(rec.id) and include(rec.id) then
 local ok,err=xpcall(function()
  load(rec)
  record(rec,'control','core-v11',{})
  utility(rec)
  local utilityXml=assert(build:SaveDB('utility-base'))
  for _,o in ipairs(options) do
   loadBuildFromXML(utilityXml,rec.id);frame()
   local work,e=pcall(function() sups('Shadow Assault',o.s);record(rec,'support',o.name,{}) end)
   if not work then errors[#errors+1]={id=rec.id,case=o.name,error=tostring(e)};print('IDEAL12_CASE_ERROR',rec.id,o.name,e) end
  end
  loadBuildFromXML(utilityXml,rec.id);frame()
  sups('Shadow Assault',options[1].s)
  local skillXml=assert(build:SaveDB('skill-base'))
  local bases={
   {name='Honed Dagger'},
   {name='Spectral Kris',implicit='+7 to Maximum Darkness',darkness=14},
   {name='Ornate Knife',implicit='Damage of Ambushing Hits with this weapon is Lucky'},
   {name='Crescent Dagger',implicit='Ambushing Strikes are Lunaris Boosted'},
  }
  for _,base in ipairs(bases) do
   loadBuildFromXML(skillXml,rec.id);frame()
   local raws={weapon('Weapon 1',base.name,base.implicit),weapon('Weapon 2',base.name,base.implicit)}
   record(rec,'weapon-base','base-'..base.name:gsub(' ','-'),{raw=raws,extraDarkness=base.darkness,modelGap=base.implicit~=nil})
  end
  for _,suffix in ipairs({{name='shade',line='+1 to Shade Limit',affix='MaximumShades1'},{name='darkness',line='+10 to Maximum Darkness',affix='MaximumDarkness2'}}) do
   for _,n in ipairs({1,2}) do
    loadBuildFromXML(skillXml,rec.id);frame();local raws={}
    for i=1,2 do raws[#raws+1]=weapon('Weapon '..i,'Spectral Kris','+7 to Maximum Darkness',i<=n and suffix.line or nil) end
    record(rec,'weapon-suffix','spectral-'..suffix.name..'-'..n,{raw=raws,replaced='LocalCriticalStrikeChance',affix=suffix.affix,extraDarkness=14+(suffix.name=='darkness' and n*10 or 0),extraShades=suffix.name=='shade' and n or 0,modelGap=true})
   end
  end
  loadBuildFromXML(skillXml,rec.id);frame()
  local a={id=rec.id,kind='utility',actions=actions(),note='Event costs and cooldowns only; Nightmare is disabled in this main profile.'}
  select('Shadow Assault',1,1);report[#report+1]=a
  -- Save the optional, separately costed Nightmare profile for audit/research.
  gem('Nightmare',20,20);report[#report+1]={id=rec.id,kind='nightmare-swap',actions=captures('Nightmare'),path=save(rec,'nightmare-swap')}
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,error=tostring(err)};print('IDEAL12_ERROR',rec.id,err) end
end end
write('/out/ideal-daggers-v12.json',json.encode({results=report,errors=errors,notes={
 'Independent final requirement/item reimport audit is required.',
 'No native shade/impale/Darkness uptime total is claimed. These mechanics are not implemented fully by the pinned engine.',
 'Weapon suffix alternatives fully replace local critical chance. They are legal game affixes but may remain unparsed.',
 'Do not add TotalDPS of independent player actions or five continuously attacking shades.'}},{indent=true})..'\n')
print('IDEAL12_DAGGERS_DONE',#report,#errors)
if #errors>0 then os.exit(1) end
