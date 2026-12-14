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
for _,id in ipairs(ids) do if include(id) then
 local ok,err=xpcall(function()
  standard(id);local main=mainName(id);local orig=select(main);row(id,"baseline",orig)
  setupBoost(id);local base=select(main);row(id,"clarity",base)
  local original=supList(main);local before=attrs();local best={metrics=base,supports=original}
  local options=dagger(id) and {"Lightning Attunement","Heavy Swing","Rage III","Crescendo II","Impale","Elemental Penetration","Supercritical"} or {"Lightning Attunement","Elemental Penetration","Ancestral Call II","Rage III","Innervate","Living Lightning II","Supercritical"}
  -- One replacement at a time; screen then test the best compatible five-link.
  for _,candidate in ipairs(options) do
   for slot=1,#original do
    local a={};local seen={};local dup=false
    for i,n in ipairs(original) do local x=i==slot and candidate or n;a[i]=x;if seen[x] then dup=true end;seen[x]=true end
    if not dup and a[slot]~=original[slot] then
     restore(before)
     local m,compat=setSupports(main,a)
     if compat then
      local fit,changes=fix(main);m=select(main)
      local r=row(id,"support-swap",m,{supports=a,fit=fit,changes=changes,compatible=compat})
      if fit and r.valid and m.TotalDPS>best.metrics.TotalDPS then best=r end
     end
    end
   end
  end
  restore(before);setSupports(main,best.supports);assert(fix(main));local m=select(main);assert(eligible(m))
  local baselineFile=save("V09-"..id.."-matched")
  row(id,"matched-best",m,{supports=best.supports,file=baselineFile})
  quality(main,20);local q=select(main)
  row(id,"quality20",q,{supports=best.supports})
  -- Preserve all baseline gear; new support variants saved only as experiment.
  local function reset()
   loadBuildFromXML(read("/out/"..baselineFile),id);frame();select(main)
  end
  -- Wither is a hit debuff only with the new keystone; test zero / ten without it.
  reset();setConfig({multiplierWitheredStackCount=10});row(id,"wither10-no-keystone",select(main))
  -- Enable ordinary support skill separately; no conditional gain in baseline.
  reset();activate("Intimidate",dagger(id) and 10 or 15);local im=select("Intimidate");setConfig({conditionEnemyIntimidated=true})
  row(id,"intimidate-window",select(main),{skill=im})
  reset();local rageSkill=dagger(id) and "Shadow Assault" or "Rending Dash"
  local _,rg=group(rageSkill)
  if rg then
   local s=supList(rageSkill);s[#s+1]="Rage II";local rm,co=setSupports(rageSkill,s)
   if co and valid(rm) then
    setConfig({multiplierRage=15});row(id,"rage15",select(main),{generator=rageSkill})
    setConfig({multiplierRage=30});row(id,"rage30",select(main),{generator=rageSkill})
   end
  end
  local spiritSkills=dagger(id) and {"Jagged Edge","War Banner","Attrition","Herald of Thunder","Grim Bargain"} or {"War Banner","Attrition","Herald of Thunder","Seething Metal"}
  for _,sk in ipairs(spiritSkills) do
   local okSpirit,errSpirit=pcall(function()
   reset();disable("Time of Need");if sk=="Grim Bargain" then disable("Wind Dancer") end
   activate(sk,dagger(id) and 10 or 15)
   local x=select(sk);local p=select(main)
   row(id,"spirit-"..sk,p,{skill=x,active=present(sk)})
   if sk=="War Banner" then setConfig({bannerPlanted=true,bannerValour=200});row(id,"banner-window",select(main),{skill=x}) end
   if sk=="Herald of Thunder" then
    local _,g=group(sk)
    if g.displaySkillList[1] and #(g.displaySkillList[1].activeEffect.grantedEffect.statSets or {})>=2 then row(id,"herald-bolt",select(sk,1,2),{conditional=true}) end
   end
   end);if not okSpirit then errors[#errors+1]={id=id,skill=sk,error=tostring(errSpirit)} end
  end
  reset()
  local skills=dagger(id) and {"Blade of Night","Shadow Assault","Shadow Extraction","Ethereal Knives","Whirling Blades","Viper Strike","Duplicity","Nightmare"} or {"Charged Slash","Bloodied Blade","Blade Conduit","Cyclone","Gladiator's Prowess","Engage","Shock and Awe"}
  local sets=dagger(id) and {
   {"Chaos Attunement","Close Combat II","Efficiency II","Heft","Rapid Attacks II"},
   {"Chaos Attunement","Close Combat II","Efficiency II","Crescendo II","Rapid Attacks II"},
   {"Lightning Attunement","Close Combat II","Efficiency II","Heft","Rapid Attacks II"},
   {"Chaos Attunement","Efficiency II","Heft","Rapid Attacks II","Supercritical"},
   {"Chaos Attunement","Efficiency II","Rapid Attacks II","Crescendo II","Supercritical"}
  } or {
   {"Close Combat II","Efficiency II","Elemental Armament II","Lightning Attunement","Rapid Attacks II"},
   {"Chaos Attunement","Close Combat II","Efficiency II","Elemental Armament II","Rapid Attacks II"},
   {"Close Combat II","Efficiency II","Elemental Armament II","Lightning Mastery","Rapid Attacks II"},
   {"Chaos Attunement","Efficiency II","Heft","Rapid Attacks II","Supercritical"}
  }
  for _,sk in ipairs(skills) do
   -- Avoid unusable dual-only stance on 2H. Keep one new group at a time.
   if not (sk=="Gladiator's Prowess" and (id=="MM-03A" or id=="MM-07A")) then
    reset();local okSkill,errSkill=pcall(function()
     activate(sk,20)
     local _,g=group(sk);local a=g.displaySkillList[1]
     assert(a,"no active effect")
     local skillM=select(sk);local original=attrs();local bestAux=nil
     if sk==main then bestAux={metrics=skillM,supports=supList(sk)}
     elseif sk=="Shock and Awe" or sk=="Duplicity" or sk=="Nightmare" then bestAux={metrics=skillM,supports=supList(sk)}
     else
      for _,su in ipairs(sets) do
       restore(original)
       local m,co=setSupports(sk,su)
       if co then local fit,sh=fix(sk);m=select(sk)
        if fit and valid(m) and (m.HitChance or 0)>=99 and (m.TotalDPS or 0)>0 and (not bestAux or m.TotalDPS>bestAux.metrics.TotalDPS) then bestAux={metrics=m,supports=su,changes=sh} end
       end
      end
      if not bestAux then restore(original);setSupports(sk,{"Efficiency II","Rapid Attacks II"});bestAux={metrics=select(sk),supports=supList(sk)} end
     end
     restore(original);setSupports(sk,bestAux.supports);fix(sk)
     local _,g=group(sk)
     local variants={}
     for j,a in ipairs(g.displaySkillList or {}) do
      local ge=a.activeEffect.grantedEffect
      for si,st in ipairs(ge.statSets or {{label=ge.name}}) do
       local q=select(sk,j,si)
       variants[#variants+1]={effect=ge.name,label=st.label or ge.name,metrics=q}
      end
     end
     local m=select(sk);row(id,"skill-"..sk,m,{supports=bestAux.supports,variants=variants})
    end)
    if not okSkill then errors[#errors+1]={id=id,skill=sk,error=tostring(errSkill)} end
   end
  end
  print("TRANSFER09",id,orig.TotalDPS,best.metrics.TotalDPS,best.metrics.netNoLeech,best.metrics.TotalEHP,baselineFile)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=id,error=tostring(err)};print("TRANSFER09_ERROR",id,err) end
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/transfer-v09-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=report,errors=errors},{indent=true}).."\n")
print("TRANSFER09_DONE",#report,#errors)
if #errors>0 then os.exit(1) end
