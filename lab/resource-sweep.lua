-- Native P3 attribute and resource tuning, not a market-budget optimization.
local json=require("dkjson");dofile("HeadlessWrapper.lua")
local out=os.getenv("LAB_OUT") or "/out"
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local defs={
 {"MM-01B","Blade of Night",{{"Close Combat II","Efficiency I"},{"Rapid Attacks II","Close Combat II"}}},
 {"MM-02A","Blade of Night",{{"Close Combat II","Efficiency I"},{"Mana Leech","Efficiency I"}}},
 {"MM-03A","Charged Slash",{{"Elemental Armament II","Efficiency I"},{"Mana Leech","Efficiency I"}}},
 {"MM-06","Charged Slash",{{"Elemental Armament II","Efficiency I"},{"Elemental Armament II","Close Combat II"}}}
}
local rows={}
local function otable()
 local o=build.calcsTab.mainOutput;local r={}
 for _,k in ipairs({"TotalDPS","Mana","ManaRegenRecovery","ManaPerSecondCost","ManaLeechRateTotal","Life","EnergyShield","TotalEHP","PhysicalMaximumHitTaken","HitChance","CritChance","Str","Dex","Int","ReqStr","ReqDex","ReqInt"}) do r[k]=o[k] end
 r.netMana=(r.ManaRegenRecovery or 0)+(r.ManaLeechRateTotal or 0)-(r.ManaPerSecondCost or 0)
 r.valid=r.Str>=(r.ReqStr or 0) and r.Dex>=(r.ReqDex or 0) and r.Int>=(r.ReqInt or 0)
 return r
end
for _,def in ipairs(defs) do
 loadBuildFromXML(read(out.."/P3-"..def[1]..".xml"),def[1]);frame()
 local spec=build.spec
 local dex={}
 for id,n in pairs(spec.allocNodes) do if n.isAttribute and (n.dn=="Dexterity" or n.name=="Dexterity") then dex[#dex+1]=id end end
 table.sort(dex);print("DEX_ATTR",def[1],#dex)
 local idx;for i,g in ipairs(build.skillsTab.socketGroupList) do if g.gemList[1].nameSpec==def[2] then idx=i;break end end;assert(idx)
 local g=build.skillsTab.socketGroupList[idx];local active=g.gemList[1]
 local function setAttribute(id,name) local i=spec:GetAttributeIndexForNodeId(id,name);assert(i and i>0);spec:SwitchAttributeNode(id,i) end
 for _,sup in ipairs(def[3]) do
  g.gemList={active};for _,name in ipairs(sup) do g.gemList[#g.gemList+1]={nameSpec=name,level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true} end
  build.skillsTab:ProcessSocketGroup(g);build.mainSocketGroup=idx;g.mainActiveSkill=1;active.statSet={index=1};frame()
  for _,mode in ipairs({"Intelligence","Strength","Mixed"}) do
   for _,count in ipairs({0,5,10,15,20,25,30}) do
    if count<=#dex then
     for i,id in ipairs(dex) do local name="Dexterity";if i<=count then name=mode=="Mixed" and (i%2==0 and "Strength" or "Intelligence") or mode end;setAttribute(id,name) end
     spec:BuildAllDependsAndPaths();frame()
     local row=otable();row.variant=def[1];row.supports=sup;row.mode=mode;row.reallocated=count;row.skill=def[2];rows[#rows+1]=row
    end
   end
  end
  for _,id in ipairs(dex) do setAttribute(id,"Dexterity") end;spec:BuildAllDependsAndPaths();frame()
 end
 print("RESOURCE_OK",def[1],#rows)
end
write(out.."/resource-sweep.json",json.encode({profile="P3",note="Redistribute selected generic Dexterity nodes to Intelligence/Strength, evaluate native continuous main attack, no conditional buffs. No guarantee for complete combat loop.",rows=rows},{indent=true}).."\n")
