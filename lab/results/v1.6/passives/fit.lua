local function get(p) local f=assert(io.open(p));local s=f:read('*a');f:close();return s end
local run=get('/lab/lab/common-v06.lua')..'\n'..[==[
local rows={}
local printOriginal=print
print=function(s,...) if tostring(s):match("MM%-") then printOriginal(s,...) end end
local sword=dofile('/lab/lab/sword-resource-v12.lua')
local blade=dofile('/lab/lab/dagger-resource-v12.lua')
for _,r in ipairs(json.decode(read('/out/cases.json'))) do
 loadBuildFromXML(read('/out/'..r.file),r.id);frame();frame()
 local m=snap()
 local x={id=r.id,case=r.case,metrics=m,valid=valid(m),unholyMight=build.calcsTab.mainEnv.player.modDB:Flag(nil,'Condition:UnholyMight')}
 local spec=build.spec
 local removable,addable,sockets={},{},{}
 for id,node in pairs(spec.allocNodes) do
  if not node.isAttribute and not node.ascendancyName then
   local count=0; for _,l in ipairs(node.linked or {}) do if l.alloc then count=count+1 end end
   if count==1 then removable[#removable+1]={id=id,name=node.name,stats=node.stats,kind=node.type} end
  end
 end
 for id,n in pairs(spec.nodes) do
  if not n.alloc and not n.ascendancyName and not n.isAttribute and n.type~="Keystone" and n.type~="Mastery" and not n.isMultipleChoice and not n.isMultipleChoiceOption and not n.isMultipleChoiceVariant and not n.variantRequirement and n.path and not n.unlockConstraint then
   if n.type=="Socket" then
    local chain={};for _,a in ipairs(n.path) do chain[#chain+1]=a.id end
    sockets[#sockets+1]={id=id,path=chain}
   elseif #n.path==1 then addable[#addable+1]={id=id,name=n.name,stats=n.stats} end
  end
 end
 if r.case=="base" then x.sockets=sockets;x.removable=removable;x.addable=addable end
 x.skills={}
 for _,g in ipairs(build.skillsTab.socketGroupList) do
  if g.gemList[1] then
   local gem=g.gemList[1]
   x.skills[#x.skills+1]={name=gem.nameSpec,id=gem.skillId,source=g.source}
  end
 end
 if group('Lightning Bolt') then
  x.bolt=select('Lightning Bolt')
  x.boltDetails={}
  x.source=build.calcsTab.mainEnv.player.mainSkill.skillData.triggerSourceUUID
  x.bolts={}
  if r.case=="repair" then
   for _,sup in ipairs({{'Lightning Mastery'},{'Lightning Mastery','Elemental Focus','Controlled Destruction','Concentrated Area'},{'Lightning Mastery','Controlled Destruction','Concentrated Area'},{'Lightning Mastery','Elemental Focus','Controlled Destruction','Considered Casting'},{'Lightning Mastery','Elemental Focus','Controlled Destruction'}}) do
    local h,legal=setSupports('Lightning Bolt',sup)
    local sk=build.calcsTab.mainEnv.player.mainSkill
    local n=build.calcsTab.mainOutput
    x.bolts[#x.bolts+1]={s=sup,legal=legal,req=valid(h),hit=h.AverageHit,dps=h.TotalDPS,mana=h.ManaCost,source=sk.skillData.triggerSourceUUID,rate=n.SkillTriggerRate,level=sk.activeEffect.level}
   end
  end
  for k,v in pairs(build.calcsTab.mainOutput) do
   if k:match('Trigger') or k:match('Cooldown') then if type(v)=='number' or type(v)=='string' then x.boltDetails[k]=v end end
  end
 end
 x.jewels={}
 for k,it in pairs(build.calcsTab.mainEnv.player.itemList) do
   if k:match('Jewel') then x.jewels[k]={name=it.name,id=it.id,base=it.baseName} end
 end
 x.resource=(dagger(r.id) and blade or sword)(build,select,group,r.id)
 rows[#rows+1]=x;write('/out/trials.json',json.encode(rows))
 printOriginal(r.id,r.case,x.valid,x.metrics.TotalDPS,#sockets,#removable,#addable)
end
]==]
assert(loadstring(run))()
