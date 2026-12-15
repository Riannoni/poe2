"""Generate the Russian planner and GitHub guides from pinned v1.2 and v1.3 results."""
import json, runpy, subprocess, sys, re, base64, zlib, zipfile, csv
from pathlib import Path
from copy import deepcopy
from xml.etree import ElementTree as ET


def read(f): return json.loads(Path(f).read_text())
native=Path('lab/results/v1.3')
web=Path('web')
guides=Path('docs/roadmaps-v1.3')
guides.mkdir(parents=True,exist_ok=True)
base=json.loads(Path(sys.argv[1]).read_text() if len(sys.argv)>1 else subprocess.check_output(['git','show','e089d360a7b095322d4312fcadc679eb3655ca63:web/data.json']))
repo='https://github.com/Riannoni/poe2'
base=runpy.run_path('lab/merge-v13.py')['merge'](base)
local=runpy.run_path('lab/localize-v13.py')
tr=local['tr']
data=local['localize'](deepcopy(base))
experiments=read(native/'experiments/experiments.json')
reviews=read('lab/review-v13.json')
m=data['meta']
m.update(revision='1.3',notice='Расчёты выполнены в PoB 2 версии 0.26.0 для 40 этапов кампании и 30 конечных комплектов. Показан урон основной атаки при заданных условиях. Урон всей ротации, скорость прохождения, цены и верхний предел билдов в игре не измерены. Четыре эксперимента вынесены отдельно.')
m['sources']=[dict(title=n,url=l) for n,l in [
 ('Сравнение с сообществом',repo+'/blob/main/docs/COMPARISON-v1.3.md'),
 ('Скачать офлайн-гайд',repo+'/raw/main/offline-guide-v1.3.zip'),
 ('Расчёты и импорты',repo+'/tree/main/lab/results/v1.3'),
 ('Проверка проклятий',repo+'/tree/main/lab/results/v1.3/experiments'),
 ('Данные умений на русском','https://poe2db.tw/ru/Skill_Gems'),
 ('Код расчётной модели','https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/tree/v0.26.0')]]
labels={'practical90':'Редкие вещи','campaign100':'До Великой экспедиции','ideal100':'Урон','recovery100':'Восстановление','recovery-campaign100':'Защита до экспедиции','aura100':'Аура «Отчаяния»','compact100':'Короткая панель'}
def skills(v):return {s['name'].split(' ·')[0]:s for s in v['skills'] if s['enabled']}
def delta(a,b):
 now,old=skills(b),skills(a)
 lines=[]
 for keys,start in [(sorted(now.keys()-old.keys()),'Добавьте'),(sorted(old.keys()-now.keys()),'Уберите')]:
  if keys:lines.append(start+' — '+', '.join(keys)+'.')
 primary=b['mainSkill']
 if primary!=a['mainSkill']:lines.append('Основной атакой становится «'+primary+'».')
 elif primary in old and primary in now:
  x,y=old[primary]['supports'],now[primary]['supports']
  if x!=y:lines.append('Обновите поддержки основной атаки по связке этапа.')
 item=lambda v:{t['slot']:t['name'] for t in v['items']}
 x,y=item(a),item(b)
 changed=[k for k in y if x.get(k)!=y[k]]
 if changed:lines.append('Смена основы или предмета — '+', '.join(changed)+'.')
 if not lines:lines.append('Сохраните связки. Сверьте уровни камней, свойства вещей и дерево с новым комплектом.')
 return lines
def route(b,v,step,sword):
 i=v['id']
 alt=i.startswith('recovery') or i in ['compact100','aura100']
 p=deepcopy(b['roadmap'][9 if alt else max(0,step-1)])
 if step==0:
  p.update(title='Первая пара '+('мечей' if sword else 'кинжалов'),steps=['Возьмите два подходящих оружия.','Главная атака — «'+v['mainSkill']+'». Поставьте доступные поддержки, начиная с первой.','Добавьте «'+v['actions'][-1]+'», когда хватает маны.'],transition='основная атака доступна, а флакон маны позволяет пройти бой без длительных пауз.')
 if step==1 and not sword:p.update(title='Переход на «Клинок ночи»',steps=['Замените «Удар гадюки» на «Клинок ночи».','Добавьте «Нападение из тени» после получения камня нужного ранга.','Включите постоянную защиту, когда хватит Духа.'])
 if step<8:
  nodes=v.get('passiveOrder',[])
  prev={n['id']:n for n in b['campaignProfiles'][step-1].get('passiveOrder',[])} if step else {}
  gained=[n['name'] for n in nodes if n['id'] not in prev]
  if gained:p['passives']=['Дальше по порядку — '+' → '.join(gained[:5])+'.','Все очки и номера узлов указаны во вкладке «Дерево».']
  lost=[n['name'] for n in prev.values() if n['id'] not in {x['id'] for x in nodes}]
  if lost:p['passives'].append('Верните очки — '+', '.join(lost)+'.')
  changed=[prev[n['id']]['name']+' → '+n['name'] for n in nodes if n['id'] in prev and n['name']!=prev[n['id']]['name']]
  if changed:p['passives'].append('Смените характеристики — '+', '.join(changed)+'.')
 if step==9:
  p['title']=v['choice']
  if sword:
   p['steps']=['Сначала проверьте требования обоих мечей, затем надевайте перчатки и меняйте самоцветы.','Сверьте интеллект, точность и сопротивления после замены.','Применяйте «Шок и трепет», только когда накоплена слава.']
   if not alt:p['gear']=['Два калгууранских коротких меча','«Длань мудрости и деяния»','Интеллект и сопротивления на остальных вещах']
  if 'campaign' in i:p['steps'].insert(0,'Этот комплект не требует четырёх наград Великой экспедиции.')
  p['transition']='Проверьте сопротивления, доступный Дух, требования камней и запас маны после всей серии атак. Меняйте предметы и дерево вместе.'
 if v.get('mode')=='manual':p['steps'].insert(0,'На боссе наложите «Отчаяние» перед серией ударов и обновляйте до истечения эффекта.')
 elif v.get('mode')=='aura':p['steps'].insert(0,'Сначала смените нагрудник. Вставьте «Отчаяние» в «Богохульство» и держите цель в радиусе ауры.')
 return p
def rotation(v,sword,idx):
 actions=v['actions']
 if sword:
  groups=['Применяйте «Заряженный разрез» по группе. Меняйте стойку с помощью «Песчаного очищения» по ситуации.']
  boss=['Сохраняйте время для основной атаки и следите, чтобы враг оставался в зоне удара.']
  if 'Разрез земли' in actions:boss.insert(0,'Примените «Разрез земли» по цели.'+(' Активируйте «Проводящий клинок», когда клинки достают босса.' if 'Проводящий клинок' in actions else ''))
  if 'Разрывающий рывок' in actions:groups.insert(0,'Используйте «Разрывающий рывок» для входа в группу или выхода из опасной зоны.')
  if 'Шок и трепет' in actions:boss.append('Добавляйте «Шок и трепет» по мере накопления славы.')
 else:
  groups=['Войдите под «Покровом» и атакуйте умением «'+('Удар гадюки' if idx==0 else 'Клинок ночи')+'».']
  boss=['Применяйте «Удар гадюки», выходите из опасной зоны под «Покровом».'] if idx==0 else ['Подготовьте тени. Если босс перемещается, дождитесь остановки перед «Нападением из тени».']
  if 'Извлечение тени' in actions:boss.insert(0,'Для подготовки используйте «Извлечение тени».')
  if 'Бесплотные ножи' in actions:boss.insert(0,'Подготовьте «Бесплотные ножи», пока основное окно урона ещё не началось.')
  if 'Затмение' in actions:boss.append('Включайте «Затмение» при полной славе. Следите за расходом тьмы.')
  if v.get('mode')=='manual':boss.insert(0,'Наложите «Отчаяние» с учётом задержки. Обновляйте его в паузах между атаками.')
  if v.get('mode')=='aura':boss.insert(0,'Проверьте, что босс попадает в радиус «Богохульства».')
 safety=['Потребуется флакон или паузы между сериями. Снизьте расход маны до следующей замены.' if v['netMana']<0 else 'Следите за запасом маны после серии умений.'+(' Расчёт этапа учитывает только основную атаку.' if idx<8 else '')]
 if 'Оздоровление' in actions:safety.append('При потере щита используйте «Оздоровление».')
 if 'Временной разрыв' in actions:safety.append('Перед «Временным разрывом» убедитесь, что прежняя позиция безопасна.')
 return dict(clear=groups,boss=boss,safety=safety)
def automatic(v):
 names=skills(v)
 mapping={'Вестник грома':'«Вестник грома» требует убийства под шоком. Без прислужников на боссе запуск не гарантирован.',
 'Час нужды':'«Час нужды» периодически лечит и снимает проклятия и стихийные состояния.',
 'Мрачная сделка':'«Мрачная сделка» даёт тьму при критических ударах.',
 'Зазубренная кромка':'«Зазубренная кромка» даёт осколки при извлечении проколов.',
 'Богохульство':'«Богохульство» накладывает «Отчаяние» вблизи цели.'}
 lines=[m for n,m in mapping.items() if n in names]
 for n in names:
  if n not in mapping and n not in v['actions'] and n in (tr('Wind Dancer'),tr('Ghost Dance')):lines.append('«'+n+'» работает после включения.')
 return ' '.join(lines) or 'На этом этапе автоматических эффектов в плане нет.'
for b in data['builds']:
 bid=b['id'];sword=bid in ['MM-07B','MM-03B','MM-06B']
 b['guideUrl']=repo+'/blob/main/docs/roadmaps-v1.3/'+bid+'.md'
 b['experiments']=[x for x in experiments if x['buildId']==bid]
 b['review']=reviews[bid]
 b['check']='Сравнение ограничено отдельными механиками. Стоимость вещей и длительность фаз не выровнены. Проверка в игре — три одинаковые карты и три боя с одним боссом, с учётом подготовки, смертей и расхода флаконов.'
 for j,v in enumerate(b['campaignProfiles']):
  v['actions']=[tr(n) for n in (['Charged Slash','Sand Scour','Earthrend','Rending Dash'] if sword else ['Viper Strike','Blade of Night','Shroud','Shadow Assault','Shadow Extraction','Eclipse']) if tr(n) in skills(v)]
  v['buttons']=len(v['actions'])
 for v in b['campaignProfiles']+b['variants']:
  i=v['id'];step=b['campaignProfiles'].index(v) if v['kind']=='campaign' else 8 if v['level']==90 else 9
  v['choice']=labels.get(i,'Ручное «Отчаяние»' if i.endswith('-manual') else 'Аура «Отчаяния»' if i.endswith('-auto') else v['label'])
  if step>=8:v['label']=str(v['level'])+' · '+v['choice']
  if v.get('tradeoff'):v['tradeoff']=v['tradeoff'].replace('Потеря её прокола в приросте не учтена.','Дополнительный урон от осколков в сравнении не учтён.')
  assert v['mainSkill'] in skills(v),(bid,i,v['mainSkill'],skills(v))
  assert len(v['actions'])==v['buttons']>0
  prev=next((x for x in b['variants'] if x['id']==v.get('baseProfile')),None)
  if not prev and step:prev=b['campaignProfiles'][step-1] if step<9 else b['variants'][0]
  v['changes']=delta(prev,v) if prev else ['Начните с доступного оружия и проверьте требования камней.']
  source={n['id']:n for n in prev['tree']['nodes']} if prev else {}
  target={n['id']:n for n in v['tree']['nodes']}
  def node(n): return n['name']+' · '+str(n['id'])+(' · Восхождение' if n.get('ascendancy') else '')
  v['treeDelta']=dict(
    source=prev['label'] if prev else 'Начало',
    refund=[node(source[k]) for k in sorted(source.keys()-target.keys())],
    gain=[node(target[k]) for k in sorted(target.keys()-source.keys())],
    swap=[source[k]['name']+' → '+node(target[k]) for k in sorted(target.keys()&source.keys()) if source[k]['name']!=target[k]['name']])
  v['plan']=route(b,v,step,sword)
  p=v['plan']
  p['stage']=v['label']
  p['level']=v['level']
  p['skills']=[s['name']+' — '+', '.join(s['supports']) if s['supports'] else s['name'] for s in v['skills'] if s['enabled']]
  if step==8:
   p['steps']=[s for s in p['steps'] if not s.startswith('Переход с первых карт')]
   p['steps'].append('Во вкладке «Дерево» откройте список изменений. Сначала верните лишние очки, затем смените характеристики и возьмите новые узлы.')
  if step==9 and not sword and not i in ['compact100','aura100']:
   p['steps']=[s for s in p['steps'] if 'седьмой' not in s]
  v['flow']=rotation(v,sword,step)
  v['automatic']=automatic(v)
  v['step']=step

  raw=zlib.decompress(base64.urlsafe_b64decode(v['code']+'==='))
  assert ET.fromstring(raw).tag=='PathOfBuilding2'
  file=web/v['download']
  assert file.resolve().is_relative_to((web/'downloads').resolve())
  file.parent.mkdir(parents=True,exist_ok=True)
  if file.exists(): assert file.read_bytes()==raw, file
  else: file.write_bytes(raw)
 b['roadmap']=[v['plan'] for v in b['campaignProfiles']+b['variants'] if v['kind']=='campaign' or v['id'] in ['practical90','ideal100']]
assert sum(len(b['variants'])+len(b['campaignProfiles']) for b in data['builds'])==70
(web/'data.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
print('70 profiles ready')

def number(n):return f'{n:,.0f}'.replace(',',' ')
def bullets(lines):return '\n'.join('- '+s for s in lines)
def table(rows):
 return '\n'.join('| '+' | '.join(str(x).replace('|','/').replace('\n',' ') for x in row)+' |' for row in [rows[0],['---']*len(rows[0]),*rows[1:]])
def vrow(v,link=False):
 label=v['label']
 if link:
  name=v['download'][len('downloads/'):]
  label='['+label+'](../../lab/results/'+('v1.2/campaign/'+name[9:] if name.startswith('campaign/') else ('v1.3' if (native/'profiles'/name).exists() else 'v1.2')+'/profiles/'+name)+')'
 return [label,v['buttons'],number(v['dps']),number(v.get('steadyDps',v['dps'])),number(v['es']),number(v['physMaxHit']),v['spirit']['unreserved'],number(v['netMana'])]
headers=['Профиль','Кнопки','Урон/с','С учётом времени на чары','Щит','Физ. удар','Своб. Дух','Мана/с']
summary=[['Билд']+headers]
lines=['# Как выбрать мили-мага','[Интерактивная версия для скачивания](../offline-guide-v1.3.zip) · [Маршруты прокачки](roadmaps-v1.3/README.md) · [Эксперименты](../lab/results/v1.3/experiments/README.md)',
'Для первого персонажа с мечами я бы взял **Грозового лича**. У него самый высокий прямой урон на 90-м уровне и большой запас маны. Если важнее пережить сильный удар, сравните физический предел Хрономанта с мечами при тех же условиях. Среди кинжалов у Лича теневых клинков выше основная атака, у Призрачного хрономанта есть возврат во времени.',
'## Базовые редкие вещи, уровень 90',
table([['Билд','Основной навык','Урон/с','Щит','Физ. удар','Мана/с','Кнопки']]+[[f"[{b['name']}](roadmaps-v1.3/{b['id']}.md)",v['mainSkill'],number(v['dps']),number(v['es']),number(v['physMaxHit']),number(v['netMana']),v['buttons']] for b in data['builds'] for v in b['variants'][:1]]),
'В таблице учтена одна атака. Вклад теней, клинков, подготовки и перемещений требует проверки отдельно. На 15-м уровне три мечевых профиля равны по урону. У рейтинга кампании больше одного критерия. Цены комплектов не выровнены.',
'## Кинжалы на боссе',
'У ручного «Отчаяния» учитываем долю времени, пока персонаж занят чарами. Оценка для длинной фазы равна урону под проклятием, умноженному на долю времени, доступного для атаки. Аура считается при постоянном контакте. В начале боя, при перемещении и потере цели это завышает результат. На 100-м уровне у Призрачного хрономанта в обоих вариантах снимается «Зазубренная кромка», поэтому итог для всей ротации может оказаться хуже.']
r=[['Билд','Ур.','Проклятие','Урон/с под эффектом','С учётом времени','Прирост к базе','Кнопки','Своб. Дух','Физ. удар']]
for b in data['builds']:
 for v in sorted(b['variants'],key=lambda x:x['level']):
  if not v.get('mode'):continue
  old=next(x for x in b['variants'] if x['id']==v['baseProfile'])
  r.append([b['shortName'],v['level'],v['choice'],number(v['dps']),number(v['steadyDps']),('{:+.1%}'.format(v['steadyDps']/old['dps']-1)).replace('.',','),v['buttons'],v['spirit']['unreserved'],number(v['physMaxHit'])])
lines+=[table(r),'## Почему можно выбрать гайд сообщества']
index=['# Пять маршрутов развития','[Сравнение с сообществом](../COMPARISON-v1.3.md) · [Автономный планировщик](../../offline-guide-v1.3.zip)','У каждого билда десять этапов. На 90-м и 100-м уровнях можно менять комплект. В таблицах профилей нажмите на название, чтобы открыть XML. Точные свойства вещей, изменения дерева и коды импорта доступны в планировщике.']
for b in data['builds']:
 bid=b['id'];a=b['review']
 sources=' · '.join(f'[{k}]({url})' for k,url in a['links'])
 review=[a['match']+'.', '**Преимущество автора.** '+a['edge'],'**Что применить.** '+a['fix'],'**Ограничение.** '+a['limit'],sources]
 index+=[f"- [{b['name']}]({bid}.md) — {b['role'].lower()}."]
 lines+=[f"### [{b['name']}](roadmaps-v1.3/{bid}.md) и {a['author']}",*review]
 profiles=b['campaignProfiles']+sorted(b['variants'],key=lambda x:x['level'])
 text=[f"# {b['name']} · {b['weapon'].lower()}",'[Все маршруты](README.md) · [Сравнение](../COMPARISON-v1.3.md)',b['description'],'## Профили для импорта в PoB',table([headers]+[vrow(v,True) for v in profiles]),'На этапах кампании баланс маны учитывает только основную атаку. Для конечных комплектов учтена нагрузка всей панели. Столбец с поправкой на время отражает только накладные расходы ручного проклятия. Защита указана для одиночного физического удара в модели PoB.','## Сравнение с гайдами сообщества',*review]
 for v in profiles:
  summary.append([bid]+vrow(v))
  p=v['plan']; d=v['treeDelta']
  text+=[f"## {v['label']} · {p['title']}" if p['title']!=v['choice'] else "## "+v['label']]
  if v.get('tradeoff'):text.append('**Цена варианта.** '+v['tradeoff'])
  text+=['**Порядок действий**',bullets(p['steps']),'**Замены**',bullets(v['changes']),'**Активные связки**',bullets(p['skills']),'**На панели** · '+' · '.join(v['actions']), '**Автоматически.** '+v['automatic'],'**Бой с боссом**',bullets(v['flow']['boss']),'**Приоритеты экипировки и дерева**',bullets(p['gear']+p['passives'])]
  change='\n\n'.join('**'+name+'**\n\n'+bullets(d[k]) for k,name in [('refund','Вернуть'),('swap','Сменить характеристику'),('gain','Добавить по номерам узлов')] if d[k])
  if change:text.append('<details><summary>Изменения дерева относительно профиля «'+d['source']+'»</summary>\n\n'+change+'\n\n</details>')
  text.append('**Проверка.** '+p['transition'])
 (guides/(bid+'.md')).write_text('\n\n'.join(text)+'\n')
(guides/'README.md').write_text('\n\n'.join(index)+'\n')
lines+=['## Проверка экспортов','Три экспорта пересчитаны в авторской конфигурации и в одном сценарии встречи. [Исходные результаты PoB](../lab/results/v1.3/community-benchmark-v13.json.gz) содержат оба режима. Предупреждения относятся к экспортированному набору оружия. Они не доказывают, что у автора в игре те же проблемы.',
table([['Экспорт','Уровень','Почему исключён из численного рейтинга'],['CaptainLance9, третий день',88,'Для «Отчаяния» нужно 147 интеллекта, в активном комплекте 114. Сопротивления холоду и молнии 69% и 72%.'],['PaintMaster, целевой вариант с «Кометой»',100,'58 предупреждений разбора предметов, включая служебные строки. Для одного камня в выбранном наборе доступно 152 интеллекта при требовании 157.'],['Ronarray, сохранённый код',61,'Промежуточный персонаж и две нераспознанные строки. Для сравнения конечных комплектов не подходит.']]),
'## До какого уровня можно усилить сборки','[Все выбранные комплекты и этапы](../lab/results/v1.3/summary.csv) показывают достигнутые значения при конкретных вещах. Математический максимум каждого билда не установлен. Равенство с лучшими сборками сообщества по полному бою не доказано. Ограничения каждого варианта разобраны выше.',
'Для проверки в игре используйте одинакового босса и модификаторы карты, сравнимую стоимость и по три попытки. Засекайте подготовку отдельно и вместе с боем. Записывайте долю времени под проклятием, попадания теней и клинков, расход флаконов и смерти. Сравнивайте медианы.']
Path('docs/COMPARISON-v1.3.md').write_text('\n\n'.join(lines)+'\n')
with (native/'summary.csv').open('w',newline='',encoding='utf-8-sig') as f:csv.writer(f,lineterminator='\n').writerows(summary)
def pack(dest,items):
 with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for name,content in items:
   entry=zipfile.ZipInfo(name,(2026,12,15,0,0,0))
   z.writestr(entry,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
dl=web/'downloads'
pack(dl/'verified-profiles.zip',[(p.name,p.read_bytes()) for p in sorted(dl.glob('*.xml'))]+[('pob-codes.json',json.dumps({b['id']+'-'+v['id']:v['code'] for b in data['builds'] for v in b['variants']}).encode())])
# Keep the original ZIP layout, additional import codes and timestamps.
(dl/'campaign-profiles.zip').write_bytes(Path('lab/results/v1.2/campaign/campaign-profiles.zip').read_bytes())
html=(web/'index.html').read_text().replace('<link rel="stylesheet" href="./styles.css?v=13" />','<style>'+(web/'styles.css').read_text()+'</style>').replace('<script src="./app.js?v=13" defer></script>','')
html=html.replace('</body>','<script>window.OFFLINE='+(web/'data.json').read_text().replace('</','<\\/')+';</script><script>'+(web/'app.js').read_text()+'</script></body>')
Path('planner-v1.3.html').write_text(html)
pack('offline-guide-v1.3.zip',[('planner-v1.3.html',html.encode()),('Памятка.txt','Откройте planner-v1.3.html в современном браузере. Нажмите на этап, затем выберите комплект. Все 70 кодов импорта доступны без сети. Ссылки на внешние источники и эксперименты требуют подключения.'.encode())])
