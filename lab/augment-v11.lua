-- Keep the existing lab helpers in the same lexical scope as this experiment.
local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..read('/lab/lab/augment-v11-body.lua')))()
