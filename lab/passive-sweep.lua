-- P3 native local passive swap search, fixed gear and supports.
local json=require("dkjson");dofile("HeadlessWrapper.lua")
local out=os.getenv("LAB_OUT") or "/out"
local lab=os.getenv("LAB_DIR") or "/lab"
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local variants={{"MM-01B","MM-01"},{"MM-02A","MM-02"},{"MM-03A","MM-03"}}
local result={}
local function snapshot() local o=build.calcsTab.mainOutput;return {dps=o.TotalDPS,ehp=o.TotalEHP,physical=o.PhysicalMaximumHitTaken,es=o.EnergyShield,manaNet=(o.ManaRegenRecovery or 0)+(o.ManaLeechRateTotal or 0)-(o.ManaPerSecondCost or 0),str=o.Str,dex=o.Dex,int=o.Int,reqStr=o.ReqStr,reqDex=o.ReqDex,reqInt=o.ReqInt} end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
for _,v in ipairs(variants) do
 loadBuildFromXML(read(out.."/P3-"..v[1]..".xml"),v[1]);frame()
 local spec=build.spec
 local t=assert(json.decode(read(lab.."/trees/"..v[2]..".json")))
 local base=snapshot()
 local allowed={};for _,n in ipairs(t.order) do allowed[tonumber(n.hash)]=true end
 local removable={}
 -- Only allocated ordinary leaves, not a path segment. Keep attribute nodes in place.
 for id,node in pairs(spec.allocNodes) do
  if allowed[id] and not node.isAttribute and not node.ascendancyName then
   local count=0; for _,l in ipairs(node.linked or {}) do if l.alloc then count=count+1 end end
   if count==1 then removable[#removable+1]=id end
  end
 end
 local addable={}
 for id,n in pairs(spec.nodes) do
  if not n.alloc and not n.ascendancyName and not n.isAttribute and n.type~="Keystone" and n.type~="Socket" and n.type~="Mastery" and not n.isMultipleChoice and not n.isMultipleChoiceOption and not n.isMultipleChoiceVariant and not n.variantRequirement and n.path and #n.path==1 and not n.unlockConstraint then
   addable[#addable+1]=id
  end
 end
 table.sort(removable);table.sort(addable)
 -- Evaluate single-point removals/additions in native engine; rank then test top swaps.
 local remScores,addScores={},{}
 for _,id in ipairs(removable) do
  local n=spec.nodes[id];spec:DeallocNode(n);frame();local count=spec:CountAllocNodes()
  if count==109 then remScores[#remScores+1]={id=id,name=n.dn or n.name,stats=snapshot()} end
  spec:AllocNode(n);frame();assert(spec:CountAllocNodes()==110)
 end
 for _,id in ipairs(addable) do
  local n=spec.nodes[id];spec:AllocNode(n);frame();local count=spec:CountAllocNodes()
  if count==111 and n.alloc then addScores[#addScores+1]={id=id,name=n.dn or n.name,stats=snapshot()} end
  if n.alloc then spec:DeallocNode(n) end;frame();assert(spec:CountAllocNodes()==110)
 end
 local function score(s) return (s.dps or 0)/math.max(1,base.dps or 0)+0.4*(s.ehp or 0)/math.max(1,base.ehp or 0)+0.1*(s.physical or 0)/math.max(1,base.physical or 0) end
 table.sort(remScores,function(a,b)return score(a.stats)>score(b.stats) end);table.sort(addScores,function(a,b)return score(a.stats)>score(b.stats) end)
 local swaps={}
 for i=1,math.min(4,#remScores) do
  local r=spec.nodes[remScores[i].id];spec:DeallocNode(r);frame()
  for j=1,math.min(8,#addScores) do
   local n=spec.nodes[addScores[j].id]
   if not n.alloc and n.path and #n.path==1 then
    spec:AllocNode(n);frame()
    local s=snapshot();if spec:CountAllocNodes()==110 and n.alloc then swaps[#swaps+1]={remove=r.dn or r.name,removeId=r.id,add=n.dn or n.name,addId=n.id,stats=s,score=score(s),valid=(s.str or 0)>=(s.reqStr or 0) and (s.dex or 0)>=(s.reqDex or 0) and (s.int or 0)>=(s.reqInt or 0)} end
    if n.alloc then spec:DeallocNode(n) end;frame();assert(spec:CountAllocNodes()==109)
   end
  end
  spec:AllocNode(r);frame();assert(spec:CountAllocNodes()==110)
 end
 table.sort(swaps,function(a,b)return a.score>b.score end)
 result[#result+1]={variant=v[1],baseline=base,removeTests=remScores,addTests=addScores,swaps=swaps}
 print("PASSIVE_OK",v[1],#remScores,#addScores,#swaps)
end
write(out.."/passive-sweep.json",json.encode({profile="P3",note="Local one-node swaps only. Score = normalized direct DPS + 0.4*normalized PoB EHP + 0.1*normalized phys max hit. No global optimum or confirmed gameplay. Preserve 110 points and attribute requirements.",results=result},{indent=true}).."\n")
