local function read(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
local source=read('/lab/lab/automation-transfer-v13-body.lua')
local helpers=assert(source:match('^(.-)\nfor _,id in ipairs%(builds%) do'),'shared helper boundary changed')
local body=[=[
local out={}
local main='Charged Slash'
local function runstat(n,j,t)
 local idx,g=group(n);assert(g,n)
 j=j or 1;t=t or 1
 local ef=g.displaySkillList[j].activeEffect.grantedEffect
 build.mainSocketGroup=idx;g.mainActiveSkill=j
 local a=g.gemList[1];a.statSet=a.statSet or {};a.statSet.index=t;a.statSet[ef.id]=t
 local c=build.calcsTab.calcs;wipeGlobalCache()
 local env=c.initEnv(build,'MAIN')
 c.perform(env)
 local o=env.player.output
 local sk=env.player.mainSkill
 assert(sk.activeEffect.grantedEffect.id==ef.id,n..' unexpected effect')
 local m={}
 for _,k in ipairs({'Rage','Speed','CritChance','TotalDPS','AverageDamage','Mana','ManaUnreserved','ManaCost','ManaPerSecondCost','ManaRegenRecovery','Duration','Cooldown','ShockChance','ShockDuration','SpiritUnreserved','HitChance','EnemyAilmentThreshold','Str','ReqStr','Dex','ReqDex','Int','ReqInt','PhysicalMaximumHitTaken','Life','EnergyShield','ActiveSkillGemLevel','AreaOfEffectRadius','LightningEffectiveDPSMod','EnemyLightningResist','ShockEffect'}) do
  local x=o[k]; if type(x)=='number' and x==x and math.abs(x)<math.huge then m[k]=x end
 end
 m.netNoLeech=(m.ManaRegenRecovery or 0)-(m.ManaPerSecondCost or 0)
 m.enemy=env.configInput.enemyIsBoss
 m.distance=env.configInput.enemyDistance
 m.rage=o.Rage
 m.rageEffect=o.RageEffect
 m.maxRage=o.MaximumRage
 for _,h in ipairs({'MainHand','OffHand'}) do
  local info=o[h] or {}
  m[h..'ShockChance']=info.ShockChance
  m[h..'ShockDuration']=info.ShockDuration
 end
 m.noShock=sk.skillModList:Flag(nil,'CannotShock')
 local actual={}
 for _,e in ipairs(sk.effectList or {}) do if e.grantedEffect.support then actual[e.grantedEffect.name]=true end end
 m.missing={}
 for j=2,#g.gemList do local n=g.gemList[j].nameSpec;if not actual[n] then table.insert(m.missing,n) end end
 return m
end
local function probe(row,tag)
 local cfg,v=config()
 local function activate(rage,shock)
  v.multiplierRage=(rage>0) and rage or nil
  v.conditionEnemyShocked=shock and true or nil
  v.conditionShockEffect=shock and 25 or nil
  cfg:BuildModList()
 end
 local _,g=activeGroup(main)
 if tag=='rage' then
  assert(g.gemList[5].nameSpec=='Lightning Mastery')
  g.gemList[5]=gem('Rage III',1)
  build.skillsTab:ProcessSocketGroup(g)
  frame()
 end
 local record={name=row.name,kind=row.kind,mode=row.mode,tag=tag,raw=snap().TotalDPS,boss=build.calcsTab.mainEnv.configInput.enemyIsBoss}
 assert(record.boss=='Pinnacle' and build.configTab.enemyLevel==82 and build.calcsTab.mainEnv.configInput.enemyDistance==20)
 record.m=snap();record.n=count()
 local m=record.m
 assert(m.effect==main)
 record.r=resourceSword(build,runstat,group,'MM-07B')
 record.valid=valid(m) and record.r.valid and m.HitChance==100 and m.FireResist>=75 and m.ColdResist>=75 and m.LightningResist>=75 and m.ChaosResist>=75
 record.samples={}
 for _,rage in ipairs(tag=='rage' and {0,5,10,15,20,25,30} or {0}) do
  activate(rage,false)
  local base=runstat(main)
  activate(rage,true)
  local shocked=runstat(main)
  assert(#base.missing==0 and #shocked.missing==0)
  assert(not base.noShock and not shocked.noShock)
  assert(math.abs((base.rage or 0)-rage)<.01)
  if rage==0 then assert(math.abs(base.TotalDPS-m.TotalDPS)<.001) end
  table.insert(record.samples,{rage=rage,boss=base,shocked=shocked})
 end
 activate(0,false)
 if row.export and tag=='rage' and record.valid then
  local fn='MM-07B-'..row.name..'.xml'
  local notes={'Грозовой лич 1.7 · '..row.name,'Лабораторный ориентир. Уровень '..build.characterLevel..'. Основной удар 20/20. Свирепость накапливается в бою. Шок и свирепость на старте отключены. Модель сравнивает базовые удары по боссу 82-го уровня с расстояния 2 м.',
  'Слабость через Богохульство. Штатный PoB 0.26 не прибавляет защиту от Слабости на уникальной цели. Держите больше 35% маны. Расход всей панели при одном нажатии Sand Scour в секунду оставляет '..string.format('%.1f',record.r.netAfterUtility)..' маны/с.',
  'Снаряжение и условия наград см. в lab/results/v1.7/endgame/README.md. Для проверки используйте расчёт после импорта.'}
  build.notesTab.controls.edit:SetText(table.concat(notes,'\n\n'));frame()
  assert(math.abs(snap().TotalDPS-m.TotalDPS)<.001)
  write('/out/'..fn,assert(build:SaveDB(fn)))
  auditManifest('MM-07B/'..row.name,fn,main,snap())
  write('/out/inputs.json',json.encode(audits)..'\n')
  record.xml=fn
 end
 write('/out/rows/'..row.name..'-'..tag..'.json',json.encode(record)..'\n')
end
for _,row in ipairs(json.decode(read('/out/cases.json'))) do
 newBuild();loadBuildFromXML(read('/out/'..row.file),row.name); frame()
 setConfig({enemyIsBoss='Pinnacle',enemyDistance=20,enemyLevel=82})
 probe(row,'mastery')
 if row.rage then probe(row,'rage') end
end
]=]
assert(loadstring(read('/lab/lab/common-v06.lua')..'\n'..helpers..'\n'..body,'endgame'))()
