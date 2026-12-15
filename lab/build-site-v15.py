from pathlib import Path
import os,runpy,sys,hashlib,copy,json,zipfile,shutil,re,zlib,base64,xml.etree.ElementTree as ET
os.chdir(Path(__file__).resolve().parents[1])
from in_game_v15 import create
root=Path('lab/results/v1.5')
web=Path('web')
out=Path('dist')
off=Path('planner-v1.5.html')
pub='https://github.com/Riannoni/poe2/'
loc=runpy.run_path(str(root/'audit/fix.py'))
def read(p):return json.loads(Path(p).read_text())
def rows(d):return read(root/d/'summary.json')
def decode(v):return zlib.decompress(base64.urlsafe_b64decode(v['code']+'==='))
def tree(x):return set(x.find('Tree/Spec').get('nodes').split(','))
def store(v,raw):
    f=out/v['download']
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes(raw)
    v['code']=base64.urlsafe_b64encode(zlib.compress(raw,9)).decode()
    assert decode(v)==raw
def archive(name,files):
    with zipfile.ZipFile(name,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p,a in files:
            zi=zipfile.ZipInfo(a,(2026,12,15,0,0,0))
            z.writestr(zi,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
def revise(src,v,row,file):
    raw=file.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row['sha256'],file
    x=ET.fromstring(raw)
    assert tree(x)==tree(ET.fromstring(decode(src))),('tree',file)
    assert int(x.find('Build').get('level'))==int(row['level'])
    v.update({k:row[k] for k in 'level dps es life mana physMaxHit eleMaxHit netMana hitChance resists spirit notes'.split()})
    v['origin']=str(file)
    v['conditions']=[]
    v['items']=loc['items_of'](x)
    v['skills'],v['actions']=loc['groups_of'](x)
    active={g['name'].split(' ·')[0]:g for g in v['skills'] if g['enabled']}
    assert v['mainSkill'] in active,(v['mainSkill'],file,list(active))
    if v['kind']=='campaign':
        v['tradeoff']=f"При атаке 75% времени и одном применении каждого вспомогательного умения за 12 с баланс {row['netManaMixed']:+.1f} маны/с.".replace('.',',',1)
        v['flow']['safety']=[v['tradeoff'],v['notes']]
    else:
        v['plan']['title']=v['choice']
        v['plan']['steps']=[src['plan']['steps'][0],'Проверьте характеристики, сопротивления и свободный дух до смены вещей.','При нехватке маны верните «Эффективность II» вместо ускорения или повтора и перепроверьте стоимость.']
        v['plan']['gear']=[a['slot']+' — '+a['name'] for a in v['items'] if a['slot'] in ('Правая рука','Левая рука','Шлем','Нагрудник','Амулет')]
        v['plan']['gear']+=['Нужно по расчёту — '+', '.join(name+' '+str(row['attributes'][k][1]) for k,name in zip(('str','dex','int'),('сила','ловкость','интеллект')))]
        v['plan']['transition']=f"После нагрузки всей панели запас {row['netMana']:+.1f} маны/с. Проверьте длинную серию без убийств и флакона.".replace('.',',',1)
        v['flow']['safety']=[v['plan']['transition']]+[s for s in src['flow']['safety'] if 'маны' not in s]
        if 'Богохульство' in active and 'Богохульство' not in src['automatic']:
            v['automatic']+=' «Богохульство» поддерживает «Отчаяние» рядом с противником.'
            v['flow']['boss'].insert(0,'Подойдите на радиус ауры «Отчаяния».')
        if row.get('mode'):
            v['duel']={k:row[k] for k in ['mode','boss30','boss30Control','boss30NoShock','map2Damage','timeToMaxRage','boss30Dual','physMaxHitWithCurse','boss30WithoutRune'] if k in row}
        v['buttons']=len(v['actions'])
    store(v,raw)
def difference(prev,v):
    if not prev:return
    def pairs(v):return {g['name'].split(' ·')[0]:g for g in v['skills'] if g['enabled'] and not g.get('granted')}
    old,new=pairs(prev),pairs(v)
    changes=[]
    for k,g in new.items():
        if k not in old:changes+=['Добавьте «'+k+'».']
        elif g['supports']!=old[k]['supports']:
            a,b=old[k]['supports'],g['supports']
            minus=[s for s in a if s not in b]
            plus=[s for s in b if s not in a]
            if minus or plus:changes.append('«'+k+'» — '+('снять '+', '.join(minus) if minus else '')+(' → ' if minus and plus else '')+('поставить '+', '.join(plus) if plus else '')+'.')
    for k in old:
        if k not in new:changes+=['Уберите «'+k+'».']
    base={s['slot']:s for s in prev['items']}
    cur={s['slot']:s for s in v['items']}
    slots=[s for s in dict.fromkeys([*base,*cur]) if base.get(s)!=cur.get(s)]
    dv={k:v[k]-prev[k] for k in ['es','physMaxHit','netMana'] if v.get(k)!=None and prev.get(k)!=None}
    dv['spirit']=v['spirit']['unreserved']-prev['spirit']['unreserved']
    if prev['mainSkill']==v['mainSkill'] and prev['level']==v['level'] and prev['dps']:
        dv['dps']=(v['dps']/prev['dps']-1)*100
    v['delta']=dict(id=prev['id'],label=prev['label'],items=slots,gems=changes,values=dv)
    if v.get('origin') or v['kind']=='campaign':
        v['changes']=changes[:2] or ['Сверьте уровни камней, характеристики вещей и новые узлы дерева.']
def links(f):
    return [dict(title=t,url=u) for t,u in re.findall(r'\[([^\]]+)\]\((https://www.pathofexile.com/trade2/[^)]+/H4[^)]+)\)',Path('lab/results/v1.4/market/'+f+'.md').read_text())]
market=links('README')
data=read(web/'base-v14.json')
out.mkdir(exist_ok=True)
for path in (out/'downloads').rglob("MM-*.*"):
    if path.suffix in ('.xml','.build'):path.unlink()
for name in ['app.js','index.html','styles.css']:shutil.copyfile(web/name,out/name)
advice={(r['buildId'],r['level']):r for r in read(root/'campaign/reminder.json')}
cp={(r['buildId'],r['level']):r for r in rows('campaign')}
for b in data['builds']:
    bid=b['id']
    dag=bid in ('MM-01B','MM-02A')
    b['guideUrl']=pub+'blob/main/docs/roadmaps-v1.5/'+bid+'.md'
    b['market']=[market[i] for i in [int(dag),2+int(dag),14,15,16,17,21,22]] + [links('focus')[i] for i in [5,3 if dag else 4]]
    old=b['variants']
    indexed={v['id']:v for v in old}
    for v in b['campaignProfiles']+old:
        if v['kind']=='campaign' and (bid,v['level']) in cp:
            revise(copy.deepcopy(v),v,cp[bid,v['level']],root/'campaign'/f"{bid}-{v['level']}.xml")
        else:store(v,decode(v))
    added=[]
    for d,key,tier in [('gear','tuned90','Недорогие улучшения'),('gear/swap','swap90','Недорогие улучшения'),('swords/swap','swap-','Недорогие улучшения'),('cycle','focus90','Фокус и тени'),('swords/focus','focus-','Фокус и проклятие'),('gear/quality','quality90','Доводка до 20%'),('swords','','Доводка до 20%')]:
        if not (root/d/'summary.json').exists():continue
        for row in rows(d):
            if row['buildId']!=bid:continue
            vid=key+(row['mode']+'90' if row.get('mode') else '')
            src=indexed['solo-budget18'] if d=='swords/focus' else indexed['solo-better18'] if d=='cycle' and 'solo-better18' in indexed else indexed['entry90']
            v=copy.deepcopy(src)
            title={'tuned90':'Руны на стартовой паре','swap90':'Новая пара и руны','quality90':'Качество 20% и руны','focus90':row['label']}.get(vid,row['label'])
            if row.get('mode'):title=('Быстрые атаки II' if row['mode']=='rapid' else 'Свирепость III')+(' · фокус' if key=='focus-' else ' · бюджет' if key else ' · 20%')
            desc={'swords/focus':'К мечу с большой руной шторма наденьте «Корону глаз» и «Нить света» с 12% за 10 духа. Нужен нагрудник на 44 духа. Вложите «Слабость» и «Возвышенное проклятие» в «Богохульство».','gear':'Куплены только улучшения за 9,9–10 сфер возвышения. Оружие то же.','gear/swap':'До 10 сфер возвышения за пару и ещё около 10 за материалы.','swords/swap':'Около 20 сфер возвышения за оружие и материалы. Камни и остальная экипировка отдельно.','gear/quality':'Дорогая доводка исходного комплекта. Сначала сравните с заменой одного клинка.','swords':'Дорогой комплект с качеством. Для старта выгоднее бюджетная версия.','cycle':'Нужны «Корона глаз», «Нить света» и 52 духа на нагруднике. На дальней дистанции аура не работает.'}[d]
            v.update(id=vid,tier=tier,choice=title,label='90 · '+title,tradeoff=desc,download=f'downloads/{bid}-{vid}.xml')
            revise(src,v,row,root/d/row['file'])
            added.append(v)
    b['variants']=[old[0]]+added+old[1:]
    assert len({v['id'] for v in b['variants']})==len(b['variants'])
loc['fix'](data)
gamefiles=[]
for b in data['builds']:
    bid=b['id']
    indexed={v['id']:v for v in b['variants']}
    asc=loc['xml_of'](indexed['entry90']).find('Tree/Spec').get('ascendancyInternalId')
    for v in b['campaignProfiles']+b['variants']:
        camp=v['kind']=='campaign'
        info=advice[bid,min(v['level'],90)]
        v['plan']['stage']=v['label']
        v['advice']=info['advice'] if camp or v['id']=='entry90' else (v.get('tradeoff') or v['plan']['title'])
        total=v['spirit']['total']-v['spirit']['unreserved']
        v['unlock']=info['unlock'] if camp or v['id']=='entry90' else f"Для включения эффектов нужно {total:g} духа. Проверьте четыре сопротивления после смены вещей."
        if camp:
            if v['level']==5:
                v['plan']['steps'][0]='Начните с одного подходящего клинка. Второй ищите по ходу акта.'
                v['plan']['title']='Первый клинок'
            if v['level']<90 and any('Затмение' in t for t in v['actions']):
                v['flow']['boss']=[s for s in v['flow']['boss'] if 'Затмени' not in s]+['«Затмение» требует 100 славы. До стабильного восстановления тьмы считайте его ситуативным.']
            prev=b['campaignProfiles'][v['step']-1] if v['step'] else None
        else:
            prev=indexed.get({'focus-rapid90':'solo-budget18','focus-rage90':'solo-budget18','rapid90':'quality90','rage90':'quality90','swap-rapid90':'swap90','swap-rage90':'swap90','focus90':'solo-better18'}.get(v['id'],'entry90' if v['level']==90 else 'ideal100')) or indexed['entry90']
            if v['id']=='entry90':prev=b['campaignProfiles'][-1]
            if v['id']=='ideal100':prev=indexed['entry90']
        if camp:
            if v['level']==53:
                v['plan']['steps']=['Для племенного лекарства возьмите 30% увеличения брони, уклонения и энергетического щита.','В тюрьме выберите усиление восстановления от флакона жизни.','В Залах мёртвых выберите силу Нгамаху, интеллект Тасалио и ловкость Тахоа. Выбор постоянный.']
            if v['level']==31:v['plan']['steps'].append('В Долине титанов выберите дополнительные заряды оберегов и ещё одно гнездо.')
            if v['level']==5:
                v['plan']['gear'][0]='Один подходящий клинок для старта. Цель этапа — пара.'
                v['unlock']+=' Указанные камни и вторая рука — цель этапа, их можно добрать позже.'
            if v['level']==5:v['notes']+=' В этой модели PoB показывает 1 духа. Для стартовой связки дух не требуется.'
            if v['level']==15:v['plan']['steps'].append('Используйте награду Хозяина в Туманах во Фрейторне, чтобы получить 30 духа.')
            if v['level']==45:v['plan']['steps'].append('Победите Игнагдук в Болоте Азак и используйте череп на 30 духа.')

            v['plan']['steps']=[s.replace('Проводящий клинок» пригодятся','Проводящий клинок» пригодятся позднее').replace('; ','. ').replace('Поднимать доступные поддерживаемые ранги и сокеты, сохраняя ману.', 'Улучшайте поддержки и открывайте гнёзда, пока хватает маны на всю связку.') for s in v['plan']['steps']]
            if v['level'] in (5,15,31,45,53,60,65):
                v['plan']['transition']='Если не хватает гнёзд, сохраните первые поддержки. Прежде чем повысить уровень основного камня, проверьте требования и проведите серию атак без флакона.'
            else:v['plan']['transition']='Переходите к версии 90-го уровня после проверки характеристик, четырёх гнёзд основной атаки и запаса духа. Пока не хватает ресурсов, оставайтесь на комплекте карт.'
        if v['level']>=90 and bid in ('MM-07B','MM-01B') and any('Проводник некромантии' in str(a) for a in v['tree']['nodes']):
            v['flow']['safety'].insert(0,'Сохраняйте больше 35% маны. На малом запасе пропадает «Нечестивое могущество».')
        if v['id']=='focus90':
            v['flow']['boss'].insert(0,'Ставьте «Крещендо II», только если попадает повторный рывок. Для подвижной цели верните «Быстрые атаки II».' if bid=='MM-01B' else 'Если на затяжном боссе заканчивается мана, верните «Эффективность II».')
        if v.get('duel'):
            if v['id'].startswith('focus-'):
                v['flow']['safety'].insert(0,'Вне ауры порог физического удара в обычном PoB равен 4 364. Пока «Слабость» действует, оценка с поправкой — 4 904. Для выживания рассчитывайте на нижнее значение.')
            v['flow']['boss'].insert(0,'Наберите свирепость серией ударов. После отхода понадобится разгон.' if v['duel']['mode']=='rage' else 'Короткие серии удобнее с «Быстрыми атаками II». Для длинной фазы проверьте «Свирепость III».')
        difference(prev,v)
        path=create(b,v,loc['xml_of'](v),loc,asc,out)
        gamefiles.append((path,bid+'/'+path.name))
    for k in ['rotation','roadmap']:b.pop(k,None)
allv=[p for b in data['builds'] for p in b['variants']+b['campaignProfiles']]
n=len(allv)
assert len({p['download'] for p in allv})==n
meta=data['meta']
meta['revision']='1.5'
meta['gameVersion']='1.0.0b'
meta['notice']=f'{n} профилей, включая 40 этапов прокачки. Баланс маны зависит от частоты нажатий. Урон основной атаки не равен урону всего боя. Цены предложений на 15 декабря 2026 года. Проверки в игровом клиенте не было.'
meta['sources']=[dict(title=t,url=pub+'tree/main/lab/results/v1.5/'+d) for d,t in [('sources','Патч и сообщество'),('campaign','Открытие камней и награды'),('gear','Руны и качество'),('swords','Свирепость и скорость'),('cycle','Кинжалы и повторные удары'),('audit','Проверка перевода')]]+meta['sources']
for source in meta['sources']:
    if source['title']=='Скачать офлайн-гайд':source['url']=pub+'raw/main/offline-guide-v1.5.zip'
    elif source['title']=='Прокачка':source['title']='Исходный маршрут 1.4'
    elif '/v1.3' in source['url'] or '-v1.3' in source['url']:source['title']+=' · архив 1.3'
js=json.dumps(data,ensure_ascii=False,separators=(',',':'))
(out/'data.json').write_text(js)
(web/'data.json').write_text(js)
html=(web/'index.html').read_text().replace('ПРОФИЛЕЙ_ВСЕГО',str(n))
(out/'index.html').write_text(html)
offline=html.replace('<link rel="stylesheet" href="./styles.css?v=15" />','<style>'+(web/'styles.css').read_text()+'</style>').replace('<script src="./app.js?v=15" defer></script>','')
off.write_text(offline.replace('</body>','<script>window.OFFLINE='+js.replace('<',r'\u003c')+'</script><script>'+(web/'app.js').read_text()+'</script></body>'))
archive('offline-guide-v1.5.zip',[(off,off.name)])
archive('poe2-game-v1.5.zip',gamefiles)
shutil.copyfile('poe2-game-v1.5.zip',out/'downloads/poe2-game-v1.5.zip')
for kind in ['campaign','endgame']:
    archive(out/'downloads'/('campaign-profiles.zip' if kind=='campaign' else 'verified-profiles.zip'),[(out/p['download'],p['download'].split('/')[-1] if kind=='endgame' else '-'.join(p['download'].split('/')[-2:])) for p in allv if p['kind']==kind])
print('Profiles',n,'campaign',40,'other',n-40)
if '--release' in sys.argv:
    from roadmaps_v15 import make
    assert n==179 and len(cp)==30 and len(advice)==45
    make(data)
