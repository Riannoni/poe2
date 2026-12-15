-- Native observations under the pinned engine. The export path remains separate.
local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
local resource=dofile('/lab/lab/dagger-resource-v12.lua')
local rows={}
local main='Shadow Assault'
for _,id in ipairs({'MM-01B','MM-02A'}) do
 local root='/lab/lab/results/v1.5/cycle/'
 local file=root..id..'-focus18.xml'
 newBuild();loadBuildFromXML(read(file),id);frame()
 local costs=resource(build,select,group,id)
 local base={'Brutality II','Chaos Attunement','Close Combat II'}
 local sups={fast='Rapid Attacks II',double='Crescendo II',strong='Resilient Shades II',explode='Volatile Shades',save='Efficiency II',rage='Rage III',duration='Prolonged Duration II'}
 for _,pair in ipairs({'fast','double','strong','explode','fast-strong','double-strong','fast-explode','double-explode','fast-double','fast-save','double-save','fast-duration','fast-rage','double-rage','fast-strong-nob','fast-explode-nob','fast-double-nob'}) do
   local gems={unpack(base)}
   if pair:find('nob') then table.remove(gems,1) end
   for s in pair:gmatch('[^-]+') do if sups[s] then table.insert(gems,sups[s]) end end
   local m,ok=setSupports(main,gems)
   local effects={}
   local _,g=group(main)
   for i,x in ipairs(g.displaySkillList) do
     local ge=x.activeEffect.grantedEffect
     local u=select(main,i)
     effects[ge.name]={average=u.AverageDamage,speed=u.Speed,level=x.activeEffect.level,cost=u.ManaCost}
   end
   local row={id=id,pair=pair,dps=m.TotalDPS,supports=gems,attackSpeed=m.Speed,attackDamage=m.AverageDamage,spirit=m.SpiritUnreserved,net=m.netNoLeech-costs.addedUtilityCostPerSecond,ok=ok,valid=valid(m),mana=m.ManaCost,effects=effects,threshold=costs.conduitThreshold}
   table.insert(rows,row)
   print('CASE',id,pair,row.dps,row.net,ok,row.valid,row.spirit,json.encode(effects))
   write('/out/probe.json',json.encode(rows))
 end
end
]==]
f:close();assert(loadstring(body))()
