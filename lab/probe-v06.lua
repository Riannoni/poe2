dofile("HeadlessWrapper.lua")
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
loadBuildFromXML(read("/lab/pob/v0.4/MM-02A.xml"),"probe");build.buildFlag=true;runCallback("OnFrame")
local o=build.calcsTab.mainOutput;local keys={}
for k,v in pairs(o) do if type(k)=="string" and type(v)=="number" and v==v and math.abs(v)<math.huge then keys[#keys+1]=k end end
table.sort(keys)
for _,k in ipairs(keys) do print("OUT",k,o[k]) end
local p=build.calcsTab.mainEnv.player
for _,k in ipairs({"Shade","Darkness","Eclipse","UnholyMight","PhasedForm","SandsOfTime","GhostShroud"}) do
 print("MODPROBE",k,p.modDB:Sum("BASE",nil,k),p.modDB:Flag(nil,k))
end
for i,g in ipairs(build.skillsTab.socketGroupList) do
 print("GROUP",i,g.gemList[1].nameSpec,g.enabled,g.source)
 for j,a in ipairs(g.displaySkillList or {}) do
  print("EFFECT",j,a.activeEffect.grantedEffect.id,a.activeEffect.grantedEffect.name)
 end
end
