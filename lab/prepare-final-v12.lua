-- Apply documented campaign choices and inactive utility items to a finite
-- selection. Every output is subsequently imported by the independent audit.
local function slurp(p) local f=assert(io.open(p));local s=f:read('*a');f:close();return s end
assert(loadstring(slurp('/lab/lab/common-v06.lua')..'\n'..slurp('/lab/lab/prepare-final-v12-body.lua')))()
