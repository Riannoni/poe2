#!/usr/bin/env python3
"""Package progression and a standalone sortable comparison. Run compare-progression-v07 first."""
import csv,json,pathlib,sys,zipfile,hashlib,re,base64,zlib
root=pathlib.Path(__file__).resolve().parents[1]
src=pathlib.Path(sys.argv[1]).resolve();out=root/'lab/results/v0.7'
data=json.loads((out/'comparison-data.json').read_text())
native=list(csv.DictReader((out/'stage-native.csv').open()))
assert len(native)==112
ids=sorted(data['names'])
# Separate archive by build, with exact XML and native per-profile reports.
reports={}
for p in sorted(src.glob('progression-v07-*.json')):
 if p.name.endswith('-start.json'):continue
 j=json.loads(p.read_text());assert not j['errors']
 for r in j['results']:reports.setdefault(r['id'],[]).append(r)
assert set(reports)==set(ids) and all(len(r)==16 for r in reports.values())
for i in ids:
 p=out/f'{i}-progression.zip'
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  rs=reports[i];z.writestr('native-results.json',json.dumps({'results':rs},ensure_ascii=False,indent=2)+'\n')
  for r in rs:
   x=src/r['file'];assert x.is_file()
   assert b'/home/infraops' not in x.read_bytes()
   z.write(x,x.name)
  # PoB import codes are optional convenience; round trip verification only.
  codes={r['stage']+'-'+r['mode']:base64.urlsafe_b64encode(zlib.compress((src/r['file']).read_bytes(),9)).decode().rstrip('=') for r in rs}
  for r in rs:
   c=codes[r['stage']+'-'+r['mode']];assert zlib.decompress(base64.urlsafe_b64decode(c+'='*(-len(c)%4)))==(src/r['file']).read_bytes()
  z.writestr('pob-codes.json',json.dumps(codes,indent=2)+'\n')
 with zipfile.ZipFile(p) as z:assert z.testzip() is None
# The exact affix and tier fixtures are shared among the seven archives.
with zipfile.ZipFile(out/'progression-fixtures.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name in ['progression-fixtures.json','gear-v03.json']:z.write(src/name,name)
 for p in sorted(src.glob('progression-*.log')):
  lines=p.read_text(errors='replace').splitlines()
  unique=list(dict.fromkeys(l for l in lines if l.strip()))
  safe=re.sub(r'/home/[^/\s]+/projects/[^/\s]+','<lab>', '\n'.join(unique))
  z.writestr(p.stem+'-unique-lines.log',safe+'\n')
# Keep embedded planner small: all requested metrics and exact weapon comparison.
small={'names':data['names'],'weights':data['weights'],'rank':data['rank'],'phase':data['phase'],'stages':[{k:r[k] for k in ['id','stage','level','asc','boss','map','raw_dps','improved','net','uptime','ehp','phys','phys_conservative','resmin','chaos_res','supports','active','main','clear_score','boss_score','survival','survival_native','complexity','dynamic','cost','mana_comfort','comfort','difficulty','score','weapon_dependency']} for r in data['stages']]}
payload=json.dumps(small,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PoE2 — развитие семи билдов, 0.7</title><style>
:root{color-scheme:light dark;font:15px system-ui}body{max-width:1450px;margin:26px auto;padding:0 18px}h1{font-size:26px}p{line-height:1.55;max-width:1150px}label{display:inline-block;margin:8px 14px 8px 0}select{font:inherit;padding:5px}.wrap{overflow:auto}table{border-collapse:collapse;min-width:1060px;width:100%;font-variant-numeric:tabular-nums}th,td{padding:10px 12px;border-bottom:1px solid #8885;text-align:right}th{cursor:pointer;white-space:nowrap}th:first-child,td:first-child{text-align:left;position:sticky;left:0;background:Canvas}a{color:LinkText}small{opacity:.75}nav{display:flex;gap:14px;flex-wrap:wrap;margin:20px 0}.note{font-size:13px;opacity:.85}
</style><h1>Семь базовых билдов — кампания и карты</h1>
<p>112 новых нативных PoB профилей (8 уровней × 7 билдов × 2 качества оружия) + исходный P90. Баллы 1–10 — относительные расчётные индексы, не игровая статистика. Урон с учётом 20% движения и ограничений маны; зачистка — прокси. Сложность и дороговизна: больше = хуже. Остальные баллы: больше = лучше.</p>
<nav><a href="lab/results/v0.7/README.md">Методика</a><a href="lab/results/v0.7/stage-native.csv">Нативные цифры</a><a href="lab/results/v0.7/phase-summary.csv">Три этапа</a><a href="planner-v0.6.html">Эндгейм-аудит</a><a href="planner-v0.5.html">Исходные XML 90 уровня</a></nav>
<label>Этап <select id="stage"><option value="early">Акты 1–3</option><option value="middle">Акты 4–6</option><option value="endgame">Карты</option><option value="start">Уровень 5</option><option value="A1">Акт 1, ур.15</option><option value="A2">Акт 2, ур.31</option><option value="A3">Акт 3, ур.45</option><option value="A4">Акт 4, ур.53</option><option value="A5">Акт 5, ур.60</option><option value="A6">Конец кампании, ур.65</option><option value="M75">Ранние карты, ур.75</option><option value="P90">Карты, ур.90</option></select></label>
<label>Приоритет <select id="priority"><option value="balanced">Сбалансированный</option><option value="campaign">Кампания</option><option value="maps">Карты / DPS</option><option value="controller">Геймпад / комфорт</option><option value="dynamic">Динамичность</option></select></label>
<div class="wrap"><table><thead id="head"></thead><tbody id="body"></tbody></table></div>
<p class="note">Средний DPS этапа — взвешенное среднее по контрольным точкам, а не среднее по реальным часам прохождения. В колонке выживаемости заложена консервативная поправка на отложенный урон Хрономанта без Temporal Rift. Цены не получены.</p>
<h2>Итоговый выбор при выбранном приоритете</h2><div class="wrap"><table><thead><tr><th>Билд</th><th>Место</th><th>Балл</th></tr></thead><tbody id="rank"></tbody></table></div>
<script>const D=DATA;
const cols=[['id','Билд / архив PoB'],['boss','DPS средн.'],['clear_score','Зачистка'],['boss_score','Боссы'],['survival','Защита'],['survival_native','Защита PoB'],['comfort','Простота'],['complexity','Сложн. управления'],['dynamic','Динамика'],['cost','Дороговизна'],['difficulty','Общая сложность'],['score','Итого']];
let key='score',descending=true;const el=x=>document.getElementById(x),f=x=>typeof x==='number'?x.toLocaleString('ru-RU',{maximumFractionDigits:1}):x??'—';
function render(){const s=el('stage').value;const rows=(['early','middle','endgame'].includes(s)?D.phase.filter(x=>x.phase===s):D.stages.filter(x=>x.stage===s));el('head').replaceChildren();el('body').replaceChildren();let tr=document.createElement('tr');for(const [k,l] of cols){let th=document.createElement('th');th.textContent=l+(k===key?(descending?' ↓':' ↑'):'');th.onclick=()=>{descending=key===k?!descending:!['cost','difficulty','complexity'].includes(k);key=k;render()};tr.append(th)}el('head').append(tr);for(const r of [...rows].sort((a,b)=>{let x=a[key],y=b[key];let d=typeof x==='number'?x-y:String(x).localeCompare(String(y));return descending?-d:d})){let tr=document.createElement('tr');for(const [k] of cols){let td=document.createElement('td');if(k==='id'){let a=document.createElement('a');a.textContent=D.names[r.id];a.href='lab/results/v0.7/'+r.id+'-progression.zip';td.append(a)}else td.textContent=f(r[k]);tr.append(td)}el('body').append(tr)}el('rank').replaceChildren();for(const r of D.rank.filter(x=>x.scenario===el('priority').value)){let tr=document.createElement('tr');for(const x of [D.names[r.id],r.rank,f(r.score)]){let td=document.createElement('td');td.textContent=x;tr.append(td)}el('rank').append(tr)}}el('stage').onchange=render;el('priority').onchange=render;render();
</script>'''
(root/'planner-v0.7.html').write_text(page.replace('DATA',payload))
print('PACK07',len(native),len(reports),sum(p.stat().st_size for p in out.glob('*.zip')))
