-- Exactly one paid CoC+Despair case on the level100 Lich dagger baseline.
local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
local source=read('/lab/lab/automation-transfer-v13-body.lua')
local helpers=assert(source:match('^(.-)\nfor _,id in ipairs%(builds%) do'),'shared helper boundary changed')
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..helpers..'\n'..read('/lab/lab/coc-despair-v13-body.lua'),'coc-despair-v13'))()
