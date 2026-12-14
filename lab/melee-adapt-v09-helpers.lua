-- Matched equipment, seven actual builds, isolated alternative skills and conditional buffs.
local report,errors={},{}
local function disable(name)
 local _,g=group(name);if g then g.enabled=false;build.skillsTab:ProcessSocketGroup(g) end;frame()
end
local function present(name)
 local _,g=group(name);return g and g.enabled~=false
end
local function supList(name)
 local _,g=group(name);local r={}
 for i=2,#g.gemList do if g.gemList[i].enabled~=false then r[#r+1]=g.gemList[i].nameSpec end end
 return r
end
local function activate(name,l)
 addSkill(name,l);return select(name)
end
local function quality(name,q)
 local _,g=group(name);g.gemList[1].quality=q;build.skillsTab:ProcessSocketGroup(g);frame()
end
local function capped(m)return m.FireResist>=75 and m.ColdResist>=75 and m.LightningResist>=75 and m.ChaosResist>=75 end
local function eligible(m)return valid(m) and capped(m) and (m.HitChance or 0)>=99 and m.netNoLeech>=20 end
local function attrs()
 local a={};for id,n in pairs(build.spec.allocNodes) do if n.isAttribute then a[id]=n.dn or n.name end end;return a
end
local function restore(a)
 for id,n in pairs(a) do if build.spec.allocNodes[id] and (build.spec.nodes[id].dn or build.spec.nodes[id].name)~=n then build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,n))) end end
 build.spec:BuildAllDependsAndPaths();frame()
end
local function fix(name)
 local opts={{"Strength","Str","ReqStr"},{"Dexterity","Dex","ReqDex"},{"Intelligence","Int","ReqInt"}}
 local changes={}
 for i=1,36 do
  local m=select(name);local need,donor,surplus
  for _,x in ipairs(opts) do
   local d=m[x[2]]-(m[x[3]] or 0)
   if d<0 and not need then need=x end
   if d>=5 and (not surplus or d>surplus) then donor=x;surplus=d end
  end
  if not need then return true,changes end
  if not donor then return false,changes end
  local nodes={};for id,n in pairs(build.spec.allocNodes) do if n.isAttribute and (n.dn==donor[1] or n.name==donor[1]) then nodes[#nodes+1]=id end end
  table.sort(nodes);if not nodes[1] then return false,changes end
  local id=nodes[1];build.spec:SwitchAttributeNode(id,assert(build.spec:GetAttributeIndexForNodeId(id,need[1])))
  build.spec:BuildAllDependsAndPaths();frame();changes[#changes+1]={id=id,from=donor[1],to=need[1]}
 end
 return false,changes
end
local function setupBoost(id)
 standard(id)
 setConfig({conditionEnemyIntimidated=false,multiplierRage=0,bannerPlanted=false,bannerValour=0,multiplierWitheredStackCount=0,conditionKilledShockedLast3Seconds=false,conditionEnemyOnShockedGround=false,conditionShockedEnemyRecently=false})
 setSupports("Ghost Dance",{"Clarity I"})
end
local function save(name)
 write("/out/"..name..".xml",assert(build:SaveDB(name)));return name..".xml"
end
local function row(id,label,m,extra)
 local r={id=id,case=label,metrics=m,valid=eligible(m)}
 for k,v in pairs(extra or {}) do r[k]=v end
 report[#report+1]=r
 return r
end
