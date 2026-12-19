-- Run via replay.sh. Reuses the same PoB helpers as the campaign benchmark.
local function source(path)
    local f = assert(io.open('/lab/lab/' .. path))
    local text = f:read('*a')
    f:close()
    return text
end

local pre = source('common-v06.lua')
local head = source('automation-transfer-v13-body.lua'):match('(.-)for _,id in ipairs%(builds%)')
assert(loadstring(pre .. head .. [=[
local A, B, S = 'Charged Slash', 'Blade Conduit', 'Skewer'
local out = assert(io.open('/out/blade.csv','w'))
out:write('level,branch,case,slots,limit,spirit,freeSpirit,rbLevel,rbMana,rbCooldown,rbDuration,rbShockChance,rbLightningMain,rbChaosMain,A_dps,A_mana,skewer_dps,skewer_mana,valid\n')
local function enable(name, flag)
    local _, g = group(name)
    assert(g, name)
    g.enabled = flag
    build.skillsTab:ProcessSocketGroup(g)
    frame()
end
local function link(name, list)
    local _, ok = setSupports(name, list)
    assert(ok, name .. ' rejected a support')
end
local function measure(branch, tag)
    local _, g = group(B)
    local b = select(B)
    local h = build.calcsTab.mainOutput.MainHand
    local light, chaos = h.LightningHitAverage or 0, h.ChaosHitAverage or 0
    local a = select(A)
    local s = branch == '06R' and select(S) or {}
    local req = requirements(B)
    local ok = valid(b) and req.ok
    local lvl = build.characterLevel
    if tag == 'overflow' then
        assert(not ok and req.slots.used == 10 and req.slots.limit == 9)
    else
        assert(ok, json.encode(req.problems))
    end
    if lvl >= 54 then assert(light == 0 and b.ShockChance == 0 and chaos > 0) end
    local row = {lvl,branch,tag,req.slots.used,req.slots.limit,b.Spirit,b.SpiritUnreserved,
        g.gemList[1].level,b.ManaCost,b.Cooldown,b.Duration,b.ShockChance,light,chaos,
        a.TotalDPS,a.ManaCost,s.TotalDPS or '',s.ManaCost or '',tostring(ok)}
    for k=1,19 do
        assert(row[k] ~= nil, 'missing field '..k)
        if type(row[k]) == 'number' then row[k] = tonumber(string.format('%.4f',row[k])) end
    end
    out:write(table.concat(row,',')..'\n')
    out:flush()
    print('OK',lvl,branch,tag)
end
for _,id in ipairs({'06R','06','31','45','53','54','60','65','66','75'}) do
    newBuild()
    loadBuildFromXML(read('/out/'..id..'.xml'),id)
    frame()
    local lvl = build.characterLevel
    local branch = id == '06' and '06' or '06R'
    if lvl == 90 then
        if id == '06' then enable(S,false) end
        enable(B,true)
        if id == '06R' then measure(branch,'overflow') end
        enable('Earthrend',false)
        measure(branch,'shock_supports')
        link(B,{'Efficiency II','Cooldown Recovery II','Prolonged Duration II'})
    else
        enable('Earthrend',false)
        local _, g = group(A)
        local attacks = {lvl >= 54 and 'Chaos Attunement' or 'Lightning Attunement',
            lvl >= 53 and 'Rapid Attacks II' or 'Rapid Attacks I'}
        if lvl >= 45 then table.insert(attacks,lvl >= 60 and 'Close Combat II' or 'Close Combat I') end
        if lvl == 75 then table.insert(attacks,'Rage III') end
        if lvl >= 54 then link(A,attacks) end
        addSkill(S,g.gemList[1].level)
        link(S,attacks)
        addSkill(B,lvl == 31 and 9 or 11)
        if lvl < 54 then
            local supports = {'Lightning Attunement','Elemental Armament II'}
            if lvl >= 45 then table.insert(supports,'Efficiency I') end
            link(B,supports)
        else
            link(B,{'Efficiency I','Cooldown Recovery II','Prolonged Duration II'})
        end
        if lvl >= 66 then
            measure(branch,'dances')
            enable('Wind Dancer',false)
            enable('Ghost Dance',false)
            addSkill('Blasphemy',16)
            local _, aura = group('Blasphemy')
            table.insert(aura.gemList,gem('Despair',16,0))
            build.skillsTab:ProcessSocketGroup(aura)
            frame()
        end
    end
    measure(branch,'guide')
end
out:close()
]=]))()
