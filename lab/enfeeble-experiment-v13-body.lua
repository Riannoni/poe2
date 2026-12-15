local patch=dofile('/lab/lab/patches/enfeeble-v026-opt-in.lua')
local engine='3d6df1a6600976d50131baa5698e606f31e51db5'
local function metricsWithEnemy()
 local m=rawMetrics();m.enemyDamageMore=build.calcsTab.mainEnv.enemy.modDB:More(nil,'Damage');return m
end
for _,id in ipairs({'MM-03B','MM-06B','MM-07B'}) do
 local ok,err=xpcall(function()
  local mode='practical90';local main='Charged Slash'
  loadBuildFromXML(read('/out/input/'..id..'-'..mode..'.xml'),id..' base');frame();select(main)
  local before=metricsWithEnemy();local baseResource=resourceSword(build,select,group,id)
  local body=bodySpirit(false)
  local curse=makeCurse('Blasphemy','Enfeeble',{},0)
  local req=requirements(main);select(main)
  local stock=metricsWithEnemy();local resources=resourceSword(build,select,group,id)
  local draft=assert(build:SaveDB('enfeeble-experiment-memory.xml'))
  local restore,proof=patch.apply(data,engine)
  loadBuildFromXML(draft,id..' corrected');frame();select(main)
  local corrected=metricsWithEnemy()
  restore()
  loadBuildFromXML(draft,id..' restored');frame();select(main)
  local restored=metricsWithEnemy();local restoreMismatches={}
  for k,v in pairs(stock) do if type(v)=='number' and type(restored[k])=='number' and math.abs(v-restored[k])>1e-6 then restoreMismatches[#restoreMismatches+1]={key=k,before=v,restored=restored[k]} end end
  assert(#restoreMismatches==0,'model restore did not reproduce stock metrics')
  local restoreFinal=patch.apply(data,engine)
  loadBuildFromXML(draft,id..' corrected final');frame();select(main)
  local filename=id..'-practical90-enfeeble-corrected.xml'
  local notes=table.concat({
   'MELEE MAGES v1.3 | '..id..' | Эксперимент: автоматическая «Слабость».',
   'ОТДЕЛЬНАЯ ИСПРАВЛЕННАЯ МОДЕЛЬ, НЕ ШТАТНЫЙ PoB v0.26. Не включается в общий рейтинг проверенных штатным движком профилей и не является безусловной рекомендацией.',
   'Обычный закреплённый движок ошибочно исключает уникальных врагов из эффекта «Слабости». Используется явное временное исправление enfeeble-v026-opt-in.lua: удалено только старое условие Unique neg=true. Все остальные правила проклятий, штраф уникального врага и округление оставлены нативными.',
   'Первичный источник: https://www.pathofexile.com/forum/view-thread/3826682 — изменения Enfeeble и общей эффективности проклятий на редких/уникальных врагах. Уровень камня 20, качество 0.',
   '«Слабость» действует автоматически внутри «Богохульства». Дополнительная боевая кнопка и периодическая трата маны не требуются. Эффект существует только пока цель действительно находится в области ауры; дальность и иммунитеты необходимо учитывать в игре.',
   'Для оплаты Духа обычный плоский префикс здоровья нагрудника заменён на обычный префикс Духа. Прежние здоровье и Дух нельзя суммировать. Herald of Thunder и Vitality I сохранены.',
   string.format('Модельные показатели: физический максимальный удар основы %.0f; с новой вещью в штатном движке %.0f; в исправленной модели %.0f. Дух свободно %.0f; остаток маны полной панели %.2f/с.',before.PhysicalMaximumHitTaken,stock.PhysicalMaximumHitTaken,corrected.PhysicalMaximumHitTaken,corrected.SpiritUnreserved,resources.netAfterUtility),
   'Урон Charged Slash не равен урону полной ротации. Модельный максимальный удар не является гарантией выживания или измерением игрового боя.',
   'Проведены отдельные проверки: штатная модель, временное исправление, восстановление исходной модели и свежий повторный импорт с явно включённым исправлением. Исходные файлы движка и профили v1.2 не изменены.',
   'Доказательства и точные ограничения: lab/results/v1.3/experiments/README.md. При импорте в обычный PoB численные показатели защиты из исправленной модели не воспроизведутся.'
  },'\n')
  build.notesTab.controls.edit:SetText(notes);select(main)
  local final=metricsWithEnemy();write('/out/'..filename,assert(build:SaveDB(filename)))
  auditManifest(id..'/practical90-enfeeble-corrected',filename,main,final)
  restoreFinal()
  local reasons={};if not req.ok then for _,p in ipairs(req.problems) do reasons[#reasons+1]=p end end
  if final.SpiritUnreserved<0 then reasons[#reasons+1]='Недостаточно Духа' end
  if resources.netAfterUtility<20 then reasons[#reasons+1]='Остаток маны полной панели меньше 20/с' end
  if not curse.isAura or curse.triggeredBy~='SupportBlasphemyPlayer' then reasons[#reasons+1]='Нет подтверждённой ауры Богохульства' end
  rows[#rows+1]={id=id,baseProfile=mode,profile='practical90-enfeeble-corrected',file=filename,model='corrected-enfeeble-opt-in',proof=proof,
   before=before,stockSameGear=stock,corrected=corrected,restored=restored,restoreMismatches=restoreMismatches,
   bodyPrefix=body,curse=curse,requirements=req,baseResource=baseResource,resourceStress=resources,
   enemyDamageMultiplierRatio=corrected.enemyDamageMore/stock.enemyDamageMore,
   physicalMaxHitRatioVsBase=corrected.PhysicalMaximumHitTaken/before.PhysicalMaximumHitTaken,
   physicalMaxHitRatioSameGear=corrected.PhysicalMaximumHitTaken/stock.PhysicalMaximumHitTaken,
   componentDamageRatio=corrected.TotalDPS/before.TotalDPS,legalityProblems=reasons,notesRU=notes}
  write('/out/enfeeble-experiment-progress-v13.json',json.encode({results=rows,errors=errors},{indent=true})..'\n')
  print('ENFEEBLE_CORRECTED',id,stock.enemyDamageMore,corrected.enemyDamageMore,stock.PhysicalMaximumHitTaken,corrected.PhysicalMaximumHitTaken,resources.netAfterUtility)
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=id,error=err};print('ENFEEBLE_ERROR',id,tostring(err)) end
end
write('/out/enfeeble-experiment-v13.json',json.encode({engineCommit=engine,model='corrected-enfeeble-opt-in',results=rows,errors=errors},{indent=true})..'\n')
write('/out/enfeeble-audit-inputs-v13.json',json.encode(audits,{indent=true})..'\n')
if #errors>0 then os.exit(1) end
