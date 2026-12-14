local function readSource(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
assert(loadstring(readSource("/lab/lab/witch-v05-common.lua").."\n"..readSource("/lab/lab/witch-baseline-v05-body.lua")))()
