-- Bounded beam search: up to five distinct compatible support families.
local json=require("dkjson");dofile("HeadlessWrapper.lua")
local function read(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local function write(p,s) local f=assert(io.open(p,"w"));f:write(s);f:close() end
local function frame() build.buildFlag=true;runCallback("OnFrame") end
local keys={"TotalDPS","AverageDamage","Speed","HitChance","CritChance","CritMultiplier","Mana","ManaUnreserved","ManaCost","ManaPerSecondCost","ManaLeechRateTotal","ManaRegenRecovery","Life","EnergyShield","TotalEHP","PhysicalMaximumHitTaken","Armour","Evasion","FireResist","ColdResist","LightningResist","ChaosResist","Str","Dex","Int","ReqStr","ReqDex","ReqInt","ReqLevel","SpiritUnreserved"}
local function snapshot()
 local o=build.calcsTab.mainOutput;local r={}
 for _,k in ipairs(keys) do local x=o[k];if type(x)=="number" and x==x and math.abs(x)<math.huge then r[k]=x end end
 r.netNoLeech=(r.ManaRegenRecovery or 0)-(r.ManaPerSecondCost or 0);r.netMana=r.netNoLeech+(r.ManaLeechRateTotal or 0)
 return r
end
local comp=assert(json.decode(read("/out/compare-v04.json")))
local candidates={
 dagger={"Rapid Attacks II","Close Combat II","Efficiency II","Heft","Chaos Attunement","Supercritical","Pinpoint Critical","Withering Touch","Chaos Mastery","Physical Mastery","Mana Leech"},
 sword={"Rapid Attacks II","Close Combat II","Efficiency II","Heft","Elemental Armament II","Elemental Penetration","Supercritical","Pinpoint Critical","Lightning Mastery","Chaos Attunement","Elemental Focus"}
}
local families={["Chaos Mastery"]="Mastery",["Physical Mastery"]="Mastery",["Lightning Mastery"]="Mastery"}
local jobs={{"MM-01B","dagger","Blade of Night"},{"MM-02A","dagger","Blade of Night"},{"MM-02A","dagger","Shadow Extraction"},{"MM-02A","dagger","Shadow Assault"},{"MM-03A","sword","Charged Slash"},{"MM-03B","sword","Charged Slash"},{"MM-06","sword","Charged Slash"},{"MM-06B","sword","Charged Slash"}}
local filter=os.getenv("LAB_VARIANTS") or ""
local out={engine="PoB v0.26.0",notes="Bounded beam search, not exhaustive; only compatible distinct families. No leech threshold >=20/s. Elemental Focus excluded from selected lightning builds.",jobs={}}
for _,j in ipairs(jobs) do
 local id,kind,name=j[1],j[2],j[3]
 if filter=="" or (","..filter..","):find(","..id..",",1,true) then
  loadBuildFromXML(read("/out/"..assert(comp.picks[id])),id);frame()
  local idx,g
  for i,s in ipairs(build.skillsTab.socketGroupList) do if not s.source and s.gemList[1].nameSpec==name then idx=i;g=s;break end end
  assert(g,id.." "..name)
  local active=g.gemList[1];local original={}
  for k=2,#g.gemList do original[#original+1]=g.gemList[k].nameSpec end
  local rows,seen={},{}
  local function test(sups)
   local copy={};for _,x in ipairs(sups) do copy[#copy+1]=x end;table.sort(copy)
   local key=table.concat(copy,"|");if seen[key] then return seen[key] end
   g.gemList={active}
   for _,s in ipairs(copy) do g.gemList[#g.gemList+1]={nameSpec=s,level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true} end
   build.skillsTab:ProcessSocketGroup(g)
   build.mainSocketGroup=idx;g.mainActiveSkill=1;active.statSet={index=1}
   active.statSet[g.displaySkillList[1].activeEffect.grantedEffect.id]=1;frame()
   local sk=build.calcsTab.mainEnv.player.mainSkill;local actual={}
   for _,eff in ipairs(sk.effectList or {}) do if eff.grantedEffect.support then actual[eff.grantedEffect.name]=true end end
   local applied=true;local unresolved={}
   for _,s in ipairs(copy) do if not actual[s] then applied=false;unresolved[#unresolved+1]=s end end
   local m=snapshot()
   local valid=m.Str>=(m.ReqStr or 0) and m.Dex>=(m.ReqDex or 0) and m.Int>=(m.ReqInt or 0)
   local row={supports=copy,compatible=applied,reqValid=valid,excluded=kind=="sword" and actual["Elemental Focus"] or false,unresolved=unresolved,metrics=m}
   rows[#rows+1]=row;seen[key]=row;return row
  end
  local base=test(original);local best
  local function ok(r) return r.compatible and r.reqValid and not r.excluded and r.metrics.netNoLeech>=20 and r.metrics.HitChance>=99 end
  local function score(r)
   if not r.compatible or not r.reqValid or r.excluded then return -1e20 end
   return r.metrics.TotalDPS*(r.metrics.netNoLeech>=20 and 1 or math.max(.1,1+(r.metrics.netNoLeech-20)/250))
  end
  local beam={test({})};local chosen={}
  for depth=1,5 do
   local nexts={};local dedup={}
   for _,b in ipairs(beam) do
    local used={};for _,s in ipairs(b.supports) do used[families[s] or s]=true end
    for _,s in ipairs(candidates[kind]) do if not used[families[s] or s] then
     local a={};for _,x in ipairs(b.supports) do a[#a+1]=x end;a[#a+1]=s
     local r=test(a);if not dedup[r] then nexts[#nexts+1]=r;dedup[r]=true end
    end end
   end
   table.sort(nexts,function(a,b) if score(a)==score(b) then return table.concat(a.supports,"|")<table.concat(b.supports,"|") end return score(a)>score(b) end)
   beam={}
   for _,r in ipairs(nexts) do if r.compatible and r.reqValid and not r.excluded then beam[#beam+1]=r;if #beam>=2 then break end end end
   for _,r in ipairs(nexts) do if ok(r) then
    if r~=beam[1] and r~=beam[2] then beam[#beam+1]=r end
    if not best or r.metrics.TotalDPS>best.metrics.TotalDPS then best=r end
    chosen[#chosen+1]=r;break
   end end
   if #beam==0 then break end
  end
  assert(best,"no viable support selection "..id.." "..name)
  seen[table.concat(best.supports,"|")]=nil
  local selected=test(best.supports)
  assert(ok(selected) and math.abs(selected.metrics.TotalDPS-best.metrics.TotalDPS)<.001)
  local ordinary,asc=build.spec:CountAllocNodes();assert(ordinary==110 and asc==8)
  local file="V04-"..id.."-"..name:gsub(" ","-").."-5sup.xml"
  write("/out/"..file,assert(build:SaveDB(id.." "..name.." optimized")))
  local result={variant=id,skill=name,base=base,selected=selected,file=file,rows=rows,perDepth=chosen}
  out.jobs[#out.jobs+1]=result
  print("SUPPORT_V04",id,name,#rows,table.concat(selected.supports,"+"),selected.metrics.TotalDPS,selected.metrics.netNoLeech)
 end
end
local suffix=filter:gsub(",","_");write("/out/support-v04-"..(suffix=="" and "all" or suffix)..".json",json.encode(out,{indent=true}).."\n")
