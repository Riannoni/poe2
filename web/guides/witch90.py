"""Generate endgame guides and game plans from the same PoB snapshot."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from comparison import BUILDS

UI = Path(__file__).parent
REPORT = UI.parents[1] / 'lab/results/v2.8'
SLOTS = ('Weapon1','Offhand1','BodyArmour1','Helm1','Gloves1','Boots1','Belt1','Amulet1','Ring1','Ring2')
TAIL = ['SandswornSandals','PlateBelt','StellarAmulet','AmethystRing','PrismaticRing']
ART = {
    '08':['Machete','MoltenShortsword','VileRobe','BloodPrice','BoundCuffs',*TAIL],
    '09':['OrosSacrifice','RiseOfThePhoenix','VileRobe','MagusTiara','Treefingers',*TAIL],
}
ASC = {
    '08': [
        'Сначала расширь запас здоровья. Не начинай серию, если босс собирается уйти в неуязвимость.',
        'На четырёх очках остановись здесь. На нагруднике важен высокий энергетический щит.',
        'Похищение от чар не поддерживает удары мечами. Для атак нужны отдельные свойства на вещах и поддержки на A и LB.',
        'Для готовой сборки возьми последний узел этой ветки. Проверь восстановление здоровья без убийств на одиночной цели.',
    ],
    '09': [
        'До смены восхождения проверь защиту от огня и хаоса.',
        'Подготовь запас здоровья. На этом этапе одного резервирования пока недостаточно для бонусов при малом здоровье.',
        'С двумя пассивками Беидата останется 827 из 2 433 здоровья. Это включает бонусы при малом здоровье.',
        'Включи адскую гончую из восхождения. Ей не нужен отдельный неогранённый камень.',
    ],
}
TIPS = {
    'SkillGemPerforate':'Разрушай броню. Оставь камень 12, иначе возрастёт расход здоровья.',
    'SkillGemEviscerate':'Трать заряд на основной паре. Перед новой серией проверь здоровье.',
    'SkillGemSkewer':'Оставь 12-й уровень. Для похищения здоровья нужно попадать по противнику.',
    'SkillGemRendingDash':'Оставь для выхода из опасной зоны. Убийство рывком даёт заряд для X.',
    'SkillGemTimeOfNeed':'Включи вместе с остальными постоянными умениями.',
    'SkillGemEngage':'Привяжи только к паре II. После попадания возвращайся к основному оружию.',
    'SkillGemHeraldOfAsh':'Включи для зачистки групп.',
    'SkillGemElementalWeakness':'Используй вручную на редких врагах и боссах.',
    'SkillGemAttrition':'Оставь включённым для затяжных боёв.',
}


def skill_rows(plan, blood):
    rows = []
    for group in plan['skills']:
        gem = group['id'].rsplit('/',1)[1]
        name, level, *keys = group['additional_text'].split(' · ')
        if gem == 'SkillGemVulnerability':
            rows.append(dict(id='SkillGemBlasphemy', name='Богохульство', key='',
                             tip='В плане показана «Беззащитность». Вложи её с поддержкой вручную и включи ауру.',
                             supports=['Беззащитность','Возвышенное проклятие']))
            continue
        tip = TIPS[gem]
        if not blood and gem=='SkillGemEviscerate':
            tip = 'Нужен заряд ярости. При нехватке маны замени «Власть огня» на «Эффективность II».'
        if not blood and gem=='SkillGemEngage':
            tip = 'Необязательно. На максимуме пламени Оро даёт заряды. На второй паре недоступны бонусы щита.'
        rows.append(dict(id=gem,name=name,key=keys[0] if keys else '',tip=f'Камень {level}. '+tip,
                         supports=[s['additional_text'] for s in group['support_skills']]))
    if not blood:
        rows.insert(0,dict(id='SkillGemInfernalStep',name='Адский шаг',key='A',
                           tip='Встроен в «Жертву Оро». В расчёте уровень 18. Пятую поддержку ставь при наличии гнезда. Следи за щитом.',
                           supports=['Стихийное оружие II','Бой вплотную II','Власть огня','Быстрые атаки II','Казнь III']))
        rows.append(dict(id='SkillGemSummonInfernalHound',name='Адская гончая',key='',
                         tip='Открывается за восемь очков восхождения в этом маршруте. Включи вручную.',supports=[]))
    return rows


def equipment(plan, code):
    items = {slot['inventory_id']:slot['additional_text'] for slot in plan['inventory_slots']}
    gear = []
    for i,(slot, icon) in enumerate(zip(SLOTS, ART[code], strict=True)):
        text = items[slot]
        if icon=='Treefingers':
            text=text.replace('Древохваты с +18 силы и гнездом дают','Древохваты · С +18 силы и гнездом дают')
        name, desc = text.split('\n' if '\n' in text else ' · ',1)
        if i<2:
            desc += ' · Набор II · '+items[slot[:-1]+'2'].replace('\n',' · ')
        if code=='08' and i in (6,8,9):
            desc += ' · С «Кровавой ценой» бонусы маны можно заменить защитой.'
        gear.append([name,'Item'+icon,desc,i in ((3,) if code=='08' else (0,1,4))])
    return gear


def witch_guide(site, code):
    blood = code=='08'
    filename = code+'-200.build'
    plan = json.loads((REPORT/filename).read_bytes())
    spec = ET.parse(REPORT/(code+'.xml')).find('Tree/Spec')
    assert spec.get('ascendancyInternalId') == plan['ascendancy'] == ('Witch2' if blood else 'Witch1')
    tree = json.loads((UI/'witch90.json').read_bytes())[code]
    nodes, gems = [], []
    for n,(point, (key,x,y,major,node)) in enumerate(zip(plan['passives'][:110],tree['coords'],strict=True),1):
        assert key==point['id']
        line, _, branch = point['additional_text'].partition('\n')
        step,name = line.split(' · ',1)
        parent = int(branch.removeprefix('От шага ')) if branch else n-1
        if key.startswith('jewel_slot'):
            title,desc = name.split(' · ',1)
            icon = {'Рубин':'ItemRuby','Изумруд':'ItemEmerald','Сердце Колодца':'ItemHeartOfTheWell'}[title]
            gems.append([title,icon,desc])
            point['additional_text']=step+' · Гнездо для самоцвета\n'+name+('\n'+branch if branch else '')
            name='Гнездо для самоцвета'
        nodes.append([name,parent,x,y,major,node])
    assert len(gems)==3 and {row[-1] for row in nodes} <= set(map(int,spec.get('nodes').split(',')))
    trials=[p['additional_text'].splitlines()[0].split(' · ')[1] for p in plan['passives'][110:]]
    plan['link']=f'https://xavoks-oura.jo3.org/poe2/#{code}/8/tree'
    if not blood:
        plan['description']=plan['description'].replace('На втором наборе RB для зарядов.', 'RB на втором наборе по желанию. При 10 накоплениях пламени заряды даёт Оро.')
    (site/'plans'/filename).write_bytes(json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode())
    _,name,_,_,style,pool,hit,metric,reason,overview,clear,boss,note,price=next(b for b in BUILDS if b[0]==code)
    if blood:
        intro='Снимай броню «Перфорацией», возвращай здоровье ударами и расходуй его на «Потрошение». Для зарядов через RB нужна вторая пара мечей.'
        traits=['Физические атаки обходятся без конверсии урона в хаос.', 'Серия расходует жизнь. Промах «Наступлением» оставит без новых зарядов.']
        defense='Проверь похищение на обеих руках. Не используй X в момент неуязвимости цели.'
    else:
        intro='Прыгай к противнику «Адским шагом». На максимуме пламени меч сам даёт заряды для «Потрошения».'
        traits=['На десяти накоплениях пламени можно играть с мечом и щитом без переключения оружия.', 'Серия прыжков расходует щит. При снижении максимума сопротивления огню урон по себе растёт.']
        defense='Цель — 87% огня. Щит даёт +5% к максимуму, ядро душ Пухварте +2%, три рубина +3%, помазание «Неестественная стойкость» при пяти красных поддержках ещё +2%.'
    extras=[s['additional_text'].replace('\n',' · ') for s in plan['inventory_slots'] if s['inventory_id']=='Flask1']
    stage=dict(clear=clear,boss=boss,goal=overview,skills=skill_rows(plan,blood),gear=equipment(plan,code),gems=gems,
               flasks=extras,pool=pool,hit=hit,metric=metric,price=price,note=note)
    return dict(name=name,style=style+' · ур. 90',origin='Ведьма',ascName='Маг крови' if blood else 'Инферналистка',
                intro=intro,traits=traits,defense=defense,asc=ASC[code],trials=trials,stages=[stage],
                nodes=nodes,edges=tree['edges'],file=filename,standalone=True,spirit=11 if blood else 52)
