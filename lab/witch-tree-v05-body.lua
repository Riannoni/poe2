local results,picks={},{}
local targets={
 {id=11160,label="Relinquish Your Life"},{id=55149,label="Pure Chaos"},{id=52245,label="Distant Dreamer"},
 {id=23738,label="Madness in the Bones"},{id=19644,label="Left Hand of Darkness"},{id=7128,label="Dangerous Blossom"},
 {id=51335,label="Affliction Enforcer"},{id=64240,label="Battle Fever"},{id=57379,label="In Your Face"},
 {id=53150,label="Honed Blade"},{id=9020,label="Giantslayer"},{id=17372,label="Reaching Strike"},
 {id=2394,label="Blade Flurry"},{id=5710,label="Brutal"},{id=15443,label="Endured Suffering"}
}
local function pointCount()local a,b=build.spec:CountAllocNodes();assert(b==8);return a end
local function name(n)return n.dn or n.name or "" end
local function choices()
 local ids={}
 for id,n in pairs(build.spec.allocNodes) do
  if n.isAttribute then ids[id]=n.dn or n.name end
 end
 return ids
end
local function keep(n)
 return n.ascendancyName or n.type=="ClassStart" or n.type=="AscendClassStart" or n.type=="Keystone" or n.type=="Socket" or n.type=="Mastery" or n.isAttribute or n.isMultipleChoice or n.isMultipleChoiceOption or n.isMultipleChoiceVariant or n.variantRequirement or n.unlockConstraint
end
local function setAttr(id,attr)
 build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,attr)))
end
-- Explicit leaf pool, evaluated in the native engine, not just string ranking.
local function weakest(main,protected,base)
 local leaves={}
 for id,n in pairs(build.spec.allocNodes) do if not keep(n) and not protected[id] then
  local linked=0;for _,l in ipairs(n.linked or {}) do if l.alloc then linked=linked+1 end end
  if linked==1 then leaves[#leaves+1]=id end
 end end
 table.sort(leaves)
 local best
 for _,id in ipairs(leaves) do
  local spec=build.spec;local n=spec.nodes[id];local before=pointCount()
  spec:DeallocNode(n);frame()
  local m=snapshot();local good=pointCount()==before-1 and valid(m) and capped(m) and m.netNoLeech>=20
  local score=(m.TotalDPS or 0)/base.TotalDPS+.3*(m.PhysicalMaximumHitTaken or 0)/base.PhysicalMaximumHitTaken+.25*(m.TotalEHP or 0)/base.TotalEHP
  if good and (not best or score>best.score) then best={id=id,name=name(n),score=score,metrics=m} end
  spec:AllocNode(n);frame();assert(pointCount()==before)
 end
 return best,#leaves
end
local filter=os.getenv("LAB_VARIANTS") or ""
for _,kind in ipairs({"dual","sword"}) do if filter=="" or filter==kind then
 local src="/out/V05-"..kind.."-lich-conduit-optimized.xml"
 setup(src,"Lich "..kind,false);select("Charged Slash")
 local base=snapshot()
 local best
 -- One branch at a time (max 5 ordinary points). Protect new path, remove native weakest leaves.
 -- Keep exact 110 points and original generic attribute choices; no fictional passive effects.
 local candidates={}
 for _,t in ipairs(targets) do
  local n=build.spec.nodes[t.id]
  if n and not n.alloc and n.path and #n.path<=5 and not n.unlockConstraint and not n.variantRequirement then
   candidates[#candidates+1]={id=t.id,label=t.label,path=#n.path}
  end
 end
 table.sort(candidates,function(a,b)if a.path==b.path then return a.id<b.id end return a.path<b.path end)
 print("TREE_CANDIDATES",kind,#candidates)
 -- Limit native evaluation to eight shortest thematic branches.
 for i=1,math.min(8,#candidates) do
  local t=candidates[i]
  setup(src,"Lich "..kind,false);select("Charged Slash")
  local spec=build.spec;local n=spec.nodes[t.id];local old=choices();local protect={}
  for _,node in ipairs(n.path) do protect[node.id]=true end
  spec:AllocNode(n);frame()
  for id,attr in pairs(old) do if spec.allocNodes[id] then setAttr(id,attr) end end
  -- New generic attributes default to Int (mana / unholy might); fix requirements if needed.
  for id,node in pairs(spec.allocNodes) do if node.isAttribute and not old[id] then setAttr(id,"Intelligence") end end
  spec:BuildAllDependsAndPaths();frame()
  local r={kind=kind,target=t.label,targetId=t.id,path=t.path,removed={},tested=0}
  local failed=false
  while pointCount()>110 do
   local rem,count=weakest("Charged Slash",protect,base);r.tested=r.tested+count
   if not rem then failed=true;break end
   build.spec:DeallocNode(build.spec.nodes[rem.id]);frame();r.removed[#r.removed+1]=rem
  end
  local m=select("Charged Slash")
  r.metrics=m;r.valid=not failed and pointCount()==110 and valid(m) and capped(m) and m.netNoLeech>=20
  r.score=r.valid and (m.TotalDPS/base.TotalDPS+.3*m.PhysicalMaximumHitTaken/base.PhysicalMaximumHitTaken+.25*m.TotalEHP/base.TotalEHP) or 0
  results[#results+1]=r
  print("TREE_BRANCH",kind,t.label,t.path,r.valid,m.TotalDPS,m.PhysicalMaximumHitTaken,m.TotalEHP,r.tested)
  if r.valid and r.score>1.55+.0001 and (not best or r.score>best.score) then
   best=r;local f="V05-"..kind.."-lich-conduit-tree.xml";write("/out/"..f,assert(build:SaveDB("Lich "..kind.." tree")));r.file=f
  end
 end
 picks[kind]=best or {kind=kind,metrics=base,score=1.55,file=src:match("[^/]+$"),target="original"}
 print("TREE_PICK",kind,picks[kind].target,picks[kind].metrics.TotalDPS,picks[kind].metrics.PhysicalMaximumHitTaken)
end end
write("/out/witch-tree-v05-"..(filter=="" and "all" or filter)..".json",json.encode({results=results,picks=picks},{indent=true}).."\n")
