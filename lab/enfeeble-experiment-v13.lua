-- Three explicit corrected-model sword experiments; never part of stock-native rankings.
local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
local source=read('/lab/lab/automation-transfer-v13-body.lua')
local helpers=assert(source:match('^(.-)\nfor _,id in ipairs%(builds%) do'),'shared helper boundary changed')
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..helpers..'\n'..read('/lab/lab/enfeeble-experiment-v13-body.lua'),'enfeeble-experiment-v13'))()
