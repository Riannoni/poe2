local json=require('dkjson');dofile('HeadlessWrapper.lua')
local function read(p)local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
local function write(p,s)local f=assert(io.open(p,'w'));f:write(s);f:close() end
local neighbors={}
for _,id in ipairs({'MM-07B','MM-03B'}) do
 newBuild();loadBuildFromXML(read('/out/input/'..id..'-start.xml'));build.buildFlag=true;runCallback('OnFrame')
 local rows={}
 for key,n in pairs(build.spec.nodes) do
  if not n.alloc and not n.ascendancyName and n.path and #n.path<=4 then
   local path={};for _,p in ipairs(n.path) do path[#path+1]=p.id end
   rows[#rows+1]={id=key,name=n.dn or n.name,stats=n.sd,path=path}
  end
 end
 table.sort(rows,function(a,b)return #a.path<#b.path or #a.path==#b.path and a.id<b.id end)
 neighbors[build.spec.curClassName]=rows
end
write('/out/early-neighborhoods.json',json.encode(neighbors,{indent=true})..'\n')
local edges,seen={},{}
for id,n in pairs(build.spec.tree.nodes) do
 for _,other in ipairs(n.linkedId or {}) do
  local a,b=tonumber(id),tonumber(other);if a>b then a,b=b,a end
  local key=a..':'..b
  if not seen[key] then seen[key]=true;edges[#edges+1]={a,b} end
 end
end
table.sort(edges,function(a,b)return a[1]<b[1] or a[1]==b[1] and a[2]<b[2] end)
write('/out/tree-edges.json',json.encode({treeVersion='1_0',engineCommit='3d6df1a6600976d50131baa5698e606f31e51db5',source='Pinned native PassiveTree.nodes[].linkedId',edges=edges})..'\n')
print('TREE_DATA',#edges)
