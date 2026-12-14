local result={results={},errors={}}
local function eff(m)return (m.TotalDPS or 0)*math.min(.8,((m.ManaUnreserved or 0)/60+math.max(0,m.ManaRegenRecovery or 0))/math.max(1,m.ManaPerSecondCost or 0)) end
local function adjust()
 for _=1,30 do
  local m=select('Charged Slash');local target,donor,surplus
  for _,a in ipairs({{'Strength','Str','ReqStr'},{'Dexterity','Dex','ReqDex'},{'Intelligence','Int','ReqInt'}}) do
   local delta=m[a[2]]-(m[a[3]] or 0)
   if delta<0 and (not target or delta<target.delta) then target={a=a,delta=delta} end
   if delta>=5 and (not surplus or delta>surplus) then donor=a;surplus=delta end
  end
  if not target then return true end
  if not donor then return false end
  local choice
  for id,n in pairs(build.spec.allocNodes) do if n.isAttribute and (n.dn==donor[1] or n.name==donor[1]) then choice=id;break end end
  if not choice then return false end
  build.spec:SwitchAttributeNode(choice,assert(build.spec:GetAttributeIndexForNodeId(choice,target.a[1])))
  build.spec:BuildAllDependsAndPaths();frame()
 end
 return false
end
for _,id in ipairs({'MM-07B','MM-03B','MM-06B'}) do
 local ok,row=xpcall(function()
  newBuild();loadBuildFromXML(read('/out/input/'..id..'-A1.xml'));frame();local before=select('Charged Slash')
  for _,node in ipairs({57710,39037,1826}) do assert(build.spec.nodes[node].alloc);build.spec:DeallocNode(build.spec.nodes[node]);build.spec:BuildAllDependsAndPaths() end
  for _,node in ipairs({2254,13769,59636}) do build.spec:AllocNode(build.spec.nodes[node]);assert(build.spec.nodes[node].alloc);build.spec:BuildAllDependsAndPaths() end
  if count().ordinary==17 then build.spec:AllocNode(build.spec.nodes[3242]);build.spec:BuildAllDependsAndPaths() end
  frame();local attrs=adjust();local after=select('Charged Slash');local c=count()
  local accepted=attrs and valid(after) and c.ordinary==18 and c.asc==0 and eff(after)>=eff(before)*.99999 and after.PhysicalMaximumHitTaken>before.PhysicalMaximumHitTaken and after.ManaRegenRecovery>before.ManaRegenRecovery*1.2
  local nodes={};for nid,n in pairs(build.spec.allocNodes) do nodes[#nodes+1]={id=nid,name=n.dn or n.name,x=n.x,y=n.y,stats=n.sd,type=n.type,ascendancy=n.ascendancyName} end
  table.sort(nodes,function(a,b)return a.id<b.id end)
  local a=actions();select('Charged Slash')
  if accepted then write('/out/'..id..'-A1-early-candidate.xml',assert(build:SaveDB(id..' A1 nearby mana route'))) end
  return {id=id,stage='A1',accepted=accepted,before=before,metrics=after,effectiveBefore=eff(before),effectiveAfter=eff(after),ordinaryPoints=c.ordinary,refunded={57710,39037,1826},allocated=id=='MM-07B' and {2254,13769,59636,3242} or {2254,13769,59636},tree=nodes,actions=a,reason='Replace three forward-travel attribute nodes with Pure Energy, Mana Regeneration and Open Mind after the nearby attack/skill-speed cluster. Same 18 ordinary points, native requirements checked. A2 bridge is explicit.'}
 end,debug.traceback)
 if ok then result.results[#result.results+1]=row;print('EARLY',id,row.accepted,row.effectiveBefore,row.effectiveAfter)
 else result.errors[#result.errors+1]={id=id,error=tostring(row)};print('EARLY_ERROR',id,tostring(row)) end
end
write('/out/early-route-comparison.json',json.encode(result,{indent=true})..'\n')
if #result.errors>0 then os.exit(1) end
