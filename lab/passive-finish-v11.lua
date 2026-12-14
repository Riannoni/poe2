-- Run in the pinned native PoB container, with /lab read-only and /out writable.
local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..read('/lab/lab/passive-finish-v11-body.lua')))()
