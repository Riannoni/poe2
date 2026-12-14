-- Reproducible, bounded augmentation experiment on immutable integrated XMLs.
-- Runes are real socketed items, never custom-mod simulations. No Bonded unlock.
local inputs=assert(json.decode(read('/out/audit-inputs.json')))
local report,errors,picks={},{},{}
local function boss(id) return dagger(id) and 'Viper Strike' or 'Charged Slash' end
local function supports(name)
 local _,g=group(name);local r={}
 for i=2,#g.gemList do if g.gemList[i].enabled~=false then r[#r+1]=g.gemList[i].nameSpec end end
 return r
end
local function eligible(m)
 return valid(m) and m.FireResist>=75 and m.ColdResist>=75 and m.LightningResist>=75 and m.ChaosResist>=75 and (m.HitChance or 0)>=99 and m.netNoLeech>=20
end
local function quality(name)
 local _,g=group(name);g.gemList[1].quality=20;build.skillsTab:ProcessSocketGroup(g);frame()
end
local function reset(rec)
 loadBuildFromXML(read(rec.path),rec.id);frame();select(boss(rec.id))
end
local function rune(slotName,names)
 local slot=assert(build.itemsTab.slots[slotName]);local old=assert(build.itemsTab.items[slot.selItemId])
 assert(#names<=(old.base.socketLimit or 0),'socket base limit: '..slotName)
 -- Conservative ordinary capacity: one per 1H/helmet/gloves/boots, two body.
 assert(#names<=(slotName=='Body Armour' and 2 or 1),'conservative socket cap')
 local item=new('Item'):Item(old:BuildRaw())
 item.itemSocketCount=#names;item.runes={}
 for i,n in ipairs(names) do
  assert(data.itemMods.Runes[n],'unknown augment '..n);item.runes[i]=n
 end
 item:UpdateRunes();item:BuildAndParseRaw()
 assert(item.itemSocketCount==#names)
 for i,n in ipairs(names) do assert(item.runes[i]==n) end
 for _,m in ipairs(item.runeModLines) do
  if not m.bonded then assert(not m.extra and m.modList and #m.modList>0,'unparsed augment: '..m.line) end
 end
 build.itemsTab:AddItem(item,true);slot:SetSelItemId(item.id);frame()
end
local presets={
 {name='quality20'},
 {name='ordinary-balanced',weapon='Greater Iron Rune',helmet='Greater Inspiration Rune',gloves='Greater Iron Rune',boots='Greater Iron Rune'},
 {name='ordinary-mana',weapon='Greater Iron Rune',helmet='Greater Inspiration Rune',gloves='Greater Inspiration Rune',boots='Greater Inspiration Rune'},
 {name='agony-balanced',weapon="Fenumus' Rune of Agony",helmet='Greater Inspiration Rune',gloves='Greater Iron Rune',boots='Greater Iron Rune'},
 {name='greymake-balanced',weapon="Fenumus' Rune of Agony",helmet='Legacy of Greymake',gloves='Greater Iron Rune',boots='Greater Iron Rune'},
}
local function apply(rec,preset)
 reset(rec);quality(boss(rec.id))
 if preset.weapon then
  rune('Weapon 1',{preset.weapon});rune('Weapon 2',{'Greater Iron Rune'})
  rune('Body Armour',{'Greater Inspiration Rune','Greater Inspiration Rune'})
  rune('Helmet',{preset.helmet});rune('Gloves',{preset.gloves});rune('Boots',{preset.boots})
 end
 return select(boss(rec.id))
end
local function save(rec,label)
 local file='V11-'..rec.id..'-'..label..'.xml'
 write('/out/'..file,assert(build:SaveDB(file)));return file
end
local function record(rec,preset,sups,label)
 local m=select(boss(rec.id));local map
 if dagger(rec.id) then map=select('Blade of Night');m=select(boss(rec.id)) end
 local r={id=rec.id,preset=preset.name,case=label,supports=sups,metrics=m,map=map,valid=eligible(m) and (not map or eligible(map))}
 report[#report+1]=r
 return r
end
for _,rec in ipairs(inputs) do if include(rec.id) then
 local ok,err=xpcall(function()
  reset(rec);local name=boss(rec.id);local original=supports(name)
  record(rec,{name='baseline'},original,'reimported-control')
  local byPreset={}
  for _,preset in ipairs(presets) do
   apply(rec,preset);local baseS=supports(name);local xml=assert(build:SaveDB('preset'))
   local options={{label='original-supports',supports=baseS}}
   local replacement=dagger(rec.id) and {'Supercritical','Lightning Attunement','Crescendo II','Heavy Swing'} or {'Lightning Mastery','Supercritical','Chaos Attunement','Elemental Penetration'}
   for i,n in ipairs(baseS) do if n=='Efficiency II' then
    for _,candidate in ipairs(replacement) do
     local a,seen={},false
     for j,x in ipairs(baseS) do a[j]=j==i and candidate or x;if x==candidate then seen=true end end
     if not seen then options[#options+1]={label='efficiency-to-'..candidate,supports=a} end
    end
   end end
   local best
   for _,option in ipairs(options) do
    loadBuildFromXML(xml,rec.id);frame()
    local _,compatible=setSupports(name,option.supports)
    local r=record(rec,preset,option.supports,option.label);r.compatible=compatible;r.valid=r.valid and compatible
    if r.valid and (not best or r.metrics.TotalDPS>best.metrics.TotalDPS) then
     r.file=save(rec,preset.name);best=r
    end
   end
   if best then byPreset[preset.name]=best end
   print('AUGMENT11_PRESET',rec.id,preset.name,best and best.metrics.TotalDPS or 'none')
  end
  picks[rec.id]=byPreset
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,error=tostring(err)};print('AUGMENT11_ERROR',rec.id,err) end
end end
write('/out/augment-v11.json',json.encode({results=report,picks=picks,errors=errors},{indent=true})..'\n')
print('AUGMENT11_DONE',#report,#errors)
if #errors>0 then os.exit(1) end
