from pathlib import Path
import xml.etree.ElementTree as ET
import json,sys,hashlib,zipfile,subprocess
dest=Path("lab/results/v1.4/solo")
if len(sys.argv)<2:raise SystemExit('Pass the folder with the six run directories, then --release to check reimports')
work=Path(sys.argv[1])
ready='--release' in sys.argv
def read(p):return json.loads(Path(p).read_text())
def stats(f):return {x.get('stat'):float(x.get('value')) for x in ET.parse(f).findall('Build/PlayerStat') if x.get('value') and x.get('value').replace('-','').replace('.','').isdigit()}
labels={'budget18':'Клинок и нагрудник с торгов','better18':'Фокус · нагрудник +52','focus':'Редкий фокус','shield':'Щит · 30% блока','curse':'Скипетр и аура','sceptre':'Скипетр · Злость','great':'Большой меч','crownLight':'Корона и Нить','lightAura':'Нить и аура · 205 Духа','tradeAura':'Нить 12% · покупка','strongAura':'Нить 12% · с уровнями','lowAura':'Нить 8% · покупка'}
notes={
 'shield':'Сохраните одно оружие и добавьте Гербовый щит ваал. Блок 30% помогает против части ударов. Для активного блока выделите ещё одну кнопку.',
 'focus':'Редкий Священный фокус даёт энергетический щит и регенерацию маны. Бонус «больше урона от чар» не повышает урон этой атаки даже с Короной глаз.',
 'sceptre':'Скипетр предвестия даёт 100 Духа и «Злость» уровня 14. Заряды критической уязвимости заранее не заданы. Чистый опыт без новой ауры.',
 'curse':'Скипетр предвестия даёт 100 Духа и «Злость». В «Богохульстве» есть «Возвышенное проклятие». Потеря ударов второй рукой может перекрыть выигрыш от ауры.',
 'great':'Большой меч заменяет оба одноручных. Учтена обычная атака «Заряженным разрезом». Сравнивайте готовую стойку отдельно.',
 'crownLight':'Корона глаз и Нить света с 10% за 10 Духа. Добавьте на сапоги 33% сопротивления холоду, на нагрудник 21% хаосу. На амулете замените 26 силы на 33% сопротивления огню.'}
base={r['buildId']:r for r in read(dest.parent/'gear/summary.json')}
summary=[]; records=[];parts=[]
for sub in ['off','crown','plus','actual2','aura18','chest2']:
 d=work/sub
 if not (d/'results.json').exists():
    assert not ready,sub
    continue
 rr=read(d/'results.json')
 audit=d/'reimport-audit-v11.json'
 if ready:
    ids=[x['id'] for x in read(d/'audit-inputs.json')]
    assert not rr['errors'] or sub=='off' and len(rr['errors'])==3 and all(i['tag']=='dual' and 'wrong control' in i['msg'] for i in rr['errors'])
    subprocess.run([sys.executable,'lab/validate-reimport-audit-v11.py',audit,'--ids',','.join(ids)],check=True)
    parts.extend((p,sub+'/'+p.name) for p in (audit,d/'audit-inputs.json',d/'results.json'))
 for r in rr['rows']:
    k=r['id']; tag=r['tag'];f=d/f'{k}-{tag}.xml';dag=k in ('MM-01B','MM-02A')
    if not f.exists():continue
    if sub in ('off','plus','actual2') and tag in ('curse','lightAura','tradeAura','lowAura','strongAura'):
        parts.append((f,sub+'/'+f.name));continue
    values=stats(f)
    dps=values['TotalDPS']
    assert abs(values['PhysicalMaximumHitTaken']-r['phys'])<.1
    assert min(r['rr'])>=75 and r['free']>=0 and r['req'] and r['resok']
    assert abs(r['dps']-dps)<.1 or (not dag and sub=='off' and abs(r['dps']-values['AverageDamage'])<.1 and abs(r['dps']*values['Speed']-dps)<.1)
    if tag not in labels:
        parts.append((f,sub+'/'+f.name));continue
    raw=f.read_bytes()
    (dest/f.name).write_bytes(raw)
    note=notes.get(tag)
    if sub=='chest2':
        body=52 if tag=='better18' else 51 if dag else 44
        price=1 if body==44 else 2
        note=f'Один клинок из недорогой пары. Нагрудник с торгов за {price} Б, +{body} Духа. «Корона глаз» и «Нить света» на 12%. На первом кольце вместо восстановления маны 33% сопротивления молнии, на амулете вместо силы 33% огню, на сапогах дополнительно 33% холоду. '
        note+=('«Богохульство» и «Отчаяние»' if dag else '«Богохульство» и «Слабость» с поддержкой «Возвышенное проклятие»')+' уровня 18 с качеством 20%. Проверьте Дух перед переходом. Б — божественная сфера. Цена за нагрудник, остальные слоты отдельно.'
    if not note:
        note='Корона глаз, Нить света ('+('8' if tag=='lowAura' else '12')+'% за 10 Духа). На нагруднике вместо 149 здоровья нужны 61 Духа и 21% сопротивления хаосу. На сапогах доберите 33% холоду. На амулете вместо 26 силы поставьте 33% огню. '
        note+=('«Богохульство» и «Отчаяние» уровня 18 с качеством 20%. Расчёт внутри ауры.' if dag else '«Богохульство» и «Слабость» уровня 18 с качеством 20%, «Возвышенное проклятие». Указана защита без бонуса от «Слабости».')
        if tag in ('tradeAura','strongAura','lowAura'):note+=' Оружие из объявления. В цену оружия не входят остальные предметы, камни и качество.'
    basekey='gear/'+('upgrade' if tag=='strongAura' else 'entry') if tag in ('lowAura','tradeAura','strongAura','budget18','better18') else 'gear'
    src=next(x for x in read(dest.parent/basekey/'summary.json') if x['buildId']==k)
    change=dps/src['dps']-1
    loss=r['phys']-src['physMaxHit']
    desc=('Сравнение с парой '+({'gear':'на редких вещах','gear/upgrade':'с уровнями','gear/entry':'из недорогих объявлений'}[basekey])+f'. Основная атака {change:+.1%}, порог физического удара {loss:+.0f}. ')
    desc+=('Тени теряют удары второй рукой. Сверьте полный цикл.' if dag else 'Снаряды и дополнительные удары в стойке сюда не входят.')
    if tag=='curse' and not dag:desc+=' В модели нет прироста от «Стихийной слабости».'
    row=dict(buildId=k,level=90,file=f.name,tag=tag,dps=dps,physMaxHit=r['phys'],eleMaxHit=r['elem'],es=r['es'],life=r['life'],mana=r['mana'],netMana=r['net'],hitChance=r['hit'],resists=dict(zip(('fire','cold','lightning','chaos'),r['rr'])),spirit=dict(total=r['spirit'],unreserved=r['free']),label=labels[tag],tradeoff=desc,notes=note,sha256=hashlib.sha256(raw).hexdigest())
    if tag in ('curse','sceptre'):
        row['critScenarios']={str(n):r['crit'+str(n)]*dps/r['dps'] for n in (1,5,10)}
    if tag=='curse':row['notes']+=' Камни ауры и проклятия уровня 18.'
    summary.append(row)
    records.append((k,tag,dps,r['phys'],r['es'],r['life'],r['free'],r['net']))
(dest/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print('offhand files',len(summary),len(parts))
if ready:
 assert len(summary)==43 and len({s['file'] for s in summary})==43
 for item in summary:
    x=ET.parse(dest/item['file'])
    for gem in x.findall('Skills/SkillSet/Skill/Gem'):
        if gem.get('nameSpec') in ('Blasphemy','Enfeeble','Despair','Elemental Weakness'):assert int(gem.get('level'))>=18
 with zipfile.ZipFile(dest/'evidence.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p,name in parts:z.write(p,name)
for r in records:
 if r[0] in ('MM-01B','MM-07B'):print(r[0],r[1],*[round(n) for n in r[2:]])
