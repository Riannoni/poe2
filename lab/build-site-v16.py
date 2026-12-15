"""Assemble the five routes and the v1.6 encounters without modifying earlier exports."""
from pathlib import Path
import os,runpy,sys,hashlib,copy,json,zipfile,shutil,re,zlib,base64,xml.etree.ElementTree as ET
os.chdir(Path(__file__).resolve().parents[1])
root=Path('lab/results/v1.6')
web=Path('web')
out=Path('dist')
off=Path('planner-v1.6.html')
pub='https://github.com/Riannoni/poe2/'
loc=runpy.run_path(str(root.parent/'v1.5/audit/fix.py'))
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
def difference(prev,v):
    if not prev:return
    def pairs(v):return {g['name'].split(' ·')[0]:g for g in v['skills'] if g['enabled'] and not g.get('granted')}
    old,new=pairs(prev),pairs(v)
    changes=[]
    for k,g in new.items():
        if k not in old:changes+=['Добавьте «'+k+'».']
        else:
            if g['name']!=old[k]['name']:
                changes.append('Смените «'+old[k]['name']+'» на «'+g['name']+'».')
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
# The same dictionary is used for XML, planner, route and in-game hints.
loc['WORDS'].update({
    'Thunderstorm':'Гроза','Volatile Shades':'Нестабильные тени','Arc':'Цепь молний',
    'Frost Bomb':'Морозная бомба','Lightning Conduit':'Проводник молнии',
    'Boundless Energy II':'Безграничная энергия II','Potent Exposure':'Сильная восприимчивость',
    'Controlled Destruction':'Контролируемое разрушение','Concentrated Area':'Средоточие',
    'Elemental Focus':'Концентрация стихий','Pinpoint Critical':'Точечные критические удары',
    'Lightning Bolt':'Удар грома','Choir of the Storm':'Хор бури',
    'Grants Skill: Level 20 Lightning Bolt':'Даёт умение «Удар грома» 20-го уровня',
    'Critical Hits Ignore Enemy Monster Lightning Resistance':'Критические удары игнорируют сопротивление монстров молнии',
    'Trigger Lightning Bolt Skill on Critical Hit':'При критическом ударе срабатывает «Удар грома»',
})
titles={
    'control':'Ауры и проклятия','hybrid':'Меч и фокус · атакующие чары',
    'shadows':'Тени · пятая поддержка','engine':'Кинжал и молния',
    'passives':'Самоцветы без смены дерева','spells':'Два меча · атакующие чары',
}
def fmt(x,places=0):
    return f'{x:,.{places}f}'.replace(',',' ').replace('.',',')

def research(d,tag,r,src):
    lich=r['buildId']=='MM-01B'
    if d=='control' and 'tests' not in r:
        result=f"За 30 с на боссе {fmt(r['boss30'])} урона/с. За 2 с по обычной цели {fmt(r['map2Damage'])} урона."
        if r['mode']=='guard':
            return 'Для обычной игры',result,'Добавьте «Быстрые атаки II» в пятое гнездо атаки. Сохраните «Слабость».'
        return 'Для лёгких карт',result,('Пять поддержек.' if r['mode']=='five' else 'Четыре поддержки.')+' Вместо «Слабости» поставьте «Уязвимость к стихиям». Оставайтесь в радиусе ауры.'
    if d=='control':
        fixed,mobile=r['tests'][:2]
        return ('Проверка проклятия',f"Медиана до первого запуска — {fmt(fixed['medianAmongProcs'],2)} с, затем ещё 1,5 с до проклятия. За 30 с оно действует {fmt(fixed['curseTimePct'],1)}% времени на месте и {fmt(mobile['curseTimePct'],1)}% в движении.",
                f"Снимите ауру и «Вестник грома». Два умения по пять гнёзд. Затраты на запуск — {r['burst']} ед. маны. Первые секунды пройдут без проклятия.")
    if d=='hybrid':
        shocks='пять наложений' if tag=='cascade' else 'три наложения'
        return ('Проверка на боссе',
                f"Урон/с за 30 с на месте — {fmt(r['boss30'])}, в движении — {fmt(r['boss30Mobile'])}. Без чар с той же пятой поддержкой — {fmt(r['boss30Control'])}. Медиана до первого запуска — {fmt(r['firstMedian'],2)} с.",
                f"Откажитесь от «Вестника грома» и защитной ауры. Два умения по пять гнёзд. Для запуска нужны {shocks} шока и {r['burst']} ед. маны.")
    if d=='spells':
        if tag=='triple':
            return ('Проверка на боссе','Примерно 3,33 с до первого залпа. За 30 с мечи получают +3,82% при повторном наложении шока и успешных ослаблениях.','Метакамень 14-го уровня без качества, 189 маны за полный залп. Теряете «Слабость» и «Вестник грома».')
        return ('Проверка на боссе','Около 2,21 с до первого запуска. Сами мечи сильнее не бьют. Вклад молний зависит от попаданий.','Метакамень 20-го уровня с качеством 20%, 89 маны за полный залп. Теряете «Слабость» и «Вестник грома».')
    if d=='passives':
        gain=(r['dps']/src['dps']-1)*100
        if lich:
            return 'Урон и защита',f'Основная атака +{fmt(gain,2)}%, щит +114.','Сапфир с четырьмя свойствами в гнездо 25809. На 15 декабря предложения от одной божественной сферы.'
        rare=tag=='jewel'
        result=f"Основная атака +{fmt(gain,2)}% относительно четырёх поддержек с пустым гнездом."
        price='Гнездо 22613. '+('Редкий изумруд с четырьмя свойствами. Точного предложения в выборке нет.' if rare else 'Изумруд с двумя нужными свойствами от 100 сфер возвышения на 15 декабря.')
        return ('Урон и скорость',result,price+(' Нужна пятая поддержка.' if tag=='guard-jewel' else ''))
    if d=='shadows':
        if tag=='fast':
            return 'Долгая фаза','За 30 с при попадании обеих волн до 13 430 урона/с. При потере второй волны — 8 367 против 9 765 у обычной серии.','Добавьте «Быстрые атаки II» к «Крещендо II». Снимите повтор, если цель часто уходит.'
        if tag=='strong':
            return 'Если тени гибнут','Примерно 3 129 здоровья вместо 2 086 у каждой тени. Бонус относится только к теням.','Откройте пятое гнездо и добавьте «Стойкие тени II». Если смертей нет, отложите покупку.'
        return ('Проверка при гибели',('При ударе по теням на 2 500 нужны 23 попадания из 27 взрывов, чтобы обойти стойкость.' if lich else 'При ударе по теням на 2 500 даже 22 попадания из 22 взрывов уступают стойкости.'),'Пятое гнездо. Без смертей от врагов урон взрывов в модели нулевой.'+('' if lich else ' Две большие руны вдохновения.'))
    assert d=='engine'
    return ('Если тени промахиваются','При одной тени и попадании всех молний +12,4% к серии против редкого амулета с пятью поддержками. При трёх тенях −0,2%.','Измените пояс. Снимите «Затмение» и «Мрачную сделку». Теряете 132 жизни. Умение амулета и атака требуют по пять поддержек.')

def upgrade(d,r,src):
    file=root/d/r['file']
    raw=file.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==r['sha256'],file
    x=ET.fromstring(raw)
    baseline=loc['xml_of'](src)
    assert tree(x)==tree(baseline),file
    assert int(x.find('Build').get('level'))==r['level']==90
    assert all(value>=req for value,req in r['attributes'].values())
    assert r['spirit']['unreserved']>=0 and min(r['resists'].values())>=75
    tag=file.stem.removeprefix(r['buildId']+'-')
    vid=tag+'90'
    title=r['label'].removeprefix('90 · ')
    v=copy.deepcopy(src)
    v.pop('duel',None)
    kind,result,price=research(d,tag,r,src)
    v.update(id=vid,label='90 · '+title,choice=title,tier='1.6 · '+titles[d],origin=str(file),
             download=f"downloads/{r['buildId']}-{vid}.xml",conditions=[],advice=result,tradeoff=price,
             research=dict(kind=kind,result=result,price=price,section=d,baseId=src['id'],
                           url=pub+'tree/main/'+str(file.parent)))
    v.update({k:r[k] for k in 'level dps es life mana physMaxHit eleMaxHit netMana hitChance resists spirit notes'.split()})
    v['notes']=re.sub(r' (Сравнение|Условия) в lab/.*$', '',v['notes'])
    v['notes']=re.sub(r'^(Маги ближнего боя 1.6 · Грозовой лич · меч и фокус|Грозовой лич · опыт 1.6)\. ','',v['notes'])
    store(v,raw)
    loc['sync'](v)
    if 'buttons' in r:assert r['buttons']==v['buttons'],file
    groups={g['name'].split(' ·')[0]:g for g in v['skills'] if g['enabled']}
    assert v['mainSkill'] in groups
    assert not re.search(r'[a-z]{2}', '\n'.join(v['plan']['skills'])),file
    main=groups[v['mainSkill']]
    spirit=v['spirit']['total']-v['spirit']['unreserved']
    v['unlock']=f"Нужно {spirit:g} ед. духа. В основной атаке {len(main['supports'])} гнёзд поддержки."
    lich=r['buildId'] in ('MM-07B','MM-01B')
    if r['buildId']=='MM-07B':
        v['unlock']+=' «Корона глаз», «Нить света» с 12% и нагрудник с 44 духа.'
    elif r['buildId']=='MM-06B':
        v['unlock']+=' Для этого варианта нужен дорогой комплект с двумя мечами и нагрудником на 59 духа.'
    else:v['unlock']+=' «Корона глаз», «Нить света» с 12% и нагрудник с 52 духа.'
    auto='«Час нужды» периодически восстанавливает здоровье и снимает проклятия и стихийные состояния.'
    boss=[]
    safety=['Удерживайте запас маны выше 35%, иначе пропадёт «Нечестивое могущество».'] if lich else []
    if 'Вестник грома' in groups:
        auto+=' «Вестник грома» усиливает следующие атаки после убийства врага под шоком ударом атаки без помощи вестника.'
    if 'Мрачная сделка' in groups:auto+=' «Мрачная сделка» восстанавливает тьму после недавнего критического удара.'
    if 'Зазубренная кромка' in groups:auto+=' «Зазубренная кромка» даёт осколки при извлечении проколов.'
    if 'Богохульство' in groups:
        curse=groups['Богохульство']['supports'][0].split(' ·')[0]
        auto+=f' «Богохульство» поддерживает проклятие «{curse}» рядом с противником.'
        boss.append(f'Держите противника в радиусе ауры «{curse}».')
        if curse=='Слабость':safety.append('Вне ауры порог физического удара 4 364, внутри с поправкой к PoB — 4 904.')
        if curse=='Уязвимость к стихиям':safety.append('На опасной карте замените атакующее проклятие на «Слабость».')
    if 'Удар грома' in groups:
        auto+=' Критические попадания вызывают «Удар грома» с амулета. Он не тратит ману.'
        boss.append('Бейте вплотную. Следите, попадают ли молнии. При промахах верните редкий амулет.')
    if 'Нападение из тени' in groups:
        auto+=' Завершающий удар создаёт тень и посылает тени к противнику.'
        boss+=['Откройте серию из «Покрова» или доведите «Нападение из тени» до третьего удара. Дополнительная кнопка для вызова тени не нужна.']
        if 'Крещендо II' in main['supports']:
            boss.append('Проверьте попадания второго рывка. Если цель уходит до повтора, вернитесь к обычной серии с «Быстрыми атаками II».')
        if 'Затмение' in groups:boss.append('Когда наберётся слава, оставьте «Затмение» для долгой фазы.')
        if tag=='explode':auto+=' Взрыв учитываем только при гибели тени от удара врага.'
    else:
        if 'Свирепость III' in main['supports']:boss.append('Наберите свирепость серией ударов. После отхода понадобится разгон.')
        boss.append('Бейте «Заряженным разрезом» вплотную. Для сравнения с моделью используйте базовые удары без смены стойки и «Проводящего клинка».')
    if 'Сотворение чар при стихийном состоянии' in groups:
        meta=groups['Сотворение чар при стихийном состоянии']
        spells=[s.split(' ·')[0] for s in meta['supports'] if ' · ур.' in s]
        auto+=' Шок от атак заполняет общую шкалу энергии. Вместе срабатывают доступные чары — '+', '.join(spells)+'.'
        v['unlock']+=' Откройте пять гнёзд для автоматических чар.'
        v['manaScope']='Атака, вспомогательные умения и нагрузка от чар в модели'
        boss.append('Следите за наложениями шока. Без них заряд не накопится. Не рассчитывайте на повторную зарядку от попаданий самих чар.')
        if 'Гроза' in spells:boss.append('Противник должен оставаться под дождём. При частых перемещениях проверьте отдельную «Цепь молний».')
        if 'Морозная бомба' in spells:boss.append('Оставляйте врага в пределах 3 м от бомбы. Бомба перезаряжается около 6 с и пропускает часть залпов.')
        safety.append('Постоянной защиты от «Слабости» нет. При опасных ударах или нестабильном шоке верните ауру.')
    if 'Оздоровление' in groups:safety.append('После потери энергетического щита используйте «Оздоровление».')
    if 'Временной разрыв' in groups:safety.append('Отступите «Временным разрывом», если прежняя позиция безопасна.')
    v['automatic']=auto
    v['flow'].update(boss=boss,safety=safety)
    base_name=src['choice'] if src['choice'].startswith('«') else '«'+src['choice']+'»'
    plan=v['plan']
    plan.update(stage=v['label'],title=title,steps=[f"Начните с комплекта {base_name}.",price,
                'Сверьте уровни камней, их качество и все четыре сопротивления после замены вещей.'],
                transition=f"В расчёте после затрат остаётся +{fmt(v['netMana'],1)} маны/с. Проверьте длинную серию без флакона. При нехватке маны верните исходный комплект.")
    plan['gear']=[a['slot']+' — '+a['name'] for a in v['items'] if a['slot'] in ('Правая рука','Левая рука','Шлем','Нагрудник','Амулет') or a['slot'].startswith('Самоцвет')]
    plan['gear']+=['Нужно по расчёту — '+', '.join(name+' '+str(r['attributes'][k][1]) for k,name in zip(('str','dex','int'),('сила','ловкость','интеллект')))]
    plan['passives']=['Сохраните дерево комплекта '+base_name+'. Дополнительные очки не нужны.']
    plan['passives']+=[i['slot']+' — '+i['name'] for i in v['items'] if i['slot'].startswith('Самоцвет')]
    difference(src,v)
    return v

def build():
    from in_game_v16 import create
    data=read(web/'base-v15.json')
    assert data['meta']['revision']=='1.5'
    out.mkdir(exist_ok=True)
    for path in (out/'downloads').rglob("MM-*.*"):
        if path.suffix in ('.xml','.build'):path.unlink()
    for name in ['app.js','index.html','styles.css']:shutil.copyfile(web/name,out/name)
    gamefiles=[]
    hashes=['build,profile,level,xml_sha256,game_sha256']
    added=set()
    for b in data['builds']:
        bid=b['id']
        b['guideUrl']=pub+'blob/main/docs/roadmaps-v1.6/'+bid+'.md'
        old=b['variants']
        indexed={v['id']:v for v in old}
        asc=loc['xml_of'](indexed['entry90']).find('Tree/Spec').get('ascendancyInternalId')
        for v in b['campaignProfiles']+old:
            raw=decode(v)
            if v.get('origin'):assert raw==Path(v['origin']).read_bytes()
            store(v,raw)
        new=[]
        for d in titles:
            for r in rows(d):
                if r['buildId']!=bid:continue
                q=upgrade(d,r,indexed[r['baseId']])
                added.add(Path(q['origin']))
                new.append(q)
        b['variants']=old[:1]+new+old[1:]
        assert len({v['id'] for v in b['variants']})==len(b['variants'])
        for v in b['campaignProfiles']+b['variants']:
            path=create(b,v,loc['xml_of'](v),loc,asc,out)
            gamefiles.append((path,bid+'/'+path.name))
            hashes.append(','.join([bid,v['id'],str(v['level']),hashlib.sha256(decode(v)).hexdigest(),hashlib.sha256(path.read_bytes()).hexdigest()]))
    assert added==set(root.rglob('*.xml'))
    (root/'checksums.csv').write_text('\n'.join(hashes)+'\n')
    allv=[p for b in data['builds'] for p in b['variants']+b['campaignProfiles']]
    n=len(allv)
    assert len({p['download'] for p in allv})==n==200
    assert len(added)==21
    meta=data['meta']
    meta['revision']='1.6'
    meta['notice']=f'{n} профилей, включая 40 этапов прокачки и 21 новый комплект на 90-м уровне. Урон основной атаки и модель боя показаны отдельно. Цены предложений на 15 декабря 2026 года. Проверки в игровом клиенте не было.'
    meta['sources']=[dict(title='Как выбрать автоматику',url=pub+'blob/main/docs/AUTOMATION-v1.6.md')]+[dict(title=t,url=pub+'tree/main/lab/results/v1.6/'+d) for d,t in titles.items()]+meta['sources']
    for source in meta['sources']:
        if source['title']=='Скачать офлайн-гайд':source['url']=pub+'raw/main/offline-guide-v1.6.zip'
    js=json.dumps(data,ensure_ascii=False,separators=(',',':'))
    (out/'data.json').write_text(js)
    (web/'data.json').write_text(js)
    html=(web/'index.html').read_text().replace('ПРОФИЛЕЙ_ВСЕГО',str(n))
    (out/'index.html').write_text(html)
    offline=html.replace('<link rel="stylesheet" href="./styles.css?v=16" />','<style>'+(web/'styles.css').read_text()+'</style>').replace('<script src="./app.js?v=16" defer></script>','')
    off.write_text(offline.replace('</body>','<script>window.OFFLINE='+js.replace('<',r'\u003c')+'</script><script>'+(web/'app.js').read_text()+'</script></body>'))
    archive('offline-guide-v1.6.zip',[(off,off.name)])
    archive('poe2-game-v1.6.zip',gamefiles)
    shutil.copyfile('poe2-game-v1.6.zip',out/'downloads/poe2-game-v1.6.zip')
    for kind in ['campaign','endgame']:
        archive(out/'downloads'/('campaign-profiles.zip' if kind=='campaign' else 'verified-profiles.zip'),[(out/p['download'],p['download'].split('/')[-1] if kind=='endgame' else '-'.join(p['download'].split('/')[-2:])) for p in allv if p['kind']==kind])
    print('Profiles',n,'campaign',40,'other',n-40)
    if '--release' in sys.argv:
        from roadmaps_v16 import make
        make(data)

if __name__=='__main__':
    build()
