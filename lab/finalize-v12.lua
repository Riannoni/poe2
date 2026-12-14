-- Read-only native evidence collector for the selected, independently audited
-- XMLs. Component rows are events/snapshots, never a sum called "full DPS".
local function slurp(p) local f=assert(io.open(p));local s=f:read('*a');f:close();return s end
assert(loadstring(slurp('/lab/lab/common-v06.lua')..'\n'..slurp('/lab/lab/finalize-v12-body.lua')))()
