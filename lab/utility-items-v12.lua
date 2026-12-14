-- Native postprocessor helper. The caller supplies decoded utility-items-v12.json.
-- Does not modify engine, buffs, weapons, attributes, or resistance assumptions.
return function(build,doc)
 local function refresh() build.buildFlag=true;runCallback('OnFrame') end
 refresh()
 local limit=assert(build.calcsTab.mainOutput.CharmLimit,'native CharmLimit unavailable')
 local result={items={},skipped={},charmLimit=limit,activeEffectsCredited=false}
 for _,fixture in ipairs(assert(doc.standard)) do
  local n=tonumber(fixture.slot:match('^Charm (%d+)$'))
  if n and n>limit then
   result.skipped[#result.skipped+1]={slot=fixture.slot,reason='belt charm limit',base=fixture.base}
  else
   local item=new('Item'):Item(fixture.raw)
   assert(item.base and item.base.name==fixture.base,'utility base parse failed')
   for _,proof in ipairs(fixture.affixes) do
    local mod=assert(data.itemMods[item.base.type][proof.id],'utility affix missing')
    local weight=0
    for i,k in ipairs(mod.weightKey or {}) do if item.base.tags[k] then weight=mod.weightVal[i];break end end
    assert(weight>0 and mod.level<=item.itemLevel,'utility affix illegal on base/item level')
   end
   item:BuildAndParseRaw()
   assert(build.itemsTab:IsItemValidForSlot(item,fixture.slot),'wrong utility slot')
   build.itemsTab:AddItem(item,true)
   local slot=assert(build.itemsTab.slots[fixture.slot]);slot:SetSelItemId(item.id)
   slot.active=false
   build.itemsTab.activeItemSet[fixture.slot].active=false
   if slot.controls.activate then slot.controls.activate.state=false end
   if item.base.type=='Charm' then assert(n<=limit,'equipped too many charms') end
   result.items[#result.items+1]={slot=fixture.slot,id=item.id,base=fixture.base,active=false,raw=item:BuildRaw(),affixes=fixture.affixes,note=fixture.note}
  end
 end
 refresh()
 for _,r in ipairs(result.items) do assert(build.itemsTab.slots[r.slot].active==false,'utility accidentally active') end
 return result
end
