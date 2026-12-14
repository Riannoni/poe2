-- Immutable v1.1 controls and bounded native sword equipment experiments.
local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..read('/lab/lab/ideal-swords-v12-helpers.lua')..'\n'..read('/lab/lab/ideal-swords-v12-body.lua')))()
