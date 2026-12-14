-- Save four selected P3 tuning fixtures and exact attribute choices.
local json=require("dkjson");dofile("HeadlessWrapper.lua")
local out=os.getenv("LAB_OUT") or "/out"
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local variants={
 {"MM-01B","Blade of Night",{"Close Combat II","Efficiency I"},"Strength",30},
 {"MM-02A","Blade of Night",{"Mana Leech","Efficiency I"},"Intelligence",30},
 {"MM-03A","Charged Slash",{"Elemental Armament II","Efficiency I"},"Intelligence",30},
 {"MM-06","Charged Slash",{"Elemental Armament II","Efficiency I"},"Intelligence",30}
}
local results={}
for _,v in ipairs(variants) do
 loadBuildFromXML(read(out.."/P3-"..v[1]..".xml"),v[1]);frame()
 local spec=build.spec;local dex={}
 for id,n in pairs(spec.allocNodes) do if n.isAttribute and (n.dn=="Dexterity" or n.name=="Dexterity") then dex[#dex+1]=id end end
 table.sort(dex);assert(#dex>=v[5])
 for i=1,v[5] do local id=dex[i];spec:SwitchAttributeNode(id,assert(spec:GetAttributeIndexForNodeId(id,v[4]))) end
 spec:BuildAllDependsAndPaths()
 local idx;for i,g in ipairs(build.skillsTab.socketGroupList) do if g.gemList[1].nameSpec==v[2] then idx=i;break end end;assert(idx)
 local g=build.skillsTab.socketGroupList[idx];local active=g.gemList[1];g.gemList={active}
 for _,name in ipairs(v[3]) do g.gemList[#g.gemList+1]={nameSpec=name,level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true} end
 build.skillsTab:ProcessSocketGroup(g);build.mainSocketGroup=idx;g.mainActiveSkill=1;active.statSet={index=1};frame()
 local r={variant=v[1],skill=v[2],supports=v[3],attributes={},metrics={}}
 for id,n in pairs(spec.allocNodes) do if n.isAttribute then r.attributes[tostring(id)]=n.dn or n.name end end
 local o=build.calcsTab.mainOutput
 for _,k in ipairs({"TotalDPS","Mana","ManaRegenRecovery","ManaPerSecondCost","ManaLeechRateTotal","Life","EnergyShield","TotalEHP","PhysicalMaximumHitTaken","FireMaximumHitTaken","ChaosMaximumHitTaken","HitChance","CritChance","Str","Dex","Int","ReqStr","ReqDex","ReqInt","LifePerSecondCost"}) do r.metrics[k]=o[k] end
 r.netMana=(o.ManaRegenRecovery or 0)+(o.ManaLeechRateTotal or 0)-(o.ManaPerSecondCost or 0)
 assert(o.Str>=(o.ReqStr or 0) and o.Dex>=(o.ReqDex or 0) and o.Int>=(o.ReqInt or 0))
 assert(spec:CountAllocNodes()==110)
 write(out.."/P3-"..v[1].."-tuned.xml",assert(build:SaveDB(v[1].." tuned")))
 results[#results+1]=r;print("TUNED_OK",v[1],o.TotalDPS,r.netMana,o.TotalEHP)
end
write(out.."/tuned.json",json.encode({profile="P3",note="Selected attribute and two-support fixtures. Positive mana only for continuous main attack, not complete rotation.",results=results},{indent=true}).."\n")
