local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
local main,meta,bolt='Shadow Assault','Cast on Critical','Lightning Bolt'
local function info(n,j)
 local i,g=group(n)
 if not g then return {} end
 j=j or 1
 wipeGlobalCache()
 build.mainSocketGroup=i;g.mainActiveSkill=j
 frame()
 local m=snap()
 local env=build.calcsTab.mainEnv
 local h=env.player.mainSkill
 local o=build.calcsTab.mainOutput
 for _,k in ipairs({'Speed','CritChance','TotalDPS','AverageDamage','SpiritUnreserved','ManaCost','MaxEnergy','SkillTriggerRate','EnergyPerSecond','EnemyAilmentThreshold','ReqInt','Int','TotalDot','DotDPS','Duration','HitChance','CastRate','ChaosDot','ChaosDotDPS','DpsMultiplier','ShockChance','ShockDuration'}) do
  if type(o[k])=='number' and o[k]<math.huge then m[k]=o[k] end
 end
 m.ef=h.activeEffect.grantedEffect.id
 m.source=h.infoMessage
 m.assumption=h.infoMessage2
 m.power=env.modDB:Override(nil,"MonsterPower") or env.modDB:Sum('BASE',nil,'MonsterPower')
 m.crit=0
 for k,v in pairs(o.MainHand or o) do if k:find("StoredCritAvg") then m.crit=m.crit+v end end
 m.active={}
 for j,u in ipairs(g.displaySkillList or {})do
  local t={};for _,a in ipairs(u.effectList or {})do if a.grantedEffect.support then t[#t+1]=a.grantedEffect.name end end
  m.active[j]={u.activeEffect.grantedEffect.name,table.concat(t,',')}
 end
 return m
end
local all={}
local function try(id,case,test)
 newBuild()
 local stem=id..'-'..case
 local src=(case=='plainRepeat')and'base'or'top'
 loadBuildFromXML(read('/out/'..id..'-'..src..'.xml'),stem);frame()
 local out={}
 if true then
  local _,applied=setSupports(main,{'Brutality II','Chaos Attunement','Close Combat II',(case=='pen' and 'Rapid Attacks II' or 'Crescendo II'),'Pinpoint Critical'})
  assert(applied)
 end
 local _,bg=group(bolt)
 if bg then
  local names={'Lightning Mastery','Concentrated Area','Elemental Focus','Pinpoint Critical'}
  names[4]='Controlled Destruction'
  if case~='repeat' then names[5]='Elemental Penetration' end
  local _,applied=setSupports(bolt,names);assert(applied)
  print('SCAN',id,'bolt',applied)
 end
 if case=='meta' or case=='combo' then
  local body=meta..' 18/20  1\n'..test..' 18/20  1\nBoundless Energy II 1/0  1\nEnergy Retention 1/0  1\nEfficiency II 1/0  1'
  build.skillsTab:PasteSocketGroup(body);frame()
  out.spell=info(meta,2)
 end
 if bg then out.bolt=info(bolt,1) end
 out.primary=info(main)
 out.shade=info(main,2)
 out.night=info('Blade of Night')
 out.shroud=info('Shroud')
 out.knives=info('Ethereal Knives')
 out.heal=info('Convalescence',2)
 out.rift=info('Temporal Rift')
 local p,s,b=out.primary,out.spell or {},out.bolt or {}
 print('SCAN',id,case,test,p.SpiritUnreserved,p.TotalDPS,p.ManaRegenRecovery,p.FireResist,valid(p),s.source,s.SkillTriggerRate,b.source,b.AverageDamage)
 all[stem..'-'..test]=out
 info(main)
 write('/out/'..stem..'-'..test..'-scan.xml',assert(build:SaveDB(stem)))
end
for _,id in ipairs({'MM-01B'})do
 for _,c in ipairs({'pen','repeat','penRepeat','plainRepeat'})do try(id,c,'Essence Drain') end
end
write('/out/extra.json',json.encode(all))
]==]
assert(loadstring(body))()