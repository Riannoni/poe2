local function slurp(p) local f=assert(io.open(p));local s=f:read('*a');f:close();return s end
-- Reuse only the lexical definitions, not the earlier experiment loop.
local premium=slurp('/lab/lab/ideal-daggers-v12-premium-body.lua')
local marker="for _,id in ipairs({'MM-01B','MM-02A'}) do if include(id) then"
local at=assert(premium:find(marker,1,true),'premium definition boundary missing')
assert(loadstring(slurp('/lab/lab/common-v06.lua')..'\n'..premium:sub(1,at-1)..'\n'..slurp('/lab/lab/ideal-daggers-v12-final-body.lua')))()
