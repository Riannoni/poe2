-- Final, bounded base substitution. Uses native item/gem/passive APIs and
-- restores unsuccessful changes. Call after real quest rewards/extra points:
--   proof = helper(build, select, group, id)
-- Lich: Solar base only. Phantom: Solar, at most node722 INT->DEX, Jagged Edge
-- alongside the already enabled Convalescence/Rift, then Vitality I if legal.
return function(build,selectSkill,lookupGroup,id)
 assert(id=='MM-01B' or id=='MM-02A','Solar helper received another build')
 local function refresh() build.buildFlag=true;runCallback('OnFrame') end
 local function main() return selectSkill('Shadow Assault',1,1) end
 local slot=assert(build.itemsTab.slots.Amulet)
 local oldId=slot.selItemId
 local old=assert(build.itemsTab.items[oldId])
 local before=main()
 local proof={id=id,source='https://poe2db.tw/us/Solar_Amulet',before=before,
  originalRaw=old:BuildRaw(),applied=false,skillChanges={},fallbacks={}}
 local savedGroups={}
 local switchedNode
 local function remember(name,g)
  if not savedGroups[name] then savedGroups[name]={g=g,list=g.gemList,enabled=g.enabled} end
 end
 local function restoreGroups()
  for _,s in pairs(savedGroups) do
   s.g.gemList=s.list;s.g.enabled=s.enabled;build.skillsTab:ProcessSocketGroup(s.g)
  end
  refresh()
 end
 local function rollback()
  restoreGroups()
  if switchedNode then
   build.spec:SwitchAttributeNode(switchedNode.id,switchedNode.originalIndex)
   build.spec:BuildAllDependsAndPaths()
  end
  slot:SetSelItemId(oldId);refresh();main()
 end
 local function lines(t)
  local r={};for _,x in ipairs(t or {}) do r[#r+1]=x.line end
  return table.concat(r,'\n')
 end
 local function constraints()
  local m=main();local reasons={}
  for _,s in ipairs({'Str','Dex','Int'}) do
   if not m[s] or m[s]<(m['Req'..s] or 0) then reasons[#reasons+1]='aggregate '..s end
  end
  if (m.HitChance or 0)<99 then reasons[#reasons+1]='hit chance below99' end
  if (m.SpiritUnreserved or -1)<0 then reasons[#reasons+1]='negative Spirit' end
  for _,g in ipairs(build.skillsTab.socketGroupList or {}) do if g.enabled~=false then
   local nSupport=0;local families={}
   for _,gem in ipairs(g.gemList or {}) do if gem.enabled~=false then
    if gem.gemData and gem.gemData.gemType=='Support' then
     nSupport=nSupport+1
     local family=gem.gemData.gemFamily
     if family and families[family] then reasons[#reasons+1]='duplicate support family '..family end
     if family then families[family]=true end
     if gem.gemData.Tier==0 then reasons[#reasons+1]='unavailable support '..gem.nameSpec end
    end
    if not (gem.fromItem or gem.fromTree or gem.fromNode or g.source) then
     if not gem.reqLevel or gem.reqLevel>build.characterLevel then reasons[#reasons+1]='gem level '..gem.nameSpec end
     for _,s in ipairs({'Str','Dex','Int'}) do if (gem['req'..s] or 0)>(m[s] or 0) then reasons[#reasons+1]='gem '..s..' '..gem.nameSpec end end
    end
   end end
   if nSupport>5 then reasons[#reasons+1]='more than5 supports' end
  end end
  for _,item in pairs(build.calcsTab.mainEnv.player.itemList or {}) do
   if item and item.requirements and (item.requirements.level or 0)>build.characterLevel then reasons[#reasons+1]='item level '..(item.name or '?') end
  end
  build.skillsTab:UpdateGlobalGemCountAssignments()
  local slots={used=GlobalGemAssignments.GemGroupCount,limit=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'SkillSlots')}
  if slots.used>slots.limit then reasons[#reasons+1]='skill slot limit' end
  return {ok=#reasons==0,reasons=reasons,metrics=m,skillSlots=slots}
 end
 local function supported(g,name)
  for _,a in ipairs(g.displaySkillList or {}) do for _,e in ipairs(a.effectList or {}) do
   if e.grantedEffect.support and e.grantedEffect.name==name then return true end
  end end
  return false
 end
 local function gem(name,level,quality)
  return {nameSpec=name,level=level,quality=quality or 0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true}
 end
 local ok,err=xpcall(function()
  assert(old.rarity=='RARE' and old.base.name=='Jade Amulet','expected ordinary Jade Amulet')
  assert(#old.implicitModLines==1 and old.implicitModLines[1].line:find('to Dexterity',1,true),'unexpected Jade implicit')
  local raw,n=proof.originalRaw:gsub('\nJade Amulet\n','\nSolar Amulet\n',1)
  assert(n==1,'Jade base header not found exactly once')
  -- The new base has its own real level requirement. Do not retain a forced
  -- LevelReq from the old Jade base when resolving the native Solar item.
  raw=raw:gsub('\nLevelReq: [^\n]+','')
  local item=new('Item'):Item(raw)
  assert(item.base and item.base.name=='Solar Amulet','Solar base parse failed')
  item.implicitModLines={{line='+15 to Spirit'}}
  item:BuildAndParseRaw()
  assert(lines(old.explicitModLines)==lines(item.explicitModLines),'ordinary affixes changed')
  assert(lines(old.enchantModLines)==lines(item.enchantModLines),'anoint changed')
  assert(old.catalyst==item.catalyst and old.catalystQuality==item.catalystQuality,'catalyst changed')
  assert(build.itemsTab:IsItemValidForSlot(item,'Amulet'),'Solar invalid in Amulet slot')
  build.itemsTab:AddItem(item,true);slot:SetSelItemId(item.id);refresh()
  proof.newRaw=item:BuildRaw();proof.affixesPreserved=true;proof.anointPreserved=true;proof.catalystPreserved=true
  local m=main()
  if id=='MM-02A' and m.Dex<(m.ReqDex or 0) then
   local nodeId=722;local node=assert(build.spec.nodes[nodeId])
   assert(node.alloc and node.isAttribute and node.dn=='Intelligence','specified travel node722 is not allocated INT')
   local intIndex=build.spec:GetAttributeIndexForNodeId(nodeId,'Intelligence')
   local dexIndex=build.spec:GetAttributeIndexForNodeId(nodeId,'Dexterity')
   assert(intIndex>0 and dexIndex>0,'attribute options missing')
   local p1,p2=build.spec:CountAllocNodes()
   switchedNode={id=nodeId,originalIndex=intIndex}
   build.spec:SwitchAttributeNode(nodeId,dexIndex);build.spec:BuildAllDependsAndPaths();refresh()
   local q1,q2=build.spec:CountAllocNodes()
   assert(p1==q1 and p2==q2,'attribute selection changed point budget')
   local changed=main();assert(changed.Dex>m.Dex and changed.Int<m.Int,'attribute switch not applied')
   proof.attributeChange={id=nodeId,from='Intelligence',to='Dexterity',before=m,after=changed}
  end
  local baseGate=constraints();proof.baseGate=baseGate
  if not baseGate.ok then error('Solar base gate: '..table.concat(baseGate.reasons,', ')) end
  proof.applied=true
  if id=='MM-02A' then
   local _,conval=lookupGroup('Convalescence');local _,rift=lookupGroup('Temporal Rift')
   assert(conval and conval.enabled~=false and rift and rift.enabled~=false,'Phantom package requires existing Convalescence and Rift')
   -- Temporarily remove Vitality I wherever the caller installed it. Jagged
   -- has priority; Vitality is attempted again only after the actual budget.
   for _,g in ipairs(build.skillsTab.socketGroupList or {}) do if g.enabled~=false then
    local remove=false;for _,x in ipairs(g.gemList or {}) do if x.nameSpec=='Vitality I' then remove=true end end
    if remove then
     remember(g.gemList[1].nameSpec,g);local list={}
     for _,x in ipairs(g.gemList) do if x.nameSpec~='Vitality I' then list[#list+1]=x end end
     g.gemList=list;build.skillsTab:ProcessSocketGroup(g)
    end
   end end
   local _,j=lookupGroup('Jagged Edge');assert(j,'expected retained Jagged Edge group')
   remember('Jagged Edge',j);j.enabled=true
   j.gemList={gem('Jagged Edge',20,20),gem('Prolonged Duration II',1,0)}
   build.skillsTab:ProcessSocketGroup(j);refresh()
   assert(supported(j,'Prolonged Duration II'),'Jagged duration support did not apply')
   local jaggedGate=constraints();proof.jagged={applied=jaggedGate.ok,gate=jaggedGate}
   if not jaggedGate.ok then
    restoreGroups();proof.fallbacks[#proof.fallbacks+1]='Jagged package rejected; original skill configuration restored'
   else
    proof.skillChanges[#proof.skillChanges+1]='Enabled Jagged Edge with Prolonged Duration II; retained Convalescence and Temporal Rift'
    local _,g=lookupGroup('Grim Bargain');assert(g and g.enabled~=false,'active Grim Bargain missing')
    remember('Grim Bargain',g)
    local beforeVitality=g.gemList;local list={};for _,x in ipairs(beforeVitality) do list[#list+1]=x end
    list[#list+1]=gem('Vitality I',1,0);g.gemList=list
    build.skillsTab:ProcessSocketGroup(g);refresh()
    local vitalityGate=constraints();local didApply=supported(g,'Vitality I')
    proof.vitality={applied=didApply and vitalityGate.ok,gate=vitalityGate}
    if not proof.vitality.applied then
     g.gemList=beforeVitality;build.skillsTab:ProcessSocketGroup(g);refresh()
     proof.fallbacks[#proof.fallbacks+1]='Vitality I omitted: support, Spirit or requirement gate'
    else proof.skillChanges[#proof.skillChanges+1]='Added Vitality I to Grim Bargain within actual remaining Spirit' end
   end
  end
  proof.finalGate=constraints()
  assert(proof.finalGate.ok,'final Solar package failed '..table.concat(proof.finalGate.reasons,', '))
  proof.after=main()
 end,debug.traceback)
 if not ok then
  rollback();proof.applied=false;proof.error=tostring(err);proof.afterRollback=main()
 end
 return proof
end
