local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
local source=read('/lab/lab/automation-transfer-v13-body.lua')
local helpers=assert(source:match('^(.-)\nfor _,id in ipairs%(builds%) do'),'shared helper boundary changed')
local body=[[
local original=json.decode(read('/out/enfeeble-experiment-v13.json'))
local restore,proof=dofile('/lab/lab/patches/enfeeble-v026-opt-in.lua').apply(data,'3d6df1a6600976d50131baa5698e606f31e51db5')
local results={}
for _,rec in ipairs(original.results) do
 loadBuildFromXML(read('/out/'..rec.file),rec.id..' aura on');frame();select('Charged Slash')
 local on=rawMetrics();on.enemyDamageMore=build.calcsTab.mainEnv.enemy.modDB:More(nil,'Damage')
 deactivate('Blasphemy');select('Charged Slash')
 local off=rawMetrics();off.enemyDamageMore=build.calcsTab.mainEnv.enemy.modDB:More(nil,'Damage')
 assert(math.abs(on.enemyDamageMore/off.enemyDamageMore-.91)<1e-8,'incorrect Enfeeble on/off multiplier')
 assert(off.PhysicalMaximumHitTaken==rec.stockSameGear.PhysicalMaximumHitTaken,'disabled curse differs from stock same-gear')
 assert(on.PhysicalMaximumHitTaken==rec.corrected.PhysicalMaximumHitTaken,'corrected on metrics changed')
 results[#results+1]={id=rec.id,on=on,off=off,enemyDamageMultiplierRatio=on.enemyDamageMore/off.enemyDamageMore,
  sameGearStockMaxHitMatchesOff=true,status='pass'}
 print('ENFEEBLE_OFF_CONTROL',rec.id,on.enemyDamageMore,off.enemyDamageMore,on.PhysicalMaximumHitTaken,off.PhysicalMaximumHitTaken)
end
restore()
write('/out/enfeeble-off-control-v13.json',json.encode({model='corrected-enfeeble-opt-in',proof=proof,results=results,status='pass'},{indent=true})..'\n')
]]
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..helpers..'\n'..body,'enfeeble-off-control-v13'))()
