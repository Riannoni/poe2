-- Run against saved P3 XML fixtures. Tests 2-support combinations in PoB.
local json=require("dkjson")
dofile("HeadlessWrapper.lua")
local out=os.getenv("LAB_OUT") or "/out"
local function read(path) local f=assert(io.open(path));local s=f:read("*a");f:close();return s end
local function write(path,s) local f=assert(io.open(path,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local candidates={
 dagger={"Rapid Attacks I","Rapid Attacks II","Close Combat I","Close Combat II","Heft","Efficiency I","Mana Leech","Life Leech I","Withering Touch"},
 sword={"Rapid Attacks I","Rapid Attacks II","Elemental Armament I","Elemental Armament II","Close Combat I","Close Combat II","Heft","Efficiency I","Mana Leech","Lightning Mastery"}
}
local families={["Rapid Attacks I"]="speed",["Rapid Attacks II"]="speed",["Close Combat I"]="close",["Close Combat II"]="close",["Elemental Armament I"]="elemental",["Elemental Armament II"]="elemental"}
local variants={{"MM-01A","dagger"},{"MM-01B","dagger"},{"MM-02A","dagger"},{"MM-03A","sword"},{"MM-03B","sword"},{"MM-06","sword"}}
local rows={}
for _,v in ipairs(variants) do
 loadBuildFromXML(read(out.."/P3-"..v[1]..".xml"),v[1])
 local main=v[2]=="dagger" and "Blade of Night" or "Charged Slash"
 local index
 for i,g in ipairs(build.skillsTab.socketGroupList) do if g.gemList[1].nameSpec==main then index=i;break end end
 assert(index)
 local g=build.skillsTab.socketGroupList[index]
 -- Preserve the skill itself but replace its supports, with exactly two socket positions.
 local active=g.gemList[1]
 local function test(sups)
  g.gemList={active}
  for _,name in ipairs(sups) do g.gemList[#g.gemList+1]={nameSpec=name,level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true} end
  build.skillsTab:ProcessSocketGroup(g)
  build.mainSocketGroup=index;g.mainActiveSkill=1;active.statSet={index=1}
  frame()
  local s=build.calcsTab.mainEnv.player.mainSkill;local o=build.calcsTab.mainOutput
  local actual={}
  for _,eff in ipairs(s.effectList or {}) do if eff.grantedEffect.support then actual[#actual+1]=eff.grantedEffect.name end end
  local applied=true
  for _,name in ipairs(sups) do local found=false;for _,a in ipairs(actual) do if a==name then found=true;break end end;if not found then applied=false end end
  local valid=(o.Str or 0)>=(o.ReqStr or 0) and (o.Dex or 0)>=(o.ReqDex or 0) and (o.Int or 0)>=(o.ReqInt or 0)
  local net=(o.ManaRegenRecovery or 0)+(o.ManaLeechRateTotal or 0)-(o.ManaPerSecondCost or 0)
  rows[#rows+1]={variant=v[1],skill=main,supports=sups,applied=actual,compatible=applied,reqValid=valid,dps=o.TotalDPS,manaCostS=o.ManaPerSecondCost,manaRegenNet=o.ManaRegenRecovery,manaLeechS=o.ManaLeechRateTotal,netManaS=net,lifeCostS=o.LifePerSecondCost,hit=o.HitChance}
 end
 test({})
 local c=candidates[v[2]]
 for i=1,#c do for j=i+1,#c do
  if not families[c[i]] or families[c[i]]~=families[c[j]] then test({c[i],c[j]}) end
 end end
 print("SWEEP_OK",v[1],#rows)
end
write(out.."/support-sweep.json",json.encode({profile="P3",notes="Native PoB direct attack, two support slots, synthetic items; no forced Sands/shock/stealth, leech estimate conditional on hit damage; affix and acquisition legality not established.",rows=rows},{indent=true}).."\n")
