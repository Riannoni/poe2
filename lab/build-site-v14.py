from pathlib import Path
import xml.etree.ElementTree as ET
import re, json, runpy, hashlib, sys, os, copy, base64, zlib, shutil, zipfile
os.chdir(Path(__file__).resolve().parents[1])
root=Path('lab/results/v1.4')
web=Path('web')
out=Path('dist')
off=Path('planner-v1.4.html')
pub='https://github.com/Riannoni/poe2/'
locale=runpy.run_path('lab/localize-v13.py')
slots={'Weapon 1':'Правая рука','Weapon 2':'Левая рука','Body Armour':'Нагрудник','Helmet':'Шлем','Gloves':'Перчатки','Boots':'Сапоги','Belt':'Пояс','Amulet':'Амулет','Ring 1':'Кольцо 1','Ring 2':'Кольцо 2','Flask 1':'Флакон жизни','Flask 2':'Флакон маны','Charm 1':'Оберег 1','Charm 2':'Оберег 2','Charm 3':'Оберег 3'}
words={'Crown of Eyes':'Корона глаз','Threaded Light':'Нить света','Woven Focus':'Плетёный фокус','Vermeil Circlet':'Киноварный венец','Sacred Focus':'Священный фокус','Omen Sceptre':'Скипетр предвестия','Malice':'Злость','Vaal Crest Shield':'Гербовый щит ваал','Crescendo II':'Крещендо II','Rarity: NORMAL':'Редкость — обычный','Rarity: UNIQUE':'Редкость — уникальный','Grants Skill: Level 14 Malice':'Дарует «Злость» уровня 14','Greatsword':'Двуручный меч','Raise Shield':'Поднять щит','Grants Skill: Raise Shield':'Дарует «Поднять щит»','Spectral Kris':'Призрачный крис','Heightened Curse':'Возвышенное проклятие','Blasphemy':'Богохульство','Enfeeble':'Слабость','Despair':'Отчаяние','Increases and Reductions to Spell damage also apply to Attacks':'Увеличения и уменьшения урона от чар также действуют на атаки','20% more Spell Damage':'На 20% больше урона от чар','10% increased Spell Damage per 10 Spirit':'10% увеличения урона от чар за каждые 10 Духа','12% increased Spell Damage per 10 Spirit':'12% увеличения урона от чар за каждые 10 Духа'}
words.update(runpy.run_path('lab/ru-v14.py')['words'])
words['8% increased Spell Damage per 10 Spirit']='8% увеличения урона от чар за каждые 10 Духа'
untranslated=set()
def tr(x):
    x=re.sub(r'\{[^}]*\}','',x).strip()
    s=words.get(x,locale['tr'](x))
    if re.search('[a-zA-Z]{2,}',re.sub(r'\b[IVX]+\b','',s)):untranslated.add(x)
    return s
def extract(x):
    items=[]
    it=x.find('Items')
    active=it.find("ItemSet[@id='%s']"%it.get('activeItemSet','1'))
    for slot,label in slots.items():
        w=active.find(f"Slot[@name='{slot}']")
        if w is None or w.get('itemId','0')=='0':continue
        r=it.find("Item[@id='%s']"%w.get('itemId')).text
        ls=[l.strip() for l in r.strip().splitlines() if l.strip() and not l.startswith('Base Type Id:')]
        if ls[0]=='Rarity: RARE':ls.pop(1)
        title=tr(ls[1])
        items.append(dict(slot=label,name=title,raw='\n'.join(tr(l) for l in ls if not l.startswith(('Variant:','Selected Variant:','Crafted:','Prefix:','Suffix:')))))
    gemset=x.find('Skills')
    active=gemset.find("SkillSet[@id='%s']"%gemset.get('activeSkillSet','1'))
    skills=[]
    for group in active.findall('Skill'):
        gs=[g for g in group.findall('Gem') if g.get('enabled')!='false']
        if not gs or group.get('source')=='Default Attack':continue
        def name(g,first=False):
            lvl=g.get('level','1')
            q=g.get('quality','0')
            return tr(g.get('nameSpec'))+((' · ур. '+lvl) if first or int(lvl)>1 else '')+(f' · кач. {q}%' if q not in ('0','nil') else '')
        skills.append(dict(name=name(gs[0],True),enabled=group.get('enabled')!='false',supports=[name(g) for g in gs[1:]]))
    return items,skills
def read(p):return json.loads(Path(p).read_text())
def decode(v):return zlib.decompress(base64.urlsafe_b64decode(v['code']+'==='))
def tree(x):return set(x.find('Tree/Spec').get('nodes').split(','))
def store(v,raw):
    f=out/v['download']
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes(raw)
    v['code']=base64.urlsafe_b64encode(zlib.compress(raw,9)).decode()
    assert decode(v)==raw
if __name__=='__main__' and '--lex' in sys.argv:
    for folder in ['campaign','gear','solo','auto','cycle/final']:
        for p in (root/folder).rglob('*.xml'):extract(ET.parse(p))
    print(sorted(untranslated))
    sys.exit(0)

data=read(web/'base-v13.json')
if (out/'downloads').is_dir():
    for path in (out/'downloads').rglob("MM-*.xml"):path.unlink()
for name in ['app.js','index.html','styles.css']:
    out.mkdir(exist_ok=True)
    shutil.copyfile(web/name,out/name)
metricFields='level dps es life mana physMaxHit eleMaxHit netMana hitChance resists spirit notes'.split()
def revise(src,v,row,file):
    raw=file.read_bytes()
    if row.get('sha256'):assert hashlib.sha256(raw).hexdigest()==row['sha256'],file
    x=ET.fromstring(raw)
    assert tree(x)==tree(ET.fromstring(decode(src))),('tree',file)
    assert int(x.find('Build').get('level'))==int(row['level'])
    v.update({k:row[k] for k in metricFields})
    v['items'],v['skills']=extract(x)
    v['conditions']=[]
    v['plan']['skills']=[g['name']+(' — '+', '.join(g['supports']) if g['supports'] else '') for g in v['skills'] if g['enabled']]
    active={g['name'].split(' ·')[0]:g for g in v['skills'] if g['enabled']}
    assert v['mainSkill'] in active,(v['mainSkill'],file,list(active))
    v['actions']=[action for action in src['actions'] if action in active]
    v['buttons']=len(v['actions'])
    auto=[]
    if 'Вестник грома' in active:auto+=['«Вестник грома» запускается после убийства врага под шоком. На одиночной цели без помощников не рассчитывайте на него.']
    if 'Час нужды' in active:auto+=['«Час нужды» периодически восстанавливает здоровье и снимает проклятия и стихийные состояния.']
    if 'Мрачная сделка' in active:auto+=['«Мрачная сделка» даёт тьму при критических ударах.']
    if 'Зазубренная кромка' in active:auto+=['«Зазубренная кромка» даёт осколки при извлечении проколов.']
    if 'Злость' in active or 'Скипетр предвестия' in str(v['items']):auto+=['«Злость» накладывает критическую уязвимость на врагов поблизости. В расчёте нет заранее набранных зарядов.']
    if 'Богохульство' in active:
        curse=active['Богохульство']['supports'][0].split(' ·')[0]
        auto+=[f'«Богохульство» поддерживает «{curse}» только вблизи противника.']
    if v['kind']=='campaign':
        v['manaScope']='Непрерывная основная атака'
        v['tradeoff']=f"При 75% времени атаки и одном применении каждого вспомогательного умения за 12 с баланс {row['netManaMixed']:+.1f} маны/с.".replace('.',',',1)
        if int(v['level'])>=75:v['plan']['transition']='Сохраните комплект для карт, пока новый обеспечивает требования камней, ману и сопротивления. Сравните одно и то же умение на одной цели.'
        v['flow']['safety']=[v['tradeoff'],v['notes']]
        v['plan']['steps']=[s.replace('необработанного камня','неогранённого камня') for s in v['plan']['steps']]
        v['changes']=[s for s in v['changes'] if not re.search(r'ур\. |маны в секунду|уровень камня',s)]
        if not v['changes']:v['changes']=['Сравните основную связку и требования камней с предыдущим этапом.']
        if int(row['level'])==75 and 'Клинок ночи' in active:v['plan']['transition']='На следующем этапе по боссу считается «Нападение из тени», здесь — «Клинок ночи». Сравнивать их цифры урона напрямую нельзя. Сначала соберите тени и закройте сопротивления.'
    else:
        triggered=any(n.startswith('Сотворение чар') for n in active)
        if triggered:auto+=['«Слабость» срабатывает после накопления энергии. До первого срабатывания защита ниже.']
        v['automatic']=' '.join(auto) or 'Дополнительные автоматические эффекты не заложены.'
        v['manaScope']='Модель активной панели без флакона и похищения'
        if v['id'].startswith('solo-'):v['manaScope']='Основная атака и вспомогательные умения'
        v['plan']['title']=v['choice']
        v['plan']['stage']=v['label']
        v['plan']['steps']=[src['plan']['steps'][0],'Сверьте требования и сопротивления после замены вещей. Проверьте стоимость всей панели на одиночной цели.',('Для основной атаки установите камни поддержки в порядке ниже. Дополнительные умения пригодятся на боссах.')]
        v['plan']['gear']=[a['slot']+' — '+a['name'] for a in v['items'] if a['slot'] in ('Правая рука','Левая рука','Шлем','Нагрудник','Амулет')]
        if row.get('attributes') and 'str' in row['attributes']:
            v['plan']['gear']+=['Нужно по расчёту — '+', '.join(name+' '+str(row['attributes'][k][1]) for k,name in zip(('str','dex','int'),('сила','ловкость','интеллект')))+'.']
        dag='Нападение из тени' in active
        v['flow']['clear']=(['Войдите под «Покровом» и зачистите группу «Клинком ночи». Оставьте «Нападение из тени» для выживших.'] if dag else ['Держите «Заряженный разрез» на основной кнопке. Используйте «Песчаное очищение» для смены стойки, когда нужен удар на ходу.'])
        v['flow']['boss']=(['Создайте тени «Бесплотными ножами», если есть время на подготовку.','Из «Покрова» примените «Нападение из тени». Вблизи доводите серию до завершающего удара.','«Затмение» оставьте на длинное окно урона. В показателе основной атаки нет гарантии попадания всех теней.'] if dag else ['Подготовьте «Разрез земли» перед безопасным окном.','Атакуйте «Заряженным разрезом». Если шок нестабилен, подключите «Проводящий клинок» в зоне досягаемости.','Прерывайте серию для уклонения. Урон снарядов и клинков не включён в цифру выше.'])
        if 'Отчаяние' in active:
            if 'Отчаяние' not in v['actions']:v['actions'].append('Отчаяние')
            v['flow']['boss'].insert(0,'Перед длинной фазой наложите «Отчаяние» вручную. Не обновляйте его перед уходом босса.')
        if 'Богохульство' in active or triggered:v['flow']['boss'].insert(0,auto[-1])
        v['flow']['safety']=['Следите за запасом маны после серии. Флакон оставьте для ошибки или долгого боя.']
        if 'Оздоровление' in active:v['flow']['safety']+=['«Оздоровление» помогает после потери энергетического щита.']
        if 'Временной разрыв' in active:v['flow']['safety']+=['При потере защиты вернитесь «Временным разрывом», если прежняя позиция безопасна.']
        if v['id'].startswith('solo-') and 'щит ваал' in str(v['items']):v['flow']['safety']+=['В расчёте учтён пассивный блок. По желанию назначьте активный блок ещё на одну кнопку.']
        v['buttons']=len(v['actions'])
        v['changes']=[('Основная атака на боссе меняется с «Клинка ночи» на «Нападение из тени». По группам сохраните «Клинок ночи».' if dag else 'Сравнивайте оба меча с учётом их скорости. После перехода на одно оружие проверьте урон и в готовой стойке.')]+[s for s in v.get('changes',[]) if s.startswith('Добавьте') and not triggered and not dag]
    assert v['actions'],file
    store(v,raw)
def rows(d):
    p=root/d/'summary.json'
    return read(p) if p.is_file() else []
for b in data['builds']:
    bid=b['id']
    dag=bid in ('MM-01B','MM-02A')
    b['meta14']=('У сильного Лича на двух кинжалах 26 553 урона/с основной атакой. Лидер с поясом «Наследие труса» в модели получает 22 329 при нуле огней Чаюлы и 86 999 при десяти. Перенос пояса на Лича снижает сопротивление хаосу до 40%. Выбор для теней — «Крещендо II», если успевают оба завершающих удара.' if dag else 'У сильного Грозового лича 133 249 урона/с основной атакой. Максимум в пересчитанной пятёрке — 122 165, но есть проблемы требований и чтения свойств. Сильные вещи Лича целиком на рынке не подтверждены. Лидерство по скорости боя не установлено.')
    old=b['variants']
    for v in old:
        store(v,decode(v))
        v['tier']='Дорогие ориентиры'
        if v['id']=='practical90':v['choice']='Эталон · 90'
        v['label']='Расчётная цель · '+v['label']
        v['tradeoff']='Очень сильные вещи. Собираемость всего комплекта на рынке не подтверждена. '+v.get('tradeoff','')
    fresh=[]
    for row in rows('campaign'):
        if row['buildId']!=bid:continue
        v=next(x for x in b['campaignProfiles'] if int(x['level'])==int(row['level']))
        revise(copy.deepcopy(v),v,row,root/'campaign'/f"{bid}-{row['level']}.xml")
    price='8' if dag else '9'
    for folder,code,label,cost in [
      ('gear/entry','entry90','Торговля · камень 18',f'Два оружия за {price} сфер возвышения. С основной связкой с нуля около '+('34,2' if dag else '31,2')+' сферы. Броня, украшения и другие навыки оплачиваются отдельно.'),
      ('gear','field90','Редкие вещи · камень 17','Парное оружие с тремя полезными свойствами, без рун и самоцвета. Сравнивайте с этим комплектом варианты второй руки.'),
      ('gear/cheap','cheap90','Торговля · камень 19','Те же два недорогих оружия. Небольшой прирост за дорогой камень. Сначала используйте находки.'),
      ('gear/upgrade','upgrade90','Оружие с уровнями','Пара стоит '+('4 божественные сферы' if dag else '15 божественных сфер')+' до рун и доводки качества. Остальные предметы рассчитаны отдельно.'),
      ('solo','','',''),('auto','','',''),('cycle/final','','','')]:
        for row in rows(folder):
            if row['buildId']!=bid:continue
            level=int(row['level'])
            path=root/folder/row.get('file',f'{bid}-{level}.xml')
            src=next(x for x in old if x['id']==('practical90' if level==90 else 'ideal100'))
            v=copy.deepcopy(src)
            key=code or folder.split('/')[0]+'-'+path.stem.removeprefix(bid+'-')
            title=label or row.get('label') or ('Крещендо · '+{'simple':'без проклятия','manual':'ручное','aura':'аура'}[row['profile']])
            tier='Снаряжение' if code else {'solo':'Вторая рука','auto':'Автоматика · дорогие вещи','cycle/final':'Комбинации с тенями'}[folder]
            desc=cost or row.get('tradeoff') or ('Сильный комплект с дорогими предметами. '+('Порог с поправкой к модели PoB указан при активном проклятии.' if row.get('corrected') else 'Проверьте цену в здоровье, Духе и слотах.'))
            if folder=='solo':
                if key in ['solo-lightAura','solo-tradeAura','solo-lowAura','solo-strongAura']:
                    desc='Расчётная цель. Точного нагрудника в продаже не нашли. '+desc
                if key in ['solo-budget18','solo-better18']:
                    desc='Клинок и нагрудник из объявлений, остальные предметы подобраны в PoB. '+desc
                    title='Фокус · '+str(row['spirit']['total']-144)+' Духа на броне'
            v.update(id=key,choice=title,label=f'{level} · {title}',tier=tier,tradeoff=desc,download=f'downloads/{bid}-{key}.xml')
            revise(src,v,row,path)
            fresh.append(v)
    fresh.sort(key=lambda p:0 if p['tier']=='Снаряжение' else 1 if p['id'] in ['solo-budget18','solo-better18'] else 2)
    b['variants']=fresh+old
    b['guideUrl']=pub+'blob/main/docs/START-v1.4.md#'+bid.lower()
    assert len({x['id'] for x in b['variants']})==len(b['variants'])
    b['everyday']='«Покров» → «Клинок ночи» → «Нападение из тени» по сильной цели.' if dag else '«Заряженный разрез» и «Песчаное очищение» под рукой. '+('«Временной разрыв» держите для отступления.' if bid=='MM-03B' else '«Разрывающий рывок» оставьте для перемещения.')
allv=[p for b in data['builds'] for p in b['variants']+b['campaignProfiles']]
n=len(allv)
assert len({p['download'] for p in allv})==n
meta=data['meta']
meta['revision']='1.4'
meta['notice']=f'В {n} профилях 40 этапов кампании. Расчёты PoB для основной атаки зависят от цели и комплекта. Цены предложений на 15 декабря 2026 года, лига Conquerors of Wraeclast. Порог удара не гарантирует выживание. Прохождение в клиенте не проверялось.'
meta['sources']=[dict(title=t,url=pub+'tree/main/lab/results/v1.4/'+d) for d,t in [('market','Торговля и цены'),('gear','Слабые и дорогие вещи'),('solo','Щит, фокус и скипетр'),('meta','Игроки с poe.ninja'),('cycle','Полный цикл'),('auto','Автоматизация'),('campaign','Прокачка')]]+meta.get('sources',[])
js=json.dumps(data,ensure_ascii=False,separators=(',',':'))
(out/'data.json').write_text(js)
# Keep a complete payload in the checkout for a static preview.
(web/'data.json').write_text(js)
html=(web/'index.html').read_text().replace('ПРОФИЛЕЙ_ВСЕГО',str(n))
(out/'index.html').write_text(html)
offline=html.replace('<link rel="stylesheet" href="./styles.css?v=14" />','<style>'+(web/'styles.css').read_text()+'</style>').replace('<script src="./app.js?v=14" defer></script>','')
off.write_text(offline.replace('</body>','<script>window.OFFLINE='+js.replace('<',r'\u003c')+'</script><script>'+(web/'app.js').read_text()+'</script></body>'))
def archive(name,files):
    with zipfile.ZipFile(name,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p,a in files:
            zi=zipfile.ZipInfo(a,(2026,12,15,0,0,0))
            z.writestr(zi,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
archive('offline-guide-v1.4.zip',[(off,off.name)])
for kind in ['campaign','endgame']:
    archive(out/'downloads'/('campaign-profiles.zip' if kind=='campaign' else 'verified-profiles.zip'),[(out/p['download'],p['download'].split('/')[-1] if kind=='endgame' else '-'.join(p['download'].split('/')[-2:])) for p in allv if p['kind']==kind])
print('Profiles',n,'campaign',len(rows('campaign')),'other',n-40,'untranslated',sorted(untranslated))
if '--release' in sys.argv:
    assert not untranslated
    assert len(allv)==148 and len(rows('campaign'))==40 and len(rows('gear/entry'))==5
    assert all(any(v['id']=='solo-lightAura' for v in b['variants']) for b in data['builds'])
