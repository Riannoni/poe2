local function src(p)local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
assert(loadstring(src("/lab/lab/common-v06.lua").."\n"..src("/lab/lab/melee-adapt-v09-helpers.lua").."\n"..src("/lab/lab/melee-payoff-v09-body.lua")))()
