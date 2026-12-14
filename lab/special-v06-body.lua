local report={}
local function custom(text)
 local c,input=config()
 local set=c.configSets[c.activeConfigSetId]
 set.customModsList[#set.customModsList+1]={title="Conditional research only",enabled=true,text=text}
 c:BuildModList();frame()
end
local function disable(name)
 local _,g=group(name);if g then g.enabled=false;build.skillsTab:ProcessSocketGroup(g) end
end
local function supports(name)
 local _,g=group(name);local r={}
 for i=2,#g.gemList do r[#r+1]=g.gemList[i].nameSpec end
 return r
end
local function quality(name,q)
 local _,g=group(name);g.gemList[1].quality=q;build.skillsTab:ProcessSocketGroup(g);frame()
end
local function isChrono(id)return id=="MM-02A" or id=="MM-03A" or id=="MM-03B" end
for _,id in ipairs(ids) do if include(id) then
 local r={id=id,tests={},optimized={}}
 local name=mainName(id)
 local function test(label,fn)
  standard(id)
  local ok,res=pcall(fn)
  r.tests[label]=ok and res or {error=tostring(res)}
  print("SPECIAL06",id,label,ok,ok and res.main and res.main.TotalDPS or "",ok and res.main and res.main.netNoLeech or "")
 end
 test("clarity",function()
  local m,ok=setSupports("Ghost Dance",{"Clarity I"})
  return {compatible=ok,main=select(name)}
 end)
 if isChrono(id) then
  for _,pct in ipairs({1,30.5,60}) do
   test("sands-"..pct,function()
    custom(pct.."% increased Skill Speed")
    return {main=select(name),actions=actions()}
   end)
  end
 end
 if dagger(id) then
  for _,g in ipairs({"Grim Bargain","Cloak of Darkness"}) do
   test(g,function()
    disable("Time of Need");disable("Wind Dancer");frame();addSkill(g,20)
    local x=select(g);return {skill=x,main=select(name),valid=valid(select(name)),actions=actions()}
   end)
  end
  -- Optimize Shadow Assault and Shadow Extraction individually for direct/triggered contributions;
  -- no double counting of native TotalDPS for triggered effects.
  for _,skill in ipairs({"Shadow Assault","Shadow Extraction"}) do
   standard(id)
   local sets={
    {"Chaos Attunement","Close Combat II","Efficiency II","Heft","Supercritical"},
    {"Chaos Attunement","Close Combat II","Efficiency II","Rapid Attacks II","Supercritical"},
    {"Chaos Attunement","Close Combat II","Efficiency II","Pinpoint Critical","Supercritical"},
    {"Chaos Attunement","Close Combat II","Efficiency II","Heft","Rapid Attacks II"},
    {"Chaos Attunement","Close Combat II","Efficiency II","Heft","Resilient Shades II"},
    {"Chaos Attunement","Close Combat II","Efficiency II","Heft","Prolonged Duration II"},
    {"Chaos Attunement","Close Combat II","Efficiency II","Heft","Volatile Shades"},
   }
   local best
   for _,s in ipairs(sets) do
    local ok,res=pcall(function()
     local m,compat=setSupports(skill,s)
     local sub=select(skill,2,1);select(skill,1,1)
     local row={supports=s,compatible=compat,main=m,trigger=sub,valid=valid(m)}
     local hit=sub.TotalDPS and sub.Speed and sub.Speed>0 and sub.TotalDPS/sub.Speed or 0
     local hits=skill=="Shadow Assault" and 3 or 2
     row.proxy=(m.TotalDPS/m.Speed*hits+hit)/(hits/m.Speed)
     row.eligible=compat and row.valid and m.netNoLeech>=0
     if row.eligible and (not best or row.proxy>best.proxy) then best=row end
     return row
    end)
    r.optimized[#r.optimized+1]={skill=skill,result=ok and res or nil,error=not ok and tostring(res) or nil}
   end
   if best then
    setSupports(skill,best.supports);r.tests[skill.."-best"]=best
   end
  end
  test("dagger-quality-dark-torture",function()
   quality(name,20)
   local s=supports(name);s[#s]="Dark Torture"
   local m,ok=setSupports(name,s)
   return {supports=s,compatible=ok,main=m,ambush=select(name,1,2),valid=valid(m)}
  end)
  test("whirling-blades",function()
   addSkill("Whirling Blades",20)
   local m,ok=setSupports("Whirling Blades",{"Chaos Attunement","Close Combat II","Efficiency II","Heft","Supercritical"})
   return {compatible=ok,main=m,actions=actions(),valid=valid(m)}
  end)
  test("eclipse-quality",function()
   addSkill("Eclipse",20);quality("Eclipse",20);quality(name,20)
   return {skill=select("Eclipse"),main=select(name),ambush=select(name,1,2)}
  end)
 else
  test("shock-and-awe",function()
   addSkill("Shock and Awe",20)
   local m=select("Shock and Awe");local list=actions()
   return {skill=m,main=select(name),actions=list,valid=valid(m)}
  end)
  test("stance-guard",function()
   local s=supports("Sand Scour");s[#s+1]="Defensive Stance"
   local m,ok=setSupports("Sand Scour",s)
   return {skill=m,compatible=ok,main=select(name),valid=valid(m)}
  end)
  test("seething-metal",function()
   disable("Time of Need");frame();addSkill("Seething Metal",20)
   local m=select("Seething Metal");return {skill=m,main=select(name),actions=actions(),valid=valid(m)}
  end)
 end
 report[#report+1]=r
 print("SPECIAL06_DONE",id,#r.optimized)
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/special-v06-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=report},{indent=true}).."\n")
