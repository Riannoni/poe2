local function slurp(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local input=slurp('/lab/lab/common-v06.lua')
local metric=assert(slurp('/lab/lab/results/v1.5/cycle/rage.lua'):match('(local function metric.-)local resource='))
local body=[=[
local main,bolt='Shadow Assault','Lightning Bolt'
local rows,audit={},{}
for _,id in ipairs({'MM-01B','MM-02A'}) do
 local lich=id=='MM-01B'
 newBuild();loadBuildFromXML(read('/out/'..id..'-top.xml'),id);frame()
 local _,applied=setSupports(bolt,{'Lightning Mastery','Concentrated Area','Elemental Focus','Controlled Destruction','Elemental Penetration'})
 assert(applied)
 local b=select(bolt)
 local boltDmg=metric(bolt)
 local night=metric('Blade of Night')
 local sh=metric('Shroud')
 local kn=metric('Ethereal Knives')
 local extra=(sh.ManaCost+2*kn.ManaCost)/sh.Cooldown+night.ManaCost/6
 local burst=sh.ManaCost+2*kn.ManaCost+night.ManaCost
 for _,a in ipairs({{'Temporal Rift',1},{'Convalescence',2}}) do
  local _,g=group(a[1])
  if g and g.enabled~=false then
    local x=metric(a[1],a[2]);extra=extra+(x.ManaCost or 0)/(x.Cooldown or 30);burst=burst+(x.ManaCost or 0)
  end
 end
 for _,tag in ipairs({'choir1','choir2','storm1','storm2','ref'}) do
    local quick=tag:sub(-1)=='1'
    local rage=tag:find('storm') or tag=='ref'
    local gems={'Brutality II','Chaos Attunement','Close Combat II',rage and 'Rage III' or 'Pinpoint Critical'}
    if tag~='ref' then gems[5]=quick and 'Rapid Attacks II' or 'Crescendo II' end
    local m,ok=setSupports(main,gems)
    local c,v=config()
    local samples={}
    for _,n in ipairs(rage and {0,5,10,15,20,25,30} or {0}) do
      v.multiplierRage=n>0 and n or nil;c:BuildModList()
      local a=metric(main,1);local z=metric(main,2)
      table.insert(samples,{n=n,hand=a.AverageDamage,shade=z.AverageDamage,speed=a.Speed,dash=z.Speed,hit=a.HitChance,crit=a.CritChance,lightning=boltDmg.AverageDamage})
    end
    v.multiplierRage=nil;c:BuildModList()
    m=select(main,1,1)
    local net=m.netNoLeech-extra-(b.ManaPerSecondCost or 0)
    local after=m.ManaUnreserved-m.ManaCost-burst
    local good=ok and valid(m) and net>=20 and after>(lich and .35*m.Mana or 0)
    table.insert(rows,{id=id,tag=tag,valid=good,net=net,burst=after,supports=gems,samples=samples})
    if good and tag~='ref' then
      local file=id..'-'..tag..'.xml'
      build.notesTab.controls.edit:SetText(table.concat({
      'Кинжал и фокус 1.7 · '..id..' · 90 уровень · «Хор бури»',
      'Удерживайте «Нападение из тени», заканчивая серии. Не выходите из радиуса «Отчаяния». Критические удары вызывают «Удар грома». Проходящие мимо цели молнии не дают урона.',
      rage and '«Свирепость III» вместо «Точечных критических ударов». В PoB при входе ресурс равен нулю.' or '«Точечные критические удары» для частого запуска молнии.',
      lich and 'Оставляйте больше 35% маны.' or 'Три большие руны вдохновения в шлеме, перчатках и сапогах.',
      'Без «Мрачной сделки» и «Затмения». Сравнение с редким амулетом и условия расчёта в lab/results/v1.7/dagger.',
      },'\n\n'))
      m=select(main,1,1)
      local exp={level=90,className=lich and 'Witch' or 'Sorceress',ascendClassName=lich and 'Lich' or 'Chronomancer',
                 mainSkill=main,points={ordinary=110,ascendancy=8},metrics={}}
      for _,k in ipairs({'TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved'}) do exp.metrics[k]=m[k] end
      write('/out/'..file,assert(build:SaveDB(file)))
      table.insert(audit,{id=id..'-'..tag,path='/out/'..file,expected=exp})
    end
    write('/out/choir.json',json.encode(rows));write('/out/audit-inputs.json',json.encode(audit))
 end
end
]=]
assert(loadstring(input..'\n'..metric..'\n'..body))()
