-- Independent validator; a narrowly scoped, explicit correction is installed
-- immediately after the pinned engine initializes and before any XML is loaded.
local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
local source=read('/lab/lab/reimport-audit-v11.lua')
local header='dofile("HeadlessWrapper.lua")'
local replacement=header..'\nlocal restoreEnfeeble, enfeebleProof = dofile("/lab/lab/patches/enfeeble-v026-opt-in.lua").apply(data,"3d6df1a6600976d50131baa5698e606f31e51db5")\n'
local pos=assert(source:find(header,1,true),'audit initialization boundary changed')
assert(not source:find(header,pos+#header,true),'ambiguous audit initialization')
source=source:sub(1,pos-1)..replacement..source:sub(pos+#header)
assert(loadstring(source,'enfeeble-independent-corrected-audit'))()
