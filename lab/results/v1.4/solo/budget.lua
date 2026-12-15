-- Run from pinned PoB src, mount lab as /lab/lab and working dir with 5 input XML as /out.
local function file(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
local code=file('/lab/lab/common-v06.lua')..'\n'..assert(file('/lab/lab/automation-transfer-v13-body.lua'):match('^(.-)for _,id in ipairs%(builds%) do'))
code=code:gsub('gem%(meta,20,q%)','gem(meta,18,q)'):gsub('gem%(curse,20,q%)','gem(curse,18,q)')
assert(loadstring(code..[====[
local function give(slot,raw)
 local item=new('Item'):Item(raw)
 assert(item.base,raw)
 item:BuildAndParseRaw()
 for _,m in ipairs(item.explicitModLines) do assert(not m.extra and m.modList and #m.modList>0,m.line) end
 build.itemsTab:AddItem(item,true)
 build.itemsTab.slots[slot]:SetSelItemId(item.id);frame()
 assert(build.calcsTab.mainEnv.player.itemList[slot].id==item.id,slot)
 return item
end
local seen={}
local function rare(name,implicit,mods)
 local base
 for _,b in pairs(data.itemBases) do if b.name==name and b.tags and b.tags.default then base=b;break end end
 local lines={'Rarity: RARE','Field Reserve',name,'Item Level: 80','Quality: 0','Implicits: '..(implicit and '1' or '0')}
 if implicit then table.insert(lines,implicit) end
 for _,m in ipairs(mods) do
  local best,bid
  for id,mod in pairs(data.itemMods.Item) do
   if mod.group==m[1] and mod.level<=m[2] and (mod.type=='Prefix' or mod.type=='Suffix') then
    local legal=false
    for i,k in ipairs(mod.weightKey or {}) do if base.tags[k] then legal=not k:match('^genesis_tree_') and (mod.weightVal[i] or 0)>0;break end end
    if legal and (not best or mod.level>best.level or mod.level==best.level and id>bid) then best=mod;bid=id end
   end
  end
  assert(best,m[1]);seen[name]=seen[name] or {};seen[name][bid]=best.level
  for _,l in ipairs(best) do table.insert(lines,(l:gsub('%((%-?%d+%.?%d*)%-(%-?%d+%.?%d*)%)',function(a,b)return tostring(math.floor((tonumber(a)+tonumber(b))/2)) end))) end
 end
 return table.concat(lines,'\n')
end
local crown=[[Rarity: UNIQUE
Crown of Eyes
Vermeil Circlet
Item Level: 80
Quality: 0
Implicits: 0
120% increased Energy Shield
+175 to Accuracy Rating
+12 to all Attributes
-10% to Fire Resistance
Increases and Reductions to Spell damage also apply to Attacks]]
local thread=[[Rarity: UNIQUE
Threaded Light
Woven Focus
Item Level: 80
Quality: 0
Implicits: 0
60% increased Energy Shield
35% increased Mana Regeneration Rate
20% increased Light Radius
10% increased Spell Damage per 10 Spirit]]
local sceptre=[[Rarity: NORMAL
Omen Sceptre
Item Level: 65
Quality: 0
Implicits: 1
Grants Skill: Level 14 Malice]]
local focus={{'LocalEnergyShield',48},{'LocalEnergyShieldPercent',48},{'ManaRegeneration',42}}
local fm=rare('Sacred Focus',nil,focus)
table.insert(focus,{'FocusMoreSpellDamage',55})
local fs=rare('Sacred Focus',nil,focus)
local shield=rare('Vaal Crest Shield','Grants Skill: Raise Shield',{{'IncreasedLife',42},{'LocalBaseArmourAndEnergyShield',48},{'LocalArmourAndEnergyShield',48},{'LocalIncreasedBlockPercentage',45}})
local great=rare('Greatsword','25% increased Melee Strike Range with this weapon',{{'LocalPhysicalDamagePercent',53},{'LocalPhysicalDamage',49},{'LocalIncreasedAttackSpeed',44}})
local pool={focus=fm,focusSpell=fs,shield=shield,sceptre=sceptre,curse=sceptre,crown=thread,thread=thread}
local modes={'budget18','better18'}
local armours=json.decode([==[[{"price":"1 Б","raw":"Rarity: RARE\nApocalypse Jack\nArcane Raiment\nItem Level: 74\nQuality: 20\nSockets: S S\nRune: Greater Iron Rune\nRune: Greater Iron Rune\nLevelReq: 67\nImplicits: 1\n+1 to maximum number of Elemental Infusions\n25% increased Energy Shield\n+24 to maximum Life\n+44 to Spirit\n+35% to Fire Resistance\n+21% to Lightning Resistance\n+22% to Chaos Resistance\n+21 to maximum Energy Shield\n38% increased Energy Shield","es":380},{"price":"2 Б","raw":"Rarity: RARE\nMiracle Coat\nVile Robe\nItem Level: 79\nQuality: 0\nSockets: S S\nRune: Greater Iron Rune\nRune: Greater Iron Rune\nLevelReq: 65\nImplicits: 0\n+32% to Lightning Resistance\n30 to 47 Physical Thorns damage\n+26 to maximum Energy Shield\n42% increased Energy Shield\n+38% to Fire Resistance\n+52 to Spirit\n+17% to Chaos Resistance","es":351},{"price":"2 Б","raw":"Rarity: RARE\nArmageddon Mantle\nArcane Raiment\nItem Level: 68\nQuality: 12\nSockets: S S\nRune: Greater Desert Rune\nRune: Greater Desert Rune\nLevelReq: 67\nImplicits: 1\n+1 to maximum number of Elemental Infusions\n+123 to maximum Life\n+51 to Spirit\n+24% to Lightning Resistance\n+22% to Chaos Resistance\n51% reduced Poison Duration on you\n+76 to maximum Energy Shield","es":240}]]==])
pool.tradeAura=thread:gsub('10%% increased Spell','12%% increased Spell');pool.strongAura=pool.tradeAura;pool.budget18=pool.tradeAura;pool.better18=pool.tradeAura;pool.lowAura=thread:gsub('10%% increased Spell','8%% increased Spell')
pool.crownFocus=fs
local specs=json.decode(read('/lab/lab/results/v1.4/gear/summary.json'))
local originals={}
for _,x in ipairs(specs) do originals[x.buildId]=x end
for _,id in ipairs({'MM-01B','MM-07B'}) do if include(id) then
 local dag=dagger(id);local main=dag and 'Shadow Assault' or 'Charged Slash'
 for _,tag in ipairs(modes) do if not(dag and tag=='great') then
  local ok,err=xpcall(function()
   local dir='/lab/lab/results/v1.4/gear/'..(tag=='strongAura' and 'upgrade/' or 'entry/')
   for _,r in ipairs(json.decode(read(dir..'summary.json'))) do if r.buildId==id then originals[id]=r end end
   local xml=read(dir..id..'-90.xml')
   if tag~='pair' then
    xml=xml:gsub('(Field Ring 1.-)44%% increased Mana Regeneration Rate','%1+33%% to Lightning Resistance',1)
    xml=xml:gsub('(Field Boots.-)(%s+<ModRange)', '%1\n+33%% to Cold Resistance%2',1)
    xml=xml:gsub('(Field Amulet.-)%+26 to Strength','%1+33%% to Fire Resistance',1)
   end
   newBuild();loadBuildFromXML(xml,id);frame()
   if tag~='pair' then give('Helmet',crown) end
   if tag~='pair' and tag~='crownPair' then
    build.itemsTab.slots['Weapon 2']:SetSelItemId(0);frame()
    if tag=='great' then give('Weapon 1',great)
    elseif tag~='single' then give('Weapon 2',pool[tag]) end
    if tag=='crown' then give('Helmet',crown) end
   end
   local curse
   if true then
    local chest=armours[tag=='better18' and 2 or (dag and 3 or 1)]
    local raw=chest.raw
    give('Body Armour',raw)
    if requirements(main).slots.used>=9 then
     if activeGroup('Jagged Edge') then deactivate('Jagged Edge') elseif not dag then deactivate('Herald of Thunder') end
    end
    curse=makeCurse('Blasphemy',dag and 'Despair' or 'Enfeeble',dag and {} or {'Heightened Curse'},20)
   end
   assert(curse.isAura and curse.compatible,'unsupported aura')
   local m=select(main);local req=requirements(main)
   local src=originals[id]
   -- Non-triggered utility gems, rates and their levels remain unchanged. Preserve their fixed mana cost.
   local full=(dag and resourceDagger or resourceSword)(build,select,group,id);m=select(main)
   local utility=m.netNoLeech-full.netAfterUtility
   local net=m.netNoLeech-utility
   local res={netAfterUtility=net,valid=net>=20}
   if tag=='pair' then assert(math.abs(m.TotalDPS-src.dps)<.1,'wrong control '..m.TotalDPS..' vs '..src.dps) end
   local row={passed=full.valid,combined=m.CombinedDPS,weapon=m.Speed,reqS=m.ReqStr,str=m.Str,id=id,tag=tag,dps=m.TotalDPS,es=m.EnergyShield,life=m.Life,mana=m.Mana,phys=m.PhysicalMaximumHitTaken,block=m.BlockChance,hit=m.HitChance,crit=m.CritChance,spirit=m.Spirit,free=m.SpiritUnreserved,net=res.netAfterUtility,resok=res.valid,slots=req.slots.used,req=req.ok,issues=req.problems,rr={m.FireResist,m.ColdResist,m.LightningResist,m.ChaosResist}}
   row.hasMalice=activeGroup('Malice')~=nil
   row.elem=math.min(m.FireMaximumHitTaken,m.LightningMaximumHitTaken,m.ColdMaximumHitTaken)
   row.secondary=select(dag and "Blade of Night" or "Blade Conduit").TotalDPS
   if dag then row.dash=(function() local ok,d=pcall(select,'Shadow Assault',2,1);return ok and d.TotalDPS or nil end)() end
   m=select(main)
   local ratio=math.min(unpack(row.rr))
   if tag=='curse' or tag=='sceptre' then
    for _,n in ipairs({1,5,10}) do setConfig({conditionEnemyCriticalWeakness=true,enemyCriticalWeaknessStacks=n});row['crit'..n]=snap().TotalDPS end
    setConfig({conditionEnemyCriticalWeakness=false,enemyCriticalWeaknessStacks=0});m=select(main)
   end
   if tag~='pair' and tag~='single' and tag~='thread' and tag~='focusSpell' and full.valid and ratio>=75 and req.ok and res.valid and row.free>=0 then
    local name=id..'-'..tag
    local filename=name..'.xml'
    build.notesTab.controls.edit:SetText('Корона глаз · '..id..' · 90. Сопротивления перераспределены на сапоги, нагрудник и амулет. Умения уровня 18. Нагрудник с торгов. Кольцо с сопротивлением молнии вместо регенерации маны. У мечей защита указана вне радиуса проклятия. Для фокуса пропадает вклад второй руки.')
    write('/out/'..filename,assert(build:SaveDB(filename)))
    auditManifest(name,filename,main,m)
   end
   rows[#rows+1]=row;print('CASE',id,tag,math.floor(row.dps),row.es,row.block,row.free,row.net,row.slots,row.req,row.crit10)
  end,debug.traceback)
  if not ok then errors[#errors+1]={id=id,tag=tag,msg=err};print('ERR',id,tag,err) end
 io.stdout:flush()
 write('/out/part.json',json.encode({rows=rows,errors=errors}))
 end end
 write('/out/results.json',json.encode({rows=rows,mods=seen,focus=fm,spell=fs,shield=shield,great=great,errors=errors}))
 write('/out/audit-inputs.json',json.encode(audits))
end end
]====],'solo14'))()
