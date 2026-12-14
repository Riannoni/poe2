local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..read('/lab/lab/ideal-daggers-v12-premium-body.lua')))()
