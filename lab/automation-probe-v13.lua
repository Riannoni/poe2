-- Pinned native feasibility probe. No baseline file is changed.
local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..read('/lab/lab/automation-probe-v13-body.lua'),'automation-probe-v13'))()
