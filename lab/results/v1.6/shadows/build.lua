local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
local resource=dofile('/lab/lab/dagger-resource-v12.lua')
local rows,audit={},{}
local main='Shadow Assault'
for _,id in ipairs({'MM-01B','MM-02A'}) do
 local root='/lab/lab/results/v1.5/cycle/'
 local lich=id=='MM-01B'
 for _,tag in ipairs(lich and {'strong','explode','fast'} or {'strong','explode'}) do
   local src=not lich and tag=='explode' and '/out/crown.xml' or root..id..'-focus18.xml'
   newBuild();loadBuildFromXML(read(src),id);frame()
   local gems={'Brutality II','Chaos Attunement','Close Combat II',lich and 'Crescendo II' or 'Rapid Attacks II'}
   local names={strong='Resilient Shades II',explode='Volatile Shades',fast='Rapid Attacks II'}
   local suffix={strong='Стойкие тени II',explode='Нестабильные тени',fast='Быстрые атаки II'}
   table.insert(gems,names[tag])
   local m,ok=setSupports(main,gems)
   local effects={}
   local _,g=group(main)
   for i,x in ipairs(g.displaySkillList) do
     local ge=x.activeEffect.grantedEffect
     local u=select(main,i)
     effects[ge.name]={average=u.AverageDamage,speed=u.Speed,level=x.activeEffect.level,cost=u.ManaCost}
   end
   local r=resource(build,select,group,id)
   print('CASE',id,tag,ok,valid(m),r.valid,r.netAfterUtility,m.TotalDPS,m.PhysicalMaximumHitTaken,m.ManaRegenRecovery)
   if ok and valid(m) and r.valid then
     local file=id..'-'..tag..'.xml'
     local notes=table.concat({
       'Маги ближнего боя 1.6 · '..id..' · кинжал и фокус · уровень 90',
       'После открытия пятого гнезда «Нападения из тени» добавьте «'..suffix[tag]..'». Сохраните четыре исходные поддержки, включая '..(lich and '«Крещендо II».' or '«Быстрые атаки II».'),
       tag=='strong' and 'Тени от завершающего удара получают на 50% больше здоровья и +30% ко всем сопротивлениям стихиям. Это не защищает самого героя.' or tag=='fast' and 'Ускоренная серия создаёт больше возможностей для рывков. При постоянном движении босса проверьте, успевают ли они попадать.' or 'При гибели тени взрыв может поразить находящегося рядом врага. Радиус 1,6 м. Вытеснение старой тени и истечение срока не считаем гарантированными взрывами.',
       'На группе используйте «Клинок ночи». На боссе удерживайте «Нападение из тени», позволяя закончить серию. «Покров» оставьте для защиты или входа в завершающий удар. Нажатия для создания тени после серии не нужны.',
       'Для ауры поместите «Отчаяние» в «Богохульство». Нужны нагрудник на 52 духа, «Корона глаз» и «Нить света» на 12%. Свободен 1 дух. Вне радиуса ауры проклятие не действует.',
       lich and 'Оставляйте больше 35% маны. Если вторая волна обычно не попадает, сравните с обычной связкой без «Крещендо II».' or (tag=='explode' and 'В шлем и перчатки поставьте по одной «Большой руне вдохновения». Если не хватает маны, уберите «Нестабильные тени».' or 'Сравните запас маны после серии. При необходимости уберите ускорение и верните «Эффективность II».'),
       'В цифре основной атаки не учтены рывки и возможные взрывы. Дерево и постоянные награды соответствуют исходному профилю 1.5.',
     },'\n\n')
     build.notesTab.controls.edit:SetText(notes)
     m=select(main,1,1)
     local exp={level=90,className=lich and 'Witch' or 'Sorceress',ascendClassName=lich and 'Lich' or 'Chronomancer',
                mainSkill=main,points={ordinary=110,ascendancy=8},metrics={}}
     for _,k in ipairs({'TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved'}) do exp.metrics[k]=m[k] end
     write('/out/'..file,assert(build:SaveDB(file)))
     table.insert(audit,{id=id..'-'..tag,path='/out/'..file,expected=exp})
     table.insert(rows,{id=id,file=file,profile=tag,metrics=m,effects=effects,resource=r,supports=gems})
   end
   write('/out/finalstats.json',json.encode(rows))
   write('/out/audit-inputs.json',json.encode(audit))
 end
end
]==]
f:close();assert(loadstring(body))()
