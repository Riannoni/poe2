local inputs=assert(json.decode(read('/out/campaign-inputs.json')))
local report={engineCommit='3d6df1a6600976d50131baa5698e606f31e51db5',results={},errors={}}
local manifests={}
local neighborhoods={}
for _,rec in ipairs(inputs) do
 local ok,result=xpcall(function()
  newBuild();loadBuildFromXML(read(rec.path),rec.id..' '..rec.stage);frame()
  local metrics=select(rec.main)
  local _,ci=config()
  local expectedConfig={}
  for k,v in pairs(ci) do if type(v)=='boolean' or type(v)=='number' or type(v)=='string' then expectedConfig[k]=v end end
  expectedConfig.enemyIsBoss='Boss';expectedConfig.enemyLevel=rec.enemy;expectedConfig.enemyDistance=20;expectedConfig.resistancePenalty=rec.penalty
  local filename=rec.file
  local save=assert(build:SaveDB(rec.id..' campaign '..rec.stage..' revised'))
  write('/out/'..filename,save)
  local slots={}
  for _,g in ipairs(build.skillsTab.socketGroupList) do
   if g.enabled~=false and g.gemList[1] then
    local gems={};for _,gem in ipairs(g.gemList) do gems[#gems+1]={name=gem.nameSpec,level=gem.level,requirementLevel=gem.reqLevel} end
    slots[#slots+1]={source=g.source,gems=gems}
   end
  end
  local nodes={}
  for id,n in pairs(build.spec.allocNodes) do nodes[#nodes+1]={id=id,name=n.dn or n.name,x=n.x,y=n.y,stats=n.sd,type=n.type,ascendancy=n.ascendancyName} end
  table.sort(nodes,function(a,b)return a.id<b.id end)
  local ac=actions();select(rec.main)
  if rec.stage=='start' and rec.id~='MM-01B' and rec.id~='MM-02A' and not neighborhoods[build.spec.curClassName] then
   local nn={}
   for id,n in pairs(build.spec.nodes) do
    if not n.alloc and not n.ascendancyName and n.path and #n.path<=4 then local path={};for _,pn in ipairs(n.path) do path[#path+1]=pn.id end;nn[#nn+1]={id=id,name=n.dn or n.name,stats=n.sd,path=path} end
   end
   table.sort(nn,function(a,b)return #a.path<#b.path end);neighborhoods[build.spec.curClassName]=nn
  end
  local expected={level=rec.level,className=build.spec.curClassName,ascendClassName=build.spec.curAscendClassName,mainSkill=rec.main,points={ordinary=rec.points,ascendancy=rec.asc},config=expectedConfig,allowedCustomMods={},availability={gem=rec.gem,supportTier=rec.supportTier,supportSlots=rec.supportSlots,stage=rec.stage}}
  manifests[#manifests+1]={id=rec.id..'/'..rec.stage,path='/out/'..filename,expected=expected}
  return {id=rec.id,stage=rec.stage,level=rec.level,points=rec.points,ascendancy=rec.asc,main=rec.main,file=filename,changes=rec.changes,metrics=metrics,skills=slots,actions=ac,tree=nodes,sourceTreeOrder=rec.sourceTreeOrder,questAndPointScope='Inherited documented stage reward assumptions; pinned engine checks exact configured rewards. Not a live quest-completion verification.'}
 end,debug.traceback)
 if ok then report.results[#report.results+1]=result;print('CAMPAIGN_PREPARED',rec.id,rec.stage)
 else report.errors[#report.errors+1]={id=rec.id,stage=rec.stage,error=tostring(result)};print('CAMPAIGN_ERROR',rec.id,rec.stage,tostring(result)) end
end
write('/out/campaign-prepared.json',json.encode(report,{indent=true})..'\n')
write('/out/campaign-audit-inputs.json',json.encode(manifests,{indent=true})..'\n')
write('/out/early-neighborhoods.json',json.encode(neighborhoods,{indent=true})..'\n')
print('CAMPAIGN_PREPARE_DONE',#report.results,#report.errors)
if #report.errors>0 then os.exit(1) end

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
