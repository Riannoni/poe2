"""Create the Russian tables and verifiable data archive. Python 3.10+."""
import base64
import csv
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import sys
import zlib

folder = Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent / 'cycle'))
from model import simulate, DATA

def frozen(name):
    return json.loads(gzip.decompress((folder / (name+'.json.gz')).read_bytes()))

def freeze(name, rows):
    raw=json.dumps(rows,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()
    (folder / (name+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))

def csv_table(name, rows):
    with (folder/name).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)

def classify(p):
    if p['metrics']['SpiritUnreserved']<0:
        return 'Дефицит духа'
    if any(' parse ' not in msg for msg in p['problems']):
        return 'Проверить требования'
    if p['problems']:
        return 'Разобраны не все свойства'
    return 'Без замечаний в срезе'

if len(sys.argv)>1:
    work=Path(sys.argv[1])
    for name in ['meta','extra']:
        data=json.loads((work/(name+'.json')).read_text())
        assert not data['errors'], data['errors']
        freeze(name,data)
native=frozen('meta')
extra=frozen('extra')
inputs={s['id']:s for s in frozen('inputs')}
league=frozen('league')
assert len(native['results'])==69 and len(native['swaps'])==45 and len(inputs)==18
assert not native['errors'] and not extra['errors']
assert len(league['dagger']['top'])==len(league['swordfresh']['top'])==100
for d in inputs.values():
    assert hashlib.sha256(zlib.decompress(base64.urlsafe_b64decode(d['code']+'==='))).hexdigest()==d['sha256']
    if d['id']!='CL':
        listing = league[d['key']]['top'][d['rank']-1]
        assert d['listing_dps']==listing['damage']
m={(p['mode'],p['id']):p for p in native['results']}
classes={'Master at Arms':'Мастер оружия','Knight':'Рыцарь','Martial Artist':'Мастер единоборств','Assassin':'Убийца',
    'Acolyte of Chayula':'Служитель Чаюлы','Lich':'Лич','Chronomancer':'Хрономант','Stormweaver':'Ткач бурь'}
tiers={'practical90':'Сильные вещи','ideal100':'Выбранный финал','moderate90':'Умеренные вещи'}
rows=[['ID','Восхождение','Уровень','Тип','Рейтинг сайта, тыс.','Условия источника','Общий босс','Общий босс и награды','Макс. физ. удар','Сопротивление хаосу, %','Точность, %','Мана в секунду без похищения','Свободный дух','Статус','Источник']]
for p in native['results']:
    if p['mode']!='matched': continue
    id_=p['id']
    d=inputs.get(id_,{})
    v=p['metrics']
    if d:
        assert d['sha256']==p['sha256']
        source=round(m['source',id_]['metrics']['TotalDPS'])
        neutral=round(m['neutral',id_]['metrics']['TotalDPS'])
    else:
        source=neutral=''
        idb,tag=id_.rsplit('-',1)
        path=folder.parent/'gear'/(idb+'-90.xml') if tag=='moderate90' else folder.parents[1]/'v1.2'/'profiles'/(id_+'.xml')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==p['sha256'],id_
    rows.append([id_,classes[p['ascendancy']],p['level'],('Автор' if id_=='CL' else 'Лига') if d else tiers[tag],
         d.get('listing_dps','').rstrip('k'),source,neutral,round(v['TotalDPS']),v['PhysicalMaximumHitTaken'],v['ChaosResist'],
         v['HitChance'],round(v['netNoLeech'],1),v['SpiritUnreserved'],classify(p),d.get('url','')])
csv_table('comparison.csv',rows)
resource_rows=[['ID','Условия','Оружие','Жизнь','Энергетический щит','Макс. физ. удар','Шанс блока, %',
 'Огонь, %','Холод, %','Молния, %','Хаос, %','Макс. удар хаосом','Сила, запас','Ловкость, запас','Интеллект, запас',
 'Свободный дух','Расход маны/с','Регенерация маны/с','Похищение маны/с по PoB','Расход здоровья/с','Неразобранные свойства, шт.']]
weapons={'One Hand Sword':'Одноручный меч','Two Hand Sword':'Двуручный меч','Shield':'Щит','Dagger':'Кинжал'}
modes={'matched':'Босс и награды','neutral':'Босс','source':'Условия кода'}
for p in native['results']:
    v=p['metrics']
    resource_rows.append([p['id'],modes[p['mode']],' + '.join(weapons[g['type']] for _,g in sorted(p['gear'].items())),
        v['Life'],v['EnergyShield'],v['PhysicalMaximumHitTaken'],v['BlockChance'],v['FireResist'],v['ColdResist'],v['LightningResist'],
        v['ChaosResist'],'Невосприимчивость' if v['ChaosBaseTakenHitMult']==0 else v['ChaosMaximumHitTaken'],
        *[v[k]-v.get('Req'+k,0) for k in ('Str','Dex','Int')],v['SpiritUnreserved'],
        *[round(v[k],1) for k in ('ManaPerSecondCost','ManaRegenRecovery','ManaLeechRateTotal','LifePerSecondCost')],
        sum(' parse ' in msg for msg in p['problems'])])
csv_table('resources.csv',resource_rows)
gems={
    'Ancestral Call II':'Зов предков II','Ancestral Crescendo':'Крещендо предков','Brutality II':'Жестокость II',
    'Chaos Attunement':'Власть хаоса','Clash':'Стычка','Close Combat II':'Бой вплотную II','Concentrated Area':'Средоточие',
    'Crescendo II':'Крещендо II','Defy II':'Неповиновение II',"Dominus' Grasp":'Хватка Владыки',
    'Efficiency II':'Эффективность II','Electrocute':'Электризация','Elemental Armament II':'Стихийное оружие II',
    'Elemental Focus':'Концентрация стихий','Execute II':'Казнь II','Execute III':'Казнь III','Heft':'Тяжесть',
    'Innervate':'Возбуждение','Lightning Attunement':'Власть молний','Lightning Mastery':'Мастерство молнии',
    'Magnified Area II':'Увеличенная область II',"Rakiata's Flow":'Поток Ракиаты','Rapid Attacks II':'Быстрые атаки II',
    "Rigwald's Ferocity":'Свирепость Ригвальда','Stoicism II':'Стоицизм II',"Vorana's Siege":'Осада Вораны',
}
links=[['ID','Умение','Уровень камня','Поддержки в исходной связке','Набор оружия при экспорте','Набор оружия при проверке']]
for p in native['results']:
    if p['mode']!='matched': continue
    first={'Charged Slash':'Заряженный разрез','Shadow Assault':'Нападение из тени'}[p['metrics']['effect']]
    links.append([p['id'],first,p['gemLevel'],' · '.join(gems[v] for v in p['links']),p['originalSet'],p['set']])
csv_table('gems.csv',links)
with ZipFile(folder/'imports.zip','w') as archive:
    for key in sorted(inputs):
        info=ZipInfo(key+'.txt',(2026,12,15,0,0,0))
        archive.writestr(info,inputs[key]['code']+'\n',compress_type=ZIP_DEFLATED)
changes=[['Наша сборка','Источник поддержек','Исходный урон/с','Замена, урон/с','Изменение, %','Мана/с без похищения','Применимость всех поддержек','Атрибуты и дух','Перебор камней происхождения']]
for p in native['swaps']:
    changes.append([p['id'],p['donor'],round(p['baseline']),round(p['TotalDPS']),round((p['TotalDPS']/p['baseline']-1)*100,2),
         round(p['netNoLeech'],1),'Да' if p['supported'] else 'Нет','Хватает' if p['validSnapshot'] else 'Проверить','Есть' if p['lineageIssues'] else 'Нет'])
csv_table('links.csv',changes)
with ZipFile(folder/'imports.zip') as archive:
    assert not archive.testzip() and len(archive.namelist())==18
    for key in inputs:
        assert archive.read(key+'.txt').decode().strip()==inputs[key]['code']
tests={'base':'Без изменений','belt-low-life':'Условие пояса, мало здоровья',
 'no-flames':'Без огней, с учётом пояса при наличии',
 'ten-flames-ten-withered':'10 огней и 10 уровней истощения, с учётом пояса при наличии',
 'crescendo':'Крещендо II','weapons-D1':'Оба кинжала D1','weapons-D4':'Оба кинжала D4',
 'belt-alone':'Пояс D1 и его условие','belt-execute':'Пояс D1, его условие и Казнь III'}
assert len(extra['cycles'])==20 and len(extra['results'])==58
def trial(p):
    v=p['metrics']
    return [p['id'],tests[p['test']],round(v['TotalDPS']),v['Life'],v['EnergyShield'],v['ChaosResist'],
            round(v['netNoLeech'],1),v['SpiritUnreserved'],'Хватает' if p['attributesAndSpiritOK'] else 'Проверить']
csv_table('sensitivity.csv',[['ID','Опыт','Урон в секунду','Здоровье','Щит','Сопротивление хаосу, %','Мана/с без похищения',
 'Свободный дух','Атрибуты и дух']]+[trial(p) for p in extra['results']])
# Each row represents a scenario, not a game recording. A free-mana upper envelope
# keeps the result from being prejudiced towards mana-regeneration builds.
panels=dict(extra['cycles'])
for ident, row in DATA['original'].items():
    panels[ident+'-base']=row
    if ident in DATA['repeat']:
        b=DATA['repeat'][ident]['boss'].copy()
        b['finalSpeed']=row['boss']['strike']['Speed']
        b['shadeSpeed']=row['boss']['shade']['Speed']
        panels[ident+'-repeat']={'boss':b}
scenarios=[]
for key,panel in sorted(panels.items()):
    ident,mode=key.rsplit('-',1) if key.startswith('MM-') else key.split('-',1)
    dag='strike' in panel['boss']
    if mode=='matched':
        assert abs(panel['boss']['strike' if dag else 'base']['TotalDPS']-m['matched',ident]['metrics']['TotalDPS'])<0.1,key
    for free in (False,True):
        for route in (['native','hands','pair','three','cap'] if dag else ['native','self']):
            selected=panel
            if dag and route in ('three','cap'):
                selected={'boss':dict(panel['boss'],limit=3 if route=='three' else panel['boss'].get('limit',5))}
            result=simulate('meta',ident,'three' if route=='cap' else route,30,1,custom=selected,free_mana=free)
            result.update(mode=mode,route=route,unlimited=free)
            scenarios.append(result)
freeze('cycles',scenarios)
titles={'matched':'Общая точка','belt':'С условием пояса','no-flames':'Без огней, с учётом пояса при наличии',
       'base':'Сильные вещи','repeat':'С «Крещендо II»'}
routes={'native':'Штатная атака','hands':'Две руки без теней','pair':'До одной тени','three':'До трёх теней','cap':'По пределу теней','self':'С собственным шоком'}
csv_table('cycles.csv',[['ID','Условия','Модель','Мана','Средний урон/с за 30 с','Суммарный урон','Вклад прямых ударов','Вклад теней','Расход маны','Ожидание маны, с','Опоздавшие рывки']]
    +[[s['build'],titles[s['mode']],routes[s['route']],'Без ограничения' if s['unlimited'] else 'Только регенерация',
       s['dps'],s['damage'],s['main'],s['shade'],round(s['manaCost'],1),s['wait'],s['lateShade']] for s in scenarios])
print(len(rows)-1,'profiles,',len(changes)-1,'swaps,',len(extra['results']),'sensitivity cases,',len(scenarios),'timelines')

