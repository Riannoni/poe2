-- Regenerate two level-90 focus exports. Run in pinned PoB src.
local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
local resource=dofile('/lab/lab/dagger-resource-v12.lua')
local root='/lab/lab/results/v1.4/'
local archive=json.decode(read('/out/trials.json'))
local audit,all={},{}
local main='Shadow Assault'
for _,id in ipairs({'MM-01B','MM-02A'}) do
 local lich=id=='MM-01B'
 local p=lich and (root..'solo/MM-01B-better18.xml') or '/out/MM-02A-focus.xml'
 local test=archive[id..'-focus']
 local key=lich and 'r4' or 'fast'
 local trial=assert(test.trials[key])
 assert(trial.ok and trial.valid)
 newBuild()
 loadBuildFromXML(read(p),id)
 frame()
 local m,ok=setSupports(main,trial.supports)
 assert(ok and valid(m),id)
 assert(math.abs(m.TotalDPS-trial.strike.TotalDPS)<.001)
 local dash=select(main,2)
 assert(math.abs(dash.AverageDamage-trial.shade.AverageDamage)<.001)
 local r=resource(build,select,group,id)
 assert(r.valid and math.abs(r.netAfterUtility-trial.net)<.001)
 local notes=table.concat({
   'Маги ближнего боя 1.5 · '..id..' · 90-й уровень · один кинжал и фокус',
   'Комплект использует один кинжал и нагрудник с торгов. Свойства остальных вещей заданы в модели. «Корона глаз» и «Нить света» обязательны для такого расчёта.',
   'Включите «Богохульство» с «Отчаянием» 18-го уровня. Убедитесь, что резерв проходит, а босс находится рядом. В этом варианте свободна только одна единица Духа.',
   lich and '«Нападение из тени» с «Крещендо II» вместо «Быстрых атак II». Дайте пройти обоим завершающим ударам, если это безопасно. Если повторные рывки не попадают, верните «Быстрые атаки II».' or '«Нападение из тени» с «Быстрыми атаками II» вместо «Эффективности II». Удерживайте три удара, если безопасно. Если не хватает маны, верните «Эффективность II».',
   'Против группы подойдёт «Клинок ночи». Приберегите «Покров» для выхода из опасной зоны. «Затмение» расходует 100 славы и требует тьмы. В основной расчёт оно не входит.',
   lich and 'Сохраняйте больше 35% маны. В PoB видна скорость начала серии. Повторы и урон теней разобраны отдельно.' or '«Временной разрыв» приберегите для сильного удара. Вклад осколков и урон теней разобраны отдельно от прямого удара.',
   'Нужно 110 очков дерева и 8 очков Восхождения. Выбор наград сохранён из маршрута на 90-й уровень.',
 },'\n\n')
 build.notesTab.controls.edit:SetText(notes)
 m=select(main)
 local file=id..'-focus18.xml'
 local exp={level=90,className=lich and 'Witch' or 'Sorceress',ascendClassName=lich and 'Lich' or 'Chronomancer',
            mainSkill=main,points={ordinary=110,ascendancy=8},metrics={}}
 for _,k in ipairs({'TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved'}) do exp.metrics[k]=m[k] end
 write('/out/'..file,assert(build:SaveDB(file)))
 audit[#audit+1]={id=id,path='/out/'..file,expected=exp}
 all[#all+1]={id=id,file=file,profile=key,metrics=m,shade=dash,resource=r,supports=trial.supports}
 print('FINAL',id,m.TotalDPS,r.netAfterUtility,m.SpiritUnreserved,m.PhysicalMaximumHitTaken)
end
write('/out/audit-inputs.json',json.encode(audit))
write('/out/finalstats.json',json.encode(all))
]==]
f:close()
assert(loadstring(body))()
