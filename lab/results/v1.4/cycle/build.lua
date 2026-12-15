-- Run headless in PoB src with the repository mounted at /lab, writable scratch /out.
local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
local resource=dofile('/lab/lab/dagger-resource-v12.lua')
local root='/lab/lab/results/'
local audit,all={},{}
local main='Shadow Assault'
for _,id in ipairs({'MM-01B','MM-02A'}) do
 for _,profile in ipairs({'simple','manual','aura'}) do
  local p=({simple='v1.2/profiles/'..id..'-practical90.xml',
            manual='v1.3/profiles/'..id..'-practical90-manual.xml',
            aura='v1.4/auto/'..id..'-practical90-aura.xml'})[profile]
  local tag=id..'-'..profile
  newBuild()
  loadBuildFromXML(read(root..p),tag)
  frame()
  local original=select(main)
  local base=select(main,2)
  local supports={'Brutality II','Chaos Attunement','Close Combat II','Crescendo II','Rapid Attacks II'}
  if id=='MM-02A' then supports[1]='Efficiency II' end
  select(main)
  local m,ok=setSupports(main,supports)
  assert(ok,tag)
  assert(valid(m),tag)
  local dash=select(main,2)
  local r=resource(build,select,group,id)
  if profile=='manual' then
   local curse=select('Despair')
   local recast=.9*curse.Duration
   local cost=curse.ManaCost
   r.events[#r.events+1]={name='Despair',cost=cost,period=recast,uses=1}
   r.boundActions[#r.boundActions+1]='Despair'
   r.netAfterUtility=r.netAfterUtility-cost/recast
   r.addedUtilityCostPerSecond=r.addedUtilityCostPerSecond+cost/recast
   r.burstCost=r.burstCost+cost
   r.manaAfterZeroRecoveryBurst=r.manaAfterZeroRecoveryBurst-cost
   r.valid=r.valid and r.netAfterUtility>=20 and r.manaAfterZeroRecoveryBurst>(r.conduitThreshold or 0)
  end
  print(tag,m.TotalDPS,m.Speed,r.netAfterUtility,r.manaAfterZeroRecoveryBurst,r.valid)
  local specific={
   simple='Без проклятия. Основной комплект сохраняет здоровье и освобождает кнопку.',
   manual='«Отчаяние» применяйте перед длинной уязвимой фазой. На коротком окне можно пропустить. Поддержка сокращает задержку срабатывания вдвое. Дождитесь проклятия на цели.',
   aura='Вложите «Отчаяние» в «Богохульство». Оба камня 20-го уровня с качеством 20%. Нагрудник меняет +237 к максимуму здоровья на +59 к Духу. На дистанции проклятие исчезнет. '..(id=='MM-02A' and 'Добавьте поддержку «Возвышенное проклятие».' or '«Возвышенное проклятие» не помещается по Духу.'),
  }
  local notes=table.concat({
   'Маги ближнего боя 1.4 · '..id..' · 90-й уровень · парные кинжалы',
   '«Нападение из тени» с поддержкой «Крещендо II». Удерживайте до четвёртого удара, если безопасно. Третий и четвёртый удары завершают серию и вызывают рывки теней.',
   specific[profile],
   'На группах используйте «Клинок ночи». Оставьте «Покров» для ухода или быстрого возвращения к боссу. Когда уже есть 100 славы и тьма, включите «Затмение» перед серией.',
   id=='MM-01B' and 'Удерживайте ману выше 35%, чтобы сохранить усиление лича.' or '«Временной разрыв» оставьте для опасной фазы. Следите за требованием силы.',
   'Число урона в калькуляторе отражает одну часть атаки и скорость первых двух ударов. Дополнительные попадания, выживание теней и движение цели разобраны в таблице сценариев.',
   'Нужно 110 очков дерева и 8 очков Восхождения. Сильные редкие вещи. Бонусы Великой экспедиции не заложены.',
  },'\n\n')
  build.notesTab.controls.edit:SetText(notes)
  m=select(main)
  local file=tag..'.xml'
  local exp={level=90,className=(id=='MM-01B' and 'Witch' or 'Sorceress'),ascendClassName=(id=='MM-01B' and 'Lich' or 'Chronomancer'),mainSkill=main,points={ordinary=110,ascendancy=8},metrics={}}
  for _,k in ipairs({'TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved'}) do exp.metrics[k]=m[k] end
  write('/out/'..file,assert(build:SaveDB(file)))
  audit[#audit+1]={id=tag,path='/out/'..file,expected=exp}
  all[#all+1]={id=id,profile=profile,source=p,metrics=m,shade=dash,reference=original,referenceShade=base,resource=r,supports=supports}
  write('/out/audit-inputs.json',json.encode(audit))
  write('/out/finalstats.json',json.encode(all))
 end
end
]==]
f:close()
assert(loadstring(body))()
