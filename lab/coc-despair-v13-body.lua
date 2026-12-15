local id='MM-01B';local mode='ideal100';local main='Shadow Assault'
loadBuildFromXML(read('/out/input/MM-01B-ideal100.xml'),'paid CoC Despair');frame();select(main)
local before=rawMetrics();local baseResource=resourceDagger(build,select,group,id)
local body=bodySpirit(true)
-- The default attack is not part of this build's declared combat panel.
-- Disable its calculation group through the normal saved PoB skill state;
-- otherwise hitEnergy picks a continuous default-attack source for free.
deactivate('Dagger Stab')
local curse=makeCurse('Cast on Critical','Despair',{'Efficiency II','Prolonged Duration II','Heightened Curse','Focused Curse'},20)
local req=requirements(main);select(main)
local after=rawMetrics();local resources=resourceDagger(build,select,group,id);local cm=curse.metrics
local trigger=curse.triggeredBy=='SupportMetaCastOnCritPlayer' and (cm.SkillTriggerRate or 0)>0 and (cm.EnergyPerSecond or 0)>0
resources.basePanelNet=resources.netAfterUtility
resources.curseAdditionalManaPerSecond=trigger and (cm.ManaPerSecondCost or 0) or 0
resources.netAfterUtility=resources.netAfterUtility-resources.curseAdditionalManaPerSecond
resources.curseOpeningCost=cm.ManaCost or 0
resources.burstCost=resources.burstCost+resources.curseOpeningCost
resources.manaAfterZeroRecoveryBurst=resources.availableMana-resources.burstCost
local reasons={}
if not req.ok then for _,r in ipairs(req.problems) do reasons[#reasons+1]=r end end
if not curse.compatible then reasons[#reasons+1]='Одна или несколько поддержек не применились нативно' end
if not trigger then reasons[#reasons+1]='Нативные источник энергии/частота срабатывания не подтверждены; ручное заклинание не считается автоматизацией' end
if (curse.infoMessage or ''):find('Dagger Stab',1,true) then reasons[#reasons+1]='Источник не принадлежит заявленной боевой панели' end
if after.SpiritUnreserved<0 then reasons[#reasons+1]='Недостаточно Духа' end
if resources.netAfterUtility<20 then reasons[#reasons+1]='Полный баланс маны меньше20/с' end
if resources.manaAfterZeroRecoveryBurst<0 or resources.manaAfterZeroRecoveryBurst<=(resources.conduitThreshold or -1) then reasons[#reasons+1]='Недостаточный запас начального применения для Проводника некромантии' end
local rate=cm.SkillTriggerRate or 0;local energy=cm.EnergyPerSecond or 0
local fill=energy>0 and (cm.MaxEnergy or 0)/energy or nil
local period=rate>0 and 1/rate or nil
local filename='MM-01B-ideal100-coc.xml'
local notes=table.concat({
 'Маги ближнего боя v1.3 | MM-01B | уровень 100 | автоматическое «Отчаяние» при критическом попадании.',
 'Отдельный условный вариант. «Отчаяние» связано с «Сотворением чар при критическом попадании». Для его оплаты обычный префикс здоровья нагрудника заменён на обычный префикс +61 духа; это не бесплатная добавка к старой вещи.',
 'Поддержки: «Эффективность II», «Продление II», «Возвышенное проклятие», «Наведённое проклятие». Совместимость и реальное применение проверяются нативно.',
 string.format('Компонент умения «Нападение из тени»: %.2f → %.2f. Это не полный урон ротации со всеми тенями и «Затмением». Энергетический щит: %.0f → %.0f. Физический максимальный удар: %.0f → %.0f.',before.TotalDPS,after.TotalDPS,before.EnergyShield,after.EnergyShield,before.PhysicalMaximumHitTaken,after.PhysicalMaximumHitTaken),
 string.format('Свободный дух: %.0f. Полный остаток маны с учётом автоматического проклятия: %.2f/с. Цена одного срабатывания: %.0f маны.',after.SpiritUnreserved,resources.netAfterUtility,cm.ManaCost or 0),
 string.format('Нативная частота проклятия: %.5f/с; накопление энергии: %.5f/с; требуется энергии: %.0f. Это оценка движка для выбранного источника, а не измеренное непрерывное действие в бою.',rate,energy,cm.MaxEnergy or 0),
 'При отсутствии критических попаданий проклятие не срабатывает. Нельзя считать его активным с первой секунды босса, во время неуязвимости или пока источник не атакует. Снимок урона предполагает, что проклятие уже действительно наложено и достигло цели.',
 'Обычная атака не входит в боевую панель и отключена как источник расчёта. Нельзя приписывать проклятию энергию от непрерывных обычных ударов, которые персонаж не выполняет.',
 'Потеря здоровья и связанного восстановления от изменения нагрудника учтена. «Проводник некромантии» требует сохранения маны выше35%; начальный набор действий проверяется без зачёта восстановления и без флаконов.',
 'Существующие постоянные эффекты и остальные слоты основы сохраняются. Дополнительная боевая кнопка проклятия не требуется. Наличие модели энергии не доказывает идеальное покрытие проклятием в полной ротации.',
 'Движок PoB-PoE2: версия кода 3d6df1a6600976d50131baa5698e606f31e51db5. Финальный файл после этих заметок требует отдельного свежего нативного импорта. Доказательства: lab/results/v1.3/experiments/README.md.'
},'\n')
build.notesTab.controls.edit:SetText(notes);select(main)
write('/out/'..filename,assert(build:SaveDB(filename)))
auditManifest(id..'/ideal100-coc',filename,main,after)
local selectedInputs={{id=id,mode='ideal100-coc',baseProfile='ideal100',path='/out/'..filename,main=main}}
loadBuildFromXML(read('/out/input/MM-01B-aura100.xml'),'existing level100 aura');frame();select(main)
local existingAura=rawMetrics();local existingAuraResource=resourceDagger(build,select,group,id)
local result={id=id,baseProfile=mode,newProfileId='ideal100-coc',file=filename,before=before,after=after,existingAura=existingAura,existingAuraResource=existingAuraResource,
 bodyPrefix=body,curse=curse,requirements=req,baseResource=baseResource,resourceStress=resources,nativeTriggerConfirmed=trigger,
 sourceControl={disabledDefaultAttack='Dagger Stab',method='saved native socketGroup enabled=false; engine unchanged'},
 estimatedInitialEnergyFillSeconds=fill,estimatedMeanTriggerPeriod=period,curseDuration=cm.Duration,
 componentRatioVsBase=after.TotalDPS/before.TotalDPS,componentRatioVsExistingAura=after.TotalDPS/existingAura.TotalDPS,
 physicalMaxHitRatioVsBase=after.PhysicalMaximumHitTaken/before.PhysicalMaximumHitTaken,
 physicalMaxHitRatioVsExistingAura=after.PhysicalMaximumHitTaken/existingAura.PhysicalMaximumHitTaken,
 acceptedPreaudit=#reasons==0,rejectionReasons=reasons,notesRU=notes}
write('/out/coc-despair-v13.json',json.encode({engineCommit='3d6df1a6600976d50131baa5698e606f31e51db5',results={result},errors={}},{indent=true})..'\n')
write('/out/selected-audit-inputs-v13.json',json.encode(audits,{indent=true})..'\n')
write('/out/selected-inputs-v13.json',json.encode(selectedInputs,{indent=true})..'\n')
print('COC_DESPAIR13',result.acceptedPreaudit,after.TotalDPS,after.SpiritUnreserved,resources.netAfterUtility,curse.infoMessage,rate,energy,table.concat(reasons,'; '))
