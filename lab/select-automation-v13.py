#!/usr/bin/env python3
"""Select seven explicit alternatives, write Russian Notes, then require fresh audit."""
import copy,json,re,sys
from xml.sax.saxutils import escape
from pathlib import Path
out=Path(sys.argv[1]);source_audit=Path(sys.argv[2])
source={r['id']:r for r in json.loads(source_audit.read_text())}
report=json.loads((out/'automation-transfer-v13-progress.json').read_text())
choices=[('MM-01B','practical90','manual-offense','practical90-manual'),('MM-01B','practical90','aura-offense-body-spirit','practical90-auto'),('MM-02A','practical90','manual-offense','practical90-manual'),('MM-02A','practical90','aura-offense-body-spirit','practical90-auto'),('MM-01B','ideal100','manual-offense','ideal100-manual'),('MM-02A','ideal100','aura-offense-body-spirit','ideal100-auto'),('MM-02A','ideal100','manual-offense','ideal100-manual')]
selected=[];audit=[];evidence=[]
for build,base,case,mode in choices:
    row=next(r for r in report['results'] if (r['id'],r['mode'],r['case'])==(build,base,case))
    assert row['acceptedPreaudit'] and not row['rejectionReasons']
    automatic=mode.endswith('-auto');filename=f'{build}-{mode}.xml'
    xml=(out/row['file']).read_text()
    after=row['after'];before=row['before'];resource=row['resourceStress'];curse=row['curse']['metrics']
    title='Автоматическое проклятие Despair' if automatic else 'Ручное проклятие Despair'
    lines=[f'MELEE MAGES v1.3 | {build} | {mode}',title+'. Основа: v1.2 '+base+'.',
        'Условный дополнительный вариант. Сохраняет класс, оружие и дерево основы; не объявляется глобальным максимумом или измеренным игровым уроном.',
        f"Компонент Shadow Assault: {before['TotalDPS']:.2f} → {after['TotalDPS']:.2f}. Это не суммарный урон ротации со всеми тенями и Eclipse.",
        f"Energy Shield: {before['EnergyShield']:.0f} → {after['EnergyShield']:.0f}; расчётный физический максимальный удар: {before['PhysicalMaximumHitTaken']:.0f} → {after['PhysicalMaximumHitTaken']:.0f}.",
        f"Свободный Spirit: {after['SpiritUnreserved']:.0f}. Остаток маны в консервативном расчёте полной панели: {resource['netAfterUtility']:.2f}/с."]
    if automatic:
        lines += ['Despair находится внутри Blasphemy и действует автоматически как аура; дополнительная боевая кнопка и повторная трата маны не требуются. Цель должна реально находиться в области ауры. Эффект слабее ручного проклятия.',
          'Цена варианта: обычный префикс плоского здоровья на нагруднике заменён на обычный префикс Spirit. Потеря здоровья и связанного восстановления уже учтена в показателях. Не прибавлять этот Spirit поверх прежней вещи.',
          f"Аффикс Spirit: {row['bodyPrefix']['affixId']}; уровень аффикса {row['bodyPrefix']['affixLevel']}. Сравнение не устанавливает одинаковую рыночную стоимость вещей."]
    else:
        lines += [f"Добавлена одна кнопка Despair. Цена одного применения: {curse['ManaCost']:.0f} маны; время применения {curse['Time']:.3f} с; задержка проклятия {curse['CurseDelay']:.3f} с; длительность {curse['Duration']:.3f} с.",
          f"Расчёт расхода предусматривает повторное применение раз в {row['manualRefreshPeriod']:.3f} с. Полный нативный расход Shadow Assault сохранён; восстановление за время произнесения не добавлено как бесплатный запас.",
          'Нельзя одновременно постоянно использовать прежнюю атаку и произносить проклятие: потеря времени атаки показана отдельно в отчёте. Прирост компонента не равен приросту полного урона за бой.']
    if row['changes']:
        lines += ['Для свободного слота убран Jagged Edge. Дополнительный источник impale потерян; поддержка Impale у Ethereal Knives сохранена. Это осознанный обмен, а не бесплатное усиление.']
    lines += ['Time of Need и Grim Bargain остаются штатными постоянными умениями основы; их эффекты не выдаются за новую автоматизацию v1.3.',
      'Сохраняются требования основы к полученным наградам кампании и испытаниям. Если присутствует блок Grand Expedition, все перечисленные постоянные награды должны быть действительно получены.',
      'Для Necromantic Conduit проверяется запас выше 35% маны после полного открытия без зачёта восстановления. Флаконы, on-kill, гарантированное Eclipse/Glory и непрерывный ambush в базовый расчёт не добавлены.',
      'Движок PoB-PoE2: commit 3d6df1a6600976d50131baa5698e606f31e51db5. Итоговый файл после этих заметок проходит отдельный нативный повторный импорт. Доказательства: lab/results/v1.3.']
    # Do not parse/rewrite the entire PoB XML: XML attribute normalization would
    # turn a quest option's literal newline/tab into spaces and change its ID.
    replacement=escape('\n'.join(lines))
    xml,count=re.subn(r'(<Notes\b[^>]*>).*?(</Notes>)',lambda m:m.group(1)+replacement+m.group(2),xml,flags=re.S)
    assert count==1,'one existing Notes element is required'
    (out/filename).write_text(xml)
    rec=copy.deepcopy(source[build+'/'+base]);rec['id']=build+'/'+mode;rec['path']='/out/'+filename
    rec['expected']['metrics']={k:after[k] for k in ['TotalDPS','EnergyShield','Life','Mana','ManaUnreserved','HitChance','ManaRegenRecovery','ManaPerSecondCost','PhysicalMaximumHitTaken','SpiritUnreserved']}
    audit.append(rec);evidence.append({'id':build,'mode':mode,'baseProfile':base,'path':'/out/'+filename,'main':'Shadow Assault'})
    selected.append({**row,'baseProfile':base,'newProfileId':mode,'file':filename,'notesRU':lines,'label':title})
(out/'selected-automation-v13.json').write_text(json.dumps({'selected':selected,'selection':'Seven conditional alternatives. Existing v1.2 Lich aura100 dominates the tested weaker level100 aura, so no duplicate is published. Phantom manual100 is optional: Jagged Edge is removed and the total rotation benefit is not established.'},ensure_ascii=False,indent=2)+'\n')
(out/'selected-audit-inputs-v13.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
(out/'selected-inputs-v13.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'selected':len(selected),'profiles':[r['id']+'/'+r['newProfileId'] for r in selected]},ensure_ascii=False))
