-- Explicit, in-memory correction for PoB-PoE2 v0.26.0 only.
-- Does not modify the pinned checkout, XML, passive tree, or enemy config.
-- Source: https://www.pathofexile.com/forum/view-thread/3826682
-- Current data: https://poe2db.tw/us/Enfeeble
-- Usage: local restore, proof = patch.apply(data, pinnedCommit)
-- Then rebuild the skill/calculation; run restore() and rebuild for control.
local M = {
  id = 'poe2-v026-enfeeble-all-targets-v1',
  pinnedCommit = '3d6df1a6600976d50131baa5698e606f31e51db5',
}
local baseStat = 'base_skill_buff_damage_+%_final_to_apply'
local uniqueStat = 'base_skill_buff_damage_+%_final_vs_unique_to_apply'

local function clone(value, seen)
  if type(value) ~= 'table' then return value end
  seen = seen or {}
  if seen[value] then return seen[value] end
  local result = {}; seen[value] = result
  for key, entry in pairs(value) do result[clone(key, seen)] = clone(entry, seen) end
  return result
end

function M.apply(sourceData, engineCommit)
  assert(engineCommit == M.pinnedCommit, 'Enfeeble correction: wrong engine commit')
  local skill = assert(sourceData.skills.EnfeeblePlayer, 'EnfeeblePlayer missing')
  local set = assert(skill.statSets[1], 'Enfeeble stat set missing')
  local baseIndex
  for index, stat in ipairs(set.stats) do
    assert(stat ~= uniqueStat, 'Unique-specific Enfeeble stat has returned; correction needs review')
    if stat == baseStat then baseIndex = index end
  end
  assert(baseIndex, 'Enfeeble base damage stat missing')
  assert(set.levels[20][baseIndex] == -29, 'Unexpected level-20 Enfeeble magnitude')
  local original = assert(set.statMap[baseStat], 'Enfeeble base stat map missing')
  assert(#original == 1, 'Enfeeble base stat map changed')
  local sourceMod = original[1]
  assert(sourceMod.name == 'Damage' and sourceMod.type == 'MORE', 'Unexpected Enfeeble modifier')
  local conditionIndex, curseTag, conditionCount = nil, false, 0
  for index, tag in ipairs(sourceMod) do
    if tag.type == 'GlobalEffect' and tag.effectType == 'Curse' then curseTag = true end
    if tag.type == 'Condition' then
      conditionCount = conditionCount + 1
      assert(tag.var == 'Unique' and tag.neg == true, 'Unexpected Enfeeble condition')
      conditionIndex = index
    end
  end
  assert(curseTag and conditionIndex and conditionCount == 1,
    'Expected legacy non-Unique condition absent; refusing a second/unknown correction')
  local corrected = clone(original)
  table.remove(corrected[1], conditionIndex)
  set.statMap[baseStat] = corrected
  local restored = false
  local function restore()
    if restored then return end
    assert(set.statMap[baseStat] == corrected, 'Enfeeble mapping changed during correction scope')
    set.statMap[baseStat] = original
    restored = true
  end
  return restore, {
    patchId = M.id,
    engineCommit = engineCommit,
    status = 'corrected-model-not-stock-native',
    scope = 'EnfeeblePlayer base Damage MORE mapping only',
    removedCondition = 'Unique neg=true',
    preserved = 'GlobalEffect Curse; native levels, costs, reservation, limits, curse magnitude, Unique penalty and rounding',
    level20BaseLessDamage = 29,
    note = 'Requires an applied Enfeeble. No unconditional enemy damage modifier is added.',
  }
end

return M
