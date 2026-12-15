-- Single target. Read the triggered attack separately from the player's strike.
local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
local resource=dofile('/lab/lab/dagger-resource-v12.lua')
local root='/lab/lab/results/'
local main='Shadow Assault'
local blade='Impaling Blade III'
local rows,audit={},{}
local cases={
 {'MM-01B','rapid','v1.4/solo/MM-01B-better18.xml',0},
 {'MM-01B','repeat','v1.5/cycle/MM-01B-focus18.xml',0},
 {'MM-02A','rapid','v1.5/cycle/MM-02A-focus18.xml',0},
 {'MM-02A','rapid','crown.xml',1},
 {'MM-02A','rapid','v1.6/shadows/MM-02A-explode.xml',2},
}
local function effects()
 local _,g=group(main)
 local result={}
 for j,sk in ipairs(g.displaySkillList) do
  local m=select(main,j)
  local ge=sk.activeEffect.grantedEffect
  local o=build.calcsTab.mainOutput
  local supports={}
  for _,e in ipairs(build.calcsTab.mainEnv.player.mainSkill.effectList or {}) do
   if e.grantedEffect.support then table.insert(supports,e.grantedEffect.name) end
  end
  table.sort(supports)
  result[ge.name]={id=ge.id,level=sk.activeEffect.level,avg=m.AverageDamage,speed=m.Speed,
   cooldown=m.Cooldown or 0,hit=m.HitChance,mana=m.ManaCost or 0,physical=m.PhysicalHitAverage,
   impaleChance=o.ImpaleChance,impaleDPS=o.ImpaleDPS,supports=supports}
 end
 return result
end
for _,case in ipairs(cases) do
 local id,style,path,runes=unpack(case)
 local gems={'Brutality II','Chaos Attunement','Close Combat II',
             style=='repeat' and 'Crescendo II' or 'Rapid Attacks II'}
 newBuild();loadBuildFromXML(read((runes==1 and '/out/' or root)..path),id);frame()
 for n=4,5 do
  if n==5 then table.insert(gems,blade) end
  local m,ok=setSupports(main,gems)
  local skills=effects()
  local r=resource(build,select,group,id)
  local row={id=id,path=path,style=style,runes=runes,count=n,skills=skills,
    linked=ok,valid=valid(m),manaOK=r.valid,net=r.netAfterUtility,
    opening=r.manaAfterZeroRecoveryBurst,spirit=m.SpiritUnreserved,life=m.Life,
    res={m.FireResist,m.ColdResist,m.LightningResist,m.ChaosResist},
    ES=m.EnergyShield,attributes={m.Str,m.Dex,m.Int},requirements={m.ReqStr,m.ReqDex,m.ReqInt}}
  if n==5 and (id=='MM-01B' or runes==1) then
   assert(ok and valid(m) and r.valid)
   local tag=id..'-impale-'..style
   local file=tag..'.xml'
   build.notesTab.controls.edit:SetText(table.concat({
     'Кинжал с фокусом · '..id..' · 90-й уровень · Прокалывающий клинок III',
     'На группах используйте «Клинок ночи», на боссе удерживайте «Нападение из тени». Оставайтесь рядом с целью для автоматического «Отчаяния».',
     'Пятая поддержка вызывает дополнительный удар по цели перед героем. В цифре основной атаки не учтены этот удар, извлечение проколов и рывки теней.',
     style=='repeat' and '«Крещендо II» для неподвижной цели. Если повторные рывки часто промахиваются, смените его на «Быстрые атаки II».' or '«Быстрые атаки II» позволяют играть без повторного завершающего удара.',
     id=='MM-01B' and 'Оставляйте больше 35% маны.' or 'В шлем вставлена большая руна вдохновения. Без неё запас ниже 20 маны/с при полной нагрузке.',
     'Это отдельная проверка PoB. В бою проверьте, как часто клинок попадает.',
   },'\n\n'))
   m=select(main,1,1)
   local exp={level=90,className=id=='MM-01B' and 'Witch' or 'Sorceress',
       ascendClassName=id=='MM-01B' and 'Lich' or 'Chronomancer',
       mainSkill=main,points={ordinary=110,ascendancy=8},metrics={}}
   for _,k in ipairs({'TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved'}) do exp.metrics[k]=m[k] end
   write('/out/'..file,assert(build:SaveDB(file)))
   table.insert(audit,{id=tag,path='/out/'..file,expected=exp})
   write('/out/audit-inputs.json',json.encode(audit))
   row.file=file
  end
  table.insert(rows,row)
  print('CASE',id,style,runes,n,json.encode(row))
  write('/out/probe.json',json.encode(rows))
 end
end
]==]
f:close();assert(loadstring(body))()
