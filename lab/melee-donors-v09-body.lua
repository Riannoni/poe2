local ds={
 {id="DONOR-CHRONO-SWORD",asc="Chronomancer",skill="Charged Slash",skills={"Charged Slash","Earthrend","Blade Conduit","Sand Scour","Blade Plunge"}},
 {id="DONOR-CHRONO-DAGGER",asc="Chronomancer",skill="Blade of Night",skills={"Blade of Night","Shadow Assault","Shadow Extraction","Nightmare"}},
 {id="DONOR-CHAYULA",asc="Acolyte of Chayula",skill="Shadow Assault",skills={"Shadow Assault","Blade of Night","Nightmare","Herald of Chayula","Archon of Chayula"}},
 {id="DONOR-DUELIST-CYCLONE",asc="Master at Arms",skill="Charged Slash",skills={"Charged Slash","Eviscerate","Engage","Intimidate"}},
 {id="DONOR-DUELIST-ALT",asc="Master at Arms",skill="Charged Slash",skills={"Charged Slash","Eviscerate","Engage","Blade Conduit"}}
}
local results,errors={},{}
local function load(d)
 loadBuildFromXML(read("/out/"..d.id..".xml"),d.id);frame();assert(build.spec.curAscendClassName==d.asc)
end
local function standardDonor(d)
 load(d);local c,input=config()
 for k,x in pairs(input) do
  if k:match("^condition") or k:match("^buff") then if type(x)=="boolean" then input[k]=false elseif type(x)=="number" then input[k]=0 end
  elseif k:match("^multiplier") and type(x)=="number" then input[k]=0 end
 end
 for _,q in ipairs(data.questRewards) do if q.useConfig~=false and q.Stat then input["quest"..q.Description..q.Area..q.Info]=true end end
 input.resistancePenalty=-60
 if c.varControls.resistancePenalty then c.varControls.resistancePenalty:SelByValue(-60,"val") end
 local set=c.configSets[c.activeConfigSetId];set.customModsList={{title="Default",enabled=true,text=""}}
 input.customMods=nil
 for _,g in ipairs(build.skillsTab.socketGroupList) do
  local n=g.gemList[1] and g.gemList[1].nameSpec
  if n=="Despair" or n=="Elemental Weakness" or n=="Blasphemy" or n=="War Banner" or n=="Blood Rage" or n=="Into the Breach" or n=="Eternal Rage" then
   -- Keep reserved persistent skills except Blasphemy to avoid forced curse; disable temporary windows.
   if n~="Into the Breach" and n~="Eternal Rage" and n~="War Banner" then g.enabled=false;build.skillsTab:ProcessSocketGroup(g) end
  end
 end
 setConfig({enemyIsBoss="Pinnacle",enemyLevel=82,enemyDistance=20,conditionEnemyShocked=false,conditionShockEffect=0,conditionEnemyBlinded=false,conditionInStealth=false,conditionLowMana=false,parryActive=false,conditionEnemyCursed=false,conditionKilledRecently=false,windDancerStacks=0,multiplierWitheredStackCount=0,multiplierRage=0,bannerPlanted=false,bannerValour=0,conditionEnemyIntimidated=false})
end
for _,d in ipairs(ds) do
 local ok,r=xpcall(function()
  load(d);local orig=select(d.skill);local level=build.characterLevel;local points=count()
  standardDonor(d);local base=select(d.skill);local all={}
  for _,n in ipairs(d.skills) do
   local _,g=group(n)
   if g and g.enabled~=false then
    local stats={}
    for j,a in ipairs(g.displaySkillList or {}) do
     for si,s in ipairs(a.activeEffect.grantedEffect.statSets or {{label=n}}) do
      local m=select(n,j,si);stats[#stats+1]={effect=m.effect,label=s.label or n,metrics=m}
     end
    end
    all[n]=stats
   end
  end
  local selected=select(d.skill)
  local nodeList={}
  for id,n in pairs(build.spec.allocNodes) do nodeList[#nodeList+1]={id=id,name=n.dn or n.name,type=n.type,mode=n.allocMode,stats=n.sd or n.stats} end
  table.sort(nodeList,function(a,b)return a.id<b.id end)
  print("DONOR09",d.id,level,points.ordinary,points.asc,base.TotalDPS,base.TotalEHP,base.PhysicalMaximumHitTaken,base.netNoLeech,base.SpiritUnreserved,valid(base))
  return {id=d.id,level=level,asc=d.asc,points=points,original=orig,base=base,skills=all,nodes=nodeList,valid=valid(base)}
 end,debug.traceback)
 if ok then results[#results+1]=r else errors[#errors+1]={id=d.id,error=tostring(r)};print("DONOR09_ERROR",d.id,r) end
end
write("/out/donors-v09.json",json.encode({results=results,errors=errors},{indent=true}).."\n")
print("DONOR09_DONE",#results,#errors)
