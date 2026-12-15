local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
local slash='Charged Slash'
local earth='Earthrend'
local ll='LivingLightningZapAttackTwo'
local call='TriggeredLivingLightningAttackPlayerTwo'
local function info(o)
 local m={}
 for _,k in ipairs({'Speed','AverageDamage','AverageHit','HitChance','ManaCost','TotalDPS','Time','Cooldown','ShockChance','ShockDuration','CritChance','Duration','MinionLimit','ManaRegenRecovery','LightningHitAverage','Mana','Spirit','SpiritUnreserved','Rage','LightningMin'}) do
  local x=o[k]
  if type(x)=='number' and x==x and math.abs(x)<math.huge then m[k]=x end
 end
 return m
end
local function snapo()
 local m=info(build.calcsTab.mainOutput)
 local sk=build.calcsTab.mainEnv.player.mainSkill
 m.name=sk.activeEffect.grantedEffect.id
 m.lvl=sk.activeEffect.level
 m.applied={}
 for _,e in ipairs(sk.effectList or {}) do if e.grantedEffect.support then table.insert(m.applied,e.grantedEffect.name) end end
 table.sort(m.applied)
 return m
end
local document={}
local function configNow(h,r,s)
 local c,v=config()
 v.conditionTriggeredSkillRecently=h and true or nil
 v.conditionEnemyShocked=s and true or nil;v.conditionShockEffect=s and 25 or nil;v.multiplierRage=(r or 0)>0 and r or nil
 c:BuildModList();frame()
end
for _,test in ipairs({{'guard',earth},{'living',slash},{'guard',slash},{'impale',slash}}) do
 local file='MM-07B-'..test[1]..'.xml'
 local name=test[2]
 newBuild();loadBuildFromXML(read('/out/'..file),test[1]);frame()
 assert(build.calcsTab.mainEnv.grantedPassives[3688])
 local gi,g=group(name);local indexes={};local mns={}
 local result={file=file,skill=name,states={},minion=mns,indices=indexes}
 for j,a in ipairs(g.displaySkillList or {}) do
  local id=a.activeEffect.grantedEffect.id
  indexes[id]=j
  if id==call then
   select(name,j,1)
   result.proc=snapo()
   local active=build.calcsTab.mainEnv.player.mainSkill
   local minion=build.calcsTab.mainEnv.minion
   if minion then
    local src=active.activeEffect.srcInstance
    for i,sk in ipairs(minion.activeSkillList) do
     src.skillMinionSkill=i;src.skillMinionSkillCalcs=i;frame()
     local mn=build.calcsTab.mainEnv.minion
     if mn then local m=info(mn.output);m.name=sk.activeEffect.grantedEffect.id;table.insert(mns,m) end
    end
   end
  end
 end
 print('SKILLS',name,json.encode(indexes));print('PET',json.encode(mns))
 for _,h in ipairs({false,true}) do
  for _,r in ipairs({0,5,10,15,20,25,30}) do
   for _,s in ipairs({false,true}) do
    local z={hot=h,rage=r,shocked=s}
    build.mainSocketGroup=gi
    g.mainActiveSkill=1
    configNow(h,r,s)
    z.direct=snapo()
    assert(z.direct.name==(name==earth and 'EarthrendPlayer' or 'ChargedSlashPlayer'))
    for _,id in ipairs({ll,'TriggeredImpalingBladePlayerThree'}) do
     if indexes[id] then
      g.mainActiveSkill=indexes[id];frame()
      z.bolt=snapo()
      assert(z.bolt.name==id)
     end
    end
    if name==earth then
      local i=assert(indexes.TriggeredBladePillarPlayer)
      select(name,i,1);z.erupt=snapo()
      select(name,i,2);z.charged=snapo()
      assert(z.erupt.name=='TriggeredBladePillarPlayer' and z.charged.name==z.erupt.name)
      select(name,i,1)
    end
    table.insert(result.states,z)
   end
  end
 end
 table.insert(document,result)
 write('/out/pob.json',json.encode(document,{indent=true})..'\n')
end
]==]
f:close();assert(loadstring(body))()
