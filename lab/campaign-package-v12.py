#!/usr/bin/env python3
"""Package forty audited campaign checkpoints without host paths or logs."""
import base64,csv,gzip,hashlib,io,json,shutil,sys,tarfile,xml.etree.ElementTree as ET,zlib
from pathlib import Path
base=Path(sys.argv[1]);out=base/'out';package=base/'package';dest=package/'lab/results/v1.2/campaign';dest.mkdir(parents=True,exist_ok=True)
prep=json.loads((out/'campaign-prepared.json').read_text());audit=json.loads((out/'campaign-audit.json').read_text());early=json.loads((out/'early-route-comparison.json').read_text());bridges=json.loads((out/'respec-bridges.json').read_text())
levels={'start':5,'A1':15,'A2':31,'A3':45,'A4':53,'A5':60,'A6':65,'M75':75};ids=['MM-07B','MM-01B','MM-03B','MM-02A','MM-06B'];wanted={id+'/'+s for id in ids for s in levels}
assert audit['status']=='pass' and audit['errors']==[] and len(audit['results'])==40
assert {r['id'] for r in audit['results']}==wanted
assert all(r['status']=='pass' and r['failed']==0 and r['warnings']==0 for r in audit['results'])
assert prep['errors']==[] and len(prep['results'])==40
assert all(b['sequenceValid'] for b in bridges['bridges'])
required={'actual_gem_and_item_requirements','all_enabled_auxiliary_skills_operational','all_enabled_supports_apply','passive_connectivity','passive_point_count','native_save_reload_stable','campaign_gem_tiers_and_sockets','persistent_support_single_copy','campaign_elemental_resistances'}
assert all(required <= {x['name'] for x in r['checks']} for r in audit['results'])
names={'MM-07B':'Stormlich dual','MM-01B':'Shadowblade Lich','MM-03B':'Chronomancer dual','MM-02A':'Phantom Chronomancer','MM-06B':'Stormweaver dual'}
metricKeys=['TotalDPS','CombinedDPS','AverageDamage','Speed','HitChance','CritChance','CritMultiplier','Mana','ManaUnreserved','ManaCost','ManaPerSecondCost','ManaRegenRecovery','netNoLeech','Life','EnergyShield','PhysicalMaximumHitTaken','FireMaximumHitTaken','ColdMaximumHitTaken','LightningMaximumHitTaken','ChaosMaximumHitTaken','TotalEHP','Str','Dex','Int','ReqStr','ReqDex','ReqInt','Spirit','SpiritUnreserved','FireResist','ColdResist','LightningResist','ChaosResist','FireResistTotal','ColdResistTotal','LightningResistTotal','ChaosResistTotal','EnergyShieldRecharge','EnergyShieldRechargeDelay','EffectiveMovementSpeedMod']
profiles=[];codes={};hashes={};rows=[]
byid={r['id']:r for r in audit['results']}
for buildid in ids:
 for stage,level in levels.items():
  p=next(r for r in prep['results'] if r['id']==buildid and r['stage']==stage);a=byid[buildid+'/'+stage];assert p['level']==level
  xml=(out/p['file']).read_bytes();root=ET.fromstring(xml);assert int(root.find('Build').attrib['level'])==level
  target=dest/buildid/(stage+'.xml');target.parent.mkdir(exist_ok=True);target.write_bytes(xml)
  relative=str(target.relative_to(package));sha=hashlib.sha256(xml).hexdigest();hashes[relative]=sha
  code=base64.urlsafe_b64encode(zlib.compress(xml,9)).decode().rstrip('=');assert zlib.decompress(base64.urlsafe_b64decode(code+'='*(-len(code)%4)))==xml
  codes[buildid+'/'+stage]=code
  m={k:a['metrics'].get(k) for k in metricKeys};dps=m['TotalDPS'];cost=m['ManaPerSecondCost'];mana=m['ManaUnreserved'];regen=m['ManaRegenRecovery'];uptime=min(.8,(mana/60+max(0,regen))/cost) if cost>0 else .8
  skills=[]
  for g in a['skills']:
   if g['enabled']:
    skills.append({'source':g.get('source'),'gems':[{'name':x['name'],'level':x['level'],'requirementLevel':x.get('requirementLevel'),'support':x['support']} for x in g['gems'] if x['enabled']]})
  normalOrder=p['passiveOrder'];assert len(normalOrder)==p['points'];assert len({x['id'] for x in normalOrder})==len(normalOrder)
  profile={'id':buildid,'name':names[buildid],'stage':stage,'level':level,'ordinaryPoints':p['points'],'ascendancyPoints':p['ascendancy'],'mainSkill':p['main'],'xml':relative,'sha256':sha,'metrics':m,'resourceAdjustedDps60':dps*uptime,'resourceModel':'DPS * min(0.8,(unreserved mana/60 + regen)/continuous main mana cost per second). No flask/leech, not complete rotation or in-game TTK.','skills':skills,'tree':p['tree'],'passiveOrder':normalOrder,'changes':p['changes'],'validation':{'status':'pass','failed':0,'warnings':0,'skillSlots':a['skillSlots']},'campaignAssumptions':p['questAndPointScope']}
  profiles.append(profile)
  rows.append({'id':buildid,'name':names[buildid],'stage':stage,'level':level,'ordinaryPoints':p['points'],'ascendancyPoints':p['ascendancy'],'mainSkill':p['main'],'DPS':dps,'resourceAdjustedDps60':dps*uptime,**{k:m[k] for k in ['Life','EnergyShield','PhysicalMaximumHitTaken','Mana','ManaRegenRecovery','ManaPerSecondCost','netNoLeech','HitChance','FireResist','ColdResist','LightningResist','ChaosResist','SpiritUnreserved']}})
(datafile:=dest/'data.json').write_text(json.dumps({'schemaVersion':1,'revision':'v1.2 campaign recovery','engineCommit':audit['engineCommit'],'profiles':profiles,'limitations':['Mid-roll fixture gear is a target specification, not an observed trade basket or guaranteed act drops.','Campaign mana deficits and accuracy are reported; import validity does not imply flask-free combat.','A6/M75 elemental resistances are capped after the validated affix swap; chaos resistance remains a separate gearing goal.','Quest and point budgets are explicitly inherited scenario milestones. Pinned exact rewards are checked, live campaign completeness is not claimed.']},ensure_ascii=False,indent=2)+'\n')
(dest/'pob-codes.json').write_text(json.dumps(codes,indent=2)+'\n')
(dest/'respec-bridges.json').write_text(json.dumps(bridges,ensure_ascii=False,indent=2)+'\n')
with (dest/'summary.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
compactEarly=[]
for e in early['results']:
 original={x['id'] for x in next(p for p in prep['results'] if p['id']==e['id'] and p['stage']=='A1')['sourceTreeOrder']};new={x['id'] for x in e['tree'] if not x.get('ascendancy') and x['type']!='ClassStart'}
 compactEarly.append({'id':e['id'],'accepted':e['accepted'],'ordinaryPoints':e['ordinaryPoints'],'removed':sorted(original-new),'added':sorted(new-original),'before':{k:e['before'][k] for k in ['TotalDPS','EnergyShield','PhysicalMaximumHitTaken','ManaRegenRecovery','ManaPerSecondCost','netNoLeech']},'after':{k:e['metrics'][k] for k in ['TotalDPS','EnergyShield','PhysicalMaximumHitTaken','ManaRegenRecovery','ManaPerSecondCost','netNoLeech']},'resourceAdjustedDps60Before':e['effectiveBefore'],'resourceAdjustedDps60After':e['effectiveAfter']})
(dest/'early-route-comparison.json').write_text(json.dumps(compactEarly,ensure_ascii=False,indent=2)+'\n')
summary={'schemaVersion':1,'status':'pass','engineCommit':audit['engineCommit'],'profiles':40,'builds':5,'levels':list(levels.values()),'nativeErrors':0,'nativeFailures':0,'nativeWarnings':0,'XMLAndCodeRoundtrips':40,'lateResistanceAffixFixes':10,'earlyRoutesChanged':3,'connectedRespecSequences':len(bridges['bridges']),'scope':'Fresh pinned-native campaign import, actual requirements, enabled effects, support families, level/tier/socket constraints, exact points, main mana/accuracy reporting, A6/M75 elemental cap, second native save/load. Not a game-client import/playtest.'}
(dest/'validation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
audit['input']='campaign-audit-inputs.json'
for r in audit['results']:r['path']=r['id'].replace('/','/',1)+'.xml'
compactNative={'audit':audit,'prepared':prep,'early':early}
with gzip.GzipFile(filename=str(dest/'native-evidence.json.gz'),mode='wb',mtime=0) as f:f.write(json.dumps(compactNative,ensure_ascii=False,separators=(',',':')).encode())
(dest/'SHA256SUMS').write_text(''.join(f'{v}  {k.removeprefix("lab/results/v1.2/campaign/")}\n' for k,v in sorted(hashes.items())))
late=[r for r in rows if r['stage'] in ['A6','M75']];assert all(min(r['FireResist'],r['ColdResist'],r['LightningResist'])>=75 for r in late)
readme='''# Кампания v1.2: 40 проверенных контрольных профилей

Пять выбранных билдов, восемь уровней на каждый: 5 / 15 / 31 / 45 / 53 / 60 / 65 / 75. Это исправленные `improved`-профили v0.7 с новым нативным пересчётом и независимым импортом. Все 40 прошли требования персонажа и вещей, совместимость и работоспособность активных навыков, поддержки, связность дерева, число очков, Spirit, уровни и ранги камней, лимиты сокетов, отсутствие повторных Clarity/Vitality, сохранение и повторную загрузку.

## Как пользоваться

В подпапке каждого ID находятся `start.xml`, `A1.xml`, `A2.xml`, `A3.xml`, `A4.xml`, `A5.xml`, `A6.xml`, `M75.xml`. Импортировать XML в PoB или скопировать соответствующий код из `pob-codes.json`. `A1`–`A6` обозначают целевые этапы, а не обязательный уровень завершения акта. Уровень 5 предполагает уже полученное подходящее оружие. `practical90` и профили уровня 100 находятся в основном пакете v1.2.

| Этап | Уровень | Обычные очки | Восхождение | Gem level максимум | Ранг поддержки максимум | Поддержек в основном навыке максимум |
|---|---:|---:|---:|---:|---:|---:|
| start | 5 | 4 | 0 | 2 | 1 | 2 |
| A1 | 15 | 18 | 0 | 5 | 1 | 2 |
| A2 | 31 | 38 | 2 | 8 | 2 | 2 |
| A3 | 45 | 56 | 4 | 11 | 3 | 3 |
| A4 | 53 | 68 | 4 | 13 | 4 | 3 |
| A5 | 60 | 79 | 4 | 14 | 5 | 3 |
| A6 | 65 | 86 | 4 | 15 | 5 | 3 |
| M75 | 75 | 96 | 6 | 17 | 5 | 4 |

Третий/четвёртый сокет поддержки предполагает соответствующее улучшение камня. Необходимые награды и испытания должны быть пройдены; это явный бюджет контрольной точки, а не автоматическое право на очки при достижении уровня.

## Что исправлено

На A6/M75 у всех пяти билдов суффикс перчаток `FireResist6` заменён на `ColdResist6`: +33% fire → +33% cold. Число аффиксов не меняется. Pinned `Data/ModItem.lua` подтверждает ColdResist6 как обычный суффикс брони, уровень аффикса 60, диапазон 31–35%. Все десять поздних профилей теперь имеют 75/75/75 элементальных сопротивлений после повторного нативного расчёта. Chaos resistance показан отдельно и не объявляется закрытым.

На A1 у мечевых Sorceress проходные 1826, 39037, 57710 заменены на Pure Energy (2254), Mana Regeneration (13769), Open Mind (59636). У Witch также убран следующий проходной 56935 и взят Mana Regeneration (3242). Сохраняются ближайшие узлы атаки и скорости Flow Like Water / Crashing Wave. В каждом профиле ровно 18 обычных очков, native DPS остаётся 110.293, ES растёт со 103 до 126, физический максимальный удар с 569 до 592. Прирост здесь в восстановлении маны и защите; увеличения DPS не заявляется. Точные значения до/после — `early-route-comparison.json`.

## Переходы дерева

В `data.json` у каждого профиля есть точный порядок обычных пассивок `passiveOrder`, построенный по реальным связям pinned дерева. `respec-bridges.json` содержит снятия/добавления, изменения типов атрибутов и последовательность, которая сохраняет связность всех промежуточных обычных деревьев в пределах целевого бюджета.

A1 → A2: у Chronomancer dual и Stormweaver dual вернуть 3 временные пассивки (2254,13769,59636), у Stormlich dual — те же и 3242, всего 4. Затем перейти на готовое дерево A2. Ранний запас маны не требует тащить временный обход до эндгейма.

M75 → practical90: Shadowblade Lich, Phantom Chronomancer, Chronomancer dual и Stormweaver dual возвращают по 1 обычной пассивке и берут по 15; Stormlich dual возвращает 2 и берёт 16. Итого 96 → 110 обычных очков, 6 → 8 Восхождения; старые очки Восхождения не возвращаются. Отдельно меняются типы 29 / 34 / 40 / 40 / 41 узлов атрибутов соответственно. Эти изменения нужны под новую экипировку и камни: подготовить вещи, затем выполнить пересборку и проверить требования до выхода в бой. Законность промежуточного дерева не означает сохранение требований старой экипировки на каждом клике.

## Как читать показатели

`summary.csv` и `data.json` содержат нативный DPS основного навыка, ману, требования, сопротивления и защиту. Отрицательный `netNoLeech` честно показывает расход выше регенерации: в кампании понадобится флакон маны, паузы или более экономная поддержка. Это не ошибка импорта. Проверка не требует постоянных 99–100% попадания на раннем уровне; фактический шанс указан в таблице.

`resourceAdjustedDps60` — модель 60 секунд: DPS × min(0.8, (свободная мана / 60 + регенерация) / расход основной атаки). Она не измеряет время убийства босса и не включает полную ротацию, фласки, кражу ресурса или гарантированный uptime теней/Glory. Не превращать её в игровой DPS или минуты прохождения.

Экипировка — гипотетические обычные аффиксы допустимых уровней, а не проверенная торговая корзина или гарантия выпадения. Бюджеты очков и награды наследуют описанные в v0.7 сценарные milestones: pinned таблица ещё содержит старые Interlude-ярлыки. Проверены точные включённые определения движка; полнота live-наград не утверждается.

## Доказательства и воспроизведение

`validation-summary.json`: 40/40 native PASS, 0 ошибок, 0 предупреждений. `native-evidence.json.gz` содержит полный независимый отчёт, исходные и выбранные нативные метрики. `SHA256SUMS` покрывает все XML; все 40 PoB-кодов проверены декодированием обратно в те же байты XML. GUI игры и PoB не использовался.

Движок: PathOfBuildingCommunity/PathOfBuilding-PoE2 commit `3d6df1a6600976d50131baa5698e606f31e51db5`, tree `1_0`. Скрипты `lab/campaign-*.lua` и `lab/campaign-*.py` сохраняют алгоритмы подготовки, проверки, раннего сравнения и переходов. Для запуска используется тот же закреплённый CI Docker image и монтирование исходников только для чтения; порядок: `campaign-prepare-v12.lua` → `campaign-early-v12.lua` → выбор принятого A1 → `campaign-audit-v12.lua` → `campaign-bridges-v12.py` → `campaign-package-v12.py`. Исходные XML — improved-набор v0.7; входные манифесты и выбранные метрики сохранены в доказательствах.
'''
(dest/'README.md').write_text(readme)
(package/'lab').mkdir(exist_ok=True)
for p in (base/'lab').glob('campaign-*'):
 if p.is_file() and p.suffix in ['.lua','.py']:shutil.copyfile(p,package/'lab'/p.name)
if (base/'lab/run-campaign-v12.sh').exists():shutil.copyfile(base/'lab/run-campaign-v12.sh',package/'lab/run-campaign-v12.sh')
shutil.copyfile(out/'tree-edges.json',package/'lab/results/v1.2/tree-edges.json')
archive=Path(sys.argv[2]) if len(sys.argv)>2 else base/'poe2-campaign-recovered-20261215.tar.gz'
with tarfile.open(archive,'w:gz') as t:
 for p in sorted(package.rglob('*')):
  if p.is_file():t.add(p,arcname=str(p.relative_to(package)),recursive=False)
with tarfile.open(archive) as t:
 names=t.getnames();assert len([n for n in names if n.endswith('.xml')])==40
 assert not any(n.startswith('/') or '..' in Path(n).parts or n.endswith('.log') or 'backup' in n for n in names)
for p in package.rglob('*'):
 if p.is_file() and p.suffix in ['.md','.json','.csv','.py','.lua','.sh']:
  s=p.read_text();assert ('/home/'+'infraops/') not in s and ('/work'+'space/') not in s,(p,'host path')
print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(names),'validation':summary,'early':compactEarly},ensure_ascii=False,indent=2))
