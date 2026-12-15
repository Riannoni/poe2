-- PoB-PoE2 v0.26.0 (3d6df1a6600976d50131baa5698e606f31e51db5)
-- Run from src with this folder mounted as /out. Reads the final, audited XML.
-- Diagnostic only. Apply one extra source filter to CoC in memory, then undo.
-- Never turns an ineligible hit into an eligible one. Does not change the XML.
local json = require("dkjson")
dofile("HeadlessWrapper.lua")
local calcs = require("Modules.CalcBase")
local conf
for i = 1, 100 do
    local name, value = debug.getupvalue(calcs.triggers, i)
    if not name then break end
    if name == "metaGemConfigs" then conf = value.SupportMetaCastOnCritPlayer end
end
assert(conf and conf.onCrit and not conf.sourceCond, "check pinned config")
local source = assert(io.open("/out/MM-01B-ideal100-coc.xml", "rb"))
local xml = source:read("*a")
source:close()
local function run(filter)
    conf.sourceCond = filter
    newBuild()
    loadBuildFromXML(xml, "CoC source sensitivity")
    build.buildFlag = true
    runCallback("OnFrame")
    for gi, g in ipairs(build.skillsTab.socketGroupList) do
        if g.enabled ~= false and g.gemList[1] and g.gemList[1].nameSpec == "Cast on Critical" then
            for index, a in ipairs(g.displaySkillList or {}) do
                if a.activeEffect.grantedEffect.name == "Despair" then
                    build.mainSocketGroup = gi
                    g.mainActiveSkill = index
                    build.buildFlag = true
                    runCallback("OnFrame")
                    local skill = build.calcsTab.mainEnv.player.mainSkill
                    local output = build.calcsTab.mainOutput
                    local row = {source = skill.infoMessage}
                    assert(skill.triggeredBy.grantedEffect.id == "SupportMetaCastOnCritPlayer")
                    for _, key in ipairs({"SkillTriggerRate", "MaxEnergy", "EnergyPerSecond", "ManaCost", "ManaPerSecondCost", "Duration"}) do
                        row[key] = output[key]
                    end
                    print("COC_SOURCE",json.encode(row))
                    return row
                end
            end
        end
    end
    error("CoC setup missing")
end
local result = {scope="diagnostic-only",engineCommit="3d6df1a6600976d50131baa5698e606f31e51db5"}
result.stock = run(nil)
result.directOnly = run(function(skill) return skill.activeEffect.grantedEffect.id == "ShadowAssaultPlayer" end)
result.restored = run(nil)
assert(result.stock.source:find("Shade Dash",1,true))
assert(math.abs(result.stock.SkillTriggerRate - 0.310979088) < 1e-8)
for k, v in pairs(result.stock) do assert(result.restored[k] == v, k) end
local out = assert(io.open("/out/coc-source-control.json", "wb"))
out:write(json.encode(result, {indent=true}), "\n")
out:close()

