local function slurp(p) local f=assert(io.open(p));local x=f:read("*a");f:close();return x end
local input=slurp('/lab/lab/common-v06.lua')
local metric=assert(slurp('/lab/lab/results/v1.5/cycle/rage.lua'):match('(local function metric.-)local resource='))
local body=[=[
local resource=dofile('/lab/lab/dagger-resource-v12.lua')
local rows,audit={},{}
local main='Shadow Assault'
for _,id in ipairs({'MM-01B','MM-02A'}) do
 local lich=id=='MM-01B'
 newBuild();loadBuildFromXML(read(lich and '/lab/lab/results/v1.5/cycle/MM-01B-focus18.xml' or '/out/runes.xml'),id);frame()
 local _,bargain=group("Grim Bargain");bargain.enabled=false;frame()
 local r,d,b='Rapid Attacks II','Crescendo II','Brutality II'
 for _,spec in ipairs({{'rush',b,r},{'echo',b,d},{'twin',r,d},{'slow',b},{'pin',r,'Impaling Blade III'},{'pin2',d,'Impaling Blade III'},{'bomb',r,'Volatile Shades'},{'bomb2',d,'Volatile Shades'}}) do
   local tag=spec[1]
   local gems={'Chaos Attunement','Close Combat II','Rage III',spec[2],spec[3]}
   local m,ok=setSupports(main,gems)
   local c,v=config()
   local samples={}
   for _,n in ipairs({0,5,10,15,20,25,30}) do
    v.multiplierRage=n>0 and n or nil;c:BuildModList()
    local a=metric(main,1);local z=metric(main,2)
    assert(z.effect=='Shade Dash')
    local _,g=group(main)
    local extra=g.displaySkillList[3] and metric(main,3) or {}
    table.insert(samples,{n=n,hand=a.AverageDamage,shade=z.AverageDamage,speed=a.Speed,dash=z.Speed,hit=a.HitChance,extra=extra.effect,damage=extra.AverageDamage,cd=extra.Cooldown})
   end
   v.multiplierRage=nil;c:BuildModList()
   local res=resource(build,select,group,id)
   m=select(main,1,1)
   local good=ok and valid(m) and res.valid
   print('CASE',id,tag,good,m.TotalDPS,res.netAfterUtility)
   table.insert(rows,{id=id,tag=tag,valid=good,net=res.netAfterUtility,burst=res.manaAfterZeroRecoveryBurst,supports=gems,samples=samples})
   if good and (tag=='rush' or tag=='echo' or tag=='twin' or tag=='pin' or tag=='pin2' or tag=='bomb' or tag=='bomb2') then
     local file=id..'-'..tag..'.xml'
     build.notesTab.controls.edit:SetText(table.concat({
     'Кинжал и фокус 1.7 · '..id..' · 90 уровень · эксперимент с свирепостью',
     'Удерживайте «Нападение из тени», заканчивая серии. Первая цель должна пережить разгон свирепости. В расчёте нет предварительных зарядов, «Покрова» и «Затмения». «Мрачная сделка» отключена для уменьшения конкуренции тьмы со свирепостью.',
     tag=='rush' and 'Быстрые атаки с одним завершающим ударом.' or tag=='echo' and 'Повтор с «Крещендо II». Проверьте долю попаданий второй волны.' or 'Проверьте дополнительную поддержку в основной атаке. Для неё освобождено место «Жестокости II».',
     lich and 'Оставляйте больше 35% маны.' or 'Три большие руны вдохновения в шлеме, перчатках и сапогах.',
     'В PoB свирепость при входе равна нулю. Проверьте её прирост и попадания теней в игре. Для сравнения см. таблицы в lab/results/v1.7/dagger.',
     },'\n\n'))
     m=select(main,1,1)
     local exp={level=90,className=lich and 'Witch' or 'Sorceress',ascendClassName=lich and 'Lich' or 'Chronomancer',
                mainSkill=main,points={ordinary=110,ascendancy=8},metrics={}}
     for _,k in ipairs({'TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved'}) do exp.metrics[k]=m[k] end
     write('/out/'..file,assert(build:SaveDB(file)))
     table.insert(audit,{id=id..'-'..tag,path='/out/'..file,expected=exp})
   end
   write('/out/rows.json',json.encode(rows));write('/out/audit-inputs.json',json.encode(audit))
 end
end
]=]
assert(loadstring(input..'\n'..metric..'\n'..body))()
