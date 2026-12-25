"""07. Derive the two-button rotation and plans from the validated profiles."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

SLOTS = ('Weapon1','Offhand1','BodyArmour1','Helm1','Gloves1','Boots1','Belt1','Amulet1','Ring1','Ring2')
GEAR = [
    ['Меч командира','ItemCommanderSword',
     'Honour Stinger · +4 к ближнему бою только на I · 25% скорости атаки · 18–29 физического, 73–105 огнём, 6–89 молнией · Замени железо на «Руна агонии Фенумы» для 13% дополнительного урона хаосом.',False],
    ['Благослонность','ItemBenevolence',
     'Меч командира · 44 силы и 62 ловкости · 138–332 хаосом · +14,67% к шансу критического удара · Переводит физический и стихийный урон в хаос. · Руна охоты Фаррул для 50% увеличения урона атак по редким и уникальным целям.',True],
    ['Наряд мистика','ItemMysticRaiment',
     'Chimeric Suit · +219 здоровья · +118 щита и 39% его увеличения · +36% огня и молнии, +14% хаоса · Оставь обе большие руны железа.',False],
    ['Тиара волшебника','ItemMagusTiara',
     'Oblivion Keep · +154 здоровья до руны · +47 щита и 92% его увеличения · +47% огня, +36% холода, +14% хаоса · Безупречная руна тела даёт ещё 90 здоровья.',False],
    ['Длань мудрости и деяния','ItemHandOfWisdomAndAction',
     '+22 ловкости и +24 интеллекта · Урон молнией за каждые 20 интеллекта, скорость атаки за каждые 20 ловкости. · Идол кабана даёт свирепость при попадании в ближнем бою.',True],
    ['Искусные сандалии','ItemElaborateSandals',
     'Eagle Dash · 25% скорости движения · +29 интеллекта · +31% огня, +36% холода, +18% молнии · Руна погони Фаррул доводит скорость до 30%.',False],
    ['Длинный ремень','ItemLongBelt',
     'Vortex Bind · 2 ячейки оберегов · +26 силы · +158 здоровья и +105 маны · +50% молнии, +16% хаоса',False],
    ['Лунный амулет','ItemLunarAmulet',
     'Spirit Charm · +2 к ближнему бою на обоих комплектах · +48 духа · +45% максимума щита, +56% регенерации маны, +19% холода · Помазание «Острый клинок».',False],
    ['Кольцо с аметистом','ItemAmethystRing',
     'Phoenix Whorl · 1–45 молнией к атакам · +110 здоровья и +91 маны · +60% регенерации маны · +40% молнии, +33% хаоса',False],
    ['Радужное кольцо','ItemPrismaticRing',
     'Corruption Grip · 1–25 молнией к атакам · +106 здоровья и +102 маны · +31 интеллекта, +42% регенерации маны · +9% всех стихий, ещё +38% холода',False],
]
MAP_GEAR = {
    'BodyArmour1':['Нечестивое облачение','ItemVileRobe',
        'Tempest Cloak · 676 щита и +230 здоровья · +35% огня, +17% холода и хаоса, +33% молнии · Идол кролика и безупречная руна железа.',False],
    'Boots1':['Богатые тапочки','ItemLuxuriousSlippers',
        'Apocalypse Stride · 35% скорости движения, 170 щита, +33 интеллекта, +43% огня и 15% редкости · Большая руна ледника даёт +18% холода.',False],
    'Amulet1':['Лунный амулет','ItemLunarAmulet',
        'Spirit Charm · +2 к ближнему бою, +48 духа, +19% холода, +56% регенерации маны · Качество на защиту 20%, +27 щита и +54% максимума щита. Сохрани «Острый клинок».',False],
}
SWAP = {
    'Weapon2':'Правый «Зелёный бивень» с +18 ловкости. Ядро душ Визомы даёт +150 меткости.',
    'Offhand2':'Левый «Зелёный бивень» с +11 ловкости. Ядро душ Квиполатля даёт +5% скорости атаки.',
}

REPORT = Path(__file__).resolve().parents[2] / 'lab/results/v3.4'
PROFILES = {64:'07-act6', 65:'07-65', 66:'07-66', 76:'07-76', 90:'07-budget', 100:'07-100-ma-wither-event'}
KEY = {'Engage':'RB','Eviscerate':'X','Tear Through Reality':'Y','Blade Conduit':'LT+RB','Shock and Awe':'LB','Whispers of the Damned':'LT+X'}
NAMES = {
    'Whispers of the Damned':'Шёпот проклятых', 'Raging Cry':'Свирепый клич',
    'Heavy Projectiles II':'Тяжёлые снаряды II', 'Shock and Awe':'Шок и трепет', 'Glorious Carnage':'Славная резня', 'Herald of Thunder':'Вестник грома',
    'Lightning Attunement':'Власть молний', 'Living Lightning II':'Живая молния II',
    'Engage':'Наступление', 'Eviscerate':'Потрошение', 'Tear Through Reality':'Прорыв сквозь реальность',
    'Blade Conduit':'Проводящий клинок', 'Attrition':'Измор', 'Time of Need':'Час нужды',
    'Blasphemy':'Богохульство', 'Despair':'Отчаяние', 'Withering Presence':'Истощающее присутствие',
    'Chaos Attunement':'Власть хаоса', 'Close Combat II':'Бой вплотную II', 'Rage III':'Свирепость III',
    'Rapid Attacks II':'Быстрые атаки II', 'Cooldown Recovery II':'Ускорение перезарядки II',
    'Efficiency I':'Эффективность I', 'Efficiency II':'Эффективность II', 'Culling Strike II':'Добивание II',
    'Astral Projection':'Астральная проекция', 'Find Weakness':'Поиск уязвимости',
    'Prolonged Duration II':'Продление II', 'Magnified Area II':'Увеличенная область II',
    'Precision I':'Точность I', 'Cannibalism I':'Каннибализм I', 'Clarity II':'Ясность ума II',
    'Heightened Charges':'Возвышенные заряды', 'Heightened Curse':'Возвышенное проклятие',
    "Esh's Radiance":'Сияние Иш',
}
SPIRIT = ('С 64-го выключи «Танцующего с ветром» и «Призрачный танец». В обоих наборах включи «Богохульство» с «Отчаянием» за 60 духа. '
          'При 90 добавь «Час нужды», при 100 — «Точность I» в него, при 130 — «Измор» до 65-го или «Вестник грома» с 66-го, при 145 — «Каннибализм I» в «Час нужды». '
          'Ускорение перезарядки II духа не требует. Если не хватает, сними последнюю поддержку на 15 духа.')
CLEAR = 'Попади RB с двух бивней. Увидел заряды — нажми X один раз. Дай серии закончиться и повтори. При промахе подойди ближе и повтори RB.'
BOSS = 'По желанию начни с LT+RB по боссу с полным здоровьем. Дальше только RB → X. Если босс ушёл с земли, продолжай серию. Y побереги для выхода.'
SWORD = 'Y на I · «Прорыв сквозь реальность» даёт меч. Быстрые атаки II → Ускорение перезарядки II → Добивание II. Последнюю ставь с 64-го.'
INTRO = 'Два «Зелёных бивня» дают заряды для серии ударов. Попади «Наступлением», затем нажми «Потрошение». С 54-го используй рывок от меча.'
COST = {64:(29,78,38,129), 65:(29,93,38,129), 66:(29,79,38,129), 76:(35,97,35,119), 90:(32,131,42,119), 100:(32,138,37,119)}


PACK = ('Обычная группа — RB → X. Несколько редких рядом — попади RB с бивнями, дождись зарядов, нажми LT+X в толпе и сразу X. '
        'Дай серии закончиться. Повторяй RB → X, пока враги связаны. LB при 50 Славы между сериями.')
MAP_GOAL = ('На 66–75 оставь связки конца акта VI. С 76-го подними «Потрошение», «Богохульство» и «Отчаяние» до 17. '
            'Добавь клич для толпы и «Поиск уязвимости» четвёртым в RB. На 99 обычных очках возьми «Спагеттификацию» и оставь 6 очков Восхождения.')

def pack(plan):
    return json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode()


def controls(text):
    return text.replace('LT+RB','L2').replace('LT+X','R1').replace('RB','A').replace('LB','R2')


def setup(level):
    """Both the guide and the game's gem IDs come from the same PoB export."""
    folder = REPORT.parent/'v3.8'
    root = ET.parse(folder/(PROFILES[level]+'.xml'))
    slots = {s[0].get('nameSpec'):s for s in root.findall('Skills/SkillSet/Skill')
             if s.get('enabled')!='false' and (not s.get('source') or s.get('source').startswith('Item:'))}
    rb,x,y,blade = COST[level]
    curse = ('Камни 15-го уровня. На 66-м повысь оба до 16 при 116 интеллекта.' if level<=65 else
             'Камни 16-го уровня. На 76-м подними до 17.' if level==66 else
             'Оба камня 17/20. В третье гнездо добавь «Возвышенное проклятие». На 78-м при 137 интеллекта можно перейти на 18.' if level==76 else
             'Для полного комплекта оба камня 20/20.')
    tips = {
        'Shock and Awe':'Только I. При 50 Славы нажми LB между сериями. Набирай Славу шоком и убийствами. Пока усиление активно, новая Слава для него не копится. На 16-м уровне нужно 52 маны. Начать можно с камня 13/0.',
        'Herald of Thunder':'Обе пары. 30 духа вместо «Измора». Для камня 14 нужно 103 ловкости. Убей атакой врага под шоком, затем продолжай бить для разрядов. На одиночном боссе можно вернуть «Измор».',
        'Engage': ('Только II. Камень и амулет '+('+2' if level<90 else '+3')+
                   f' дают 16. При попадании получаешь три заряда ярости. Расход {rb} маны. Свирепость усиливает атаки отдельно.'),
        'Eviscerate': ('Только I. Не прерывай серию нажатием RB. ' +
                       ('Меч +4 и амулет +2 дают уровень 21. С тремя поддержками X стоит 78 маны. '
                        'С 65-го поставь «Сияние Иш» четвёртой. С ней X стоит 93 маны, RB + X стоят 122. С «Эффективностью II» вместо I — 79 и 108. Удары хаосом могут наложить шок.'
                        if level<90 else f'Стоимость X с Иш и «Эффективностью II» — {x} маны. Сохрани Иш четвёртой. '+
                        ('С амулетом +3 и мечом +4 итоговый уровень 27. Свирепость накапливай через RB.' if level==90 else
                         'С «Призмой убеждений» на +3 итоговый уровень 30.'))),
        'Tear Through Reality':f'Только I. Меч даёт рывок без отдельного камня. {y} маны, откат 2,87 с. Для обычного рывка стойка не нужна. Добивает редких и уникальных врагов, заряды сам не даёт.',
        'Blade Conduit':f'Только I. Один удар перед RB по неподвижной цели. «Поиск уязвимости» срабатывает на полном здоровье. Земля держится 6,4 с, расход {blade} маны. На геймпаде выбери врага правым стиком. Если круг под ногами, проверь режим цели. Вблизи можно сменить проекцию на «Эффективность I».',
        'Blasphemy': 'Вручную вложи «Отчаяние» в «Богохульство». Включи на обеих парах. Враги рядом теряют сопротивление хаосу. '+curse,
        'Attrition':'30 духа на обоих комплектах. Каждые 2 секунды рядом с редким врагом или боссом урон ударов по нему растёт на 1%. В долгом бою включается добивание.',
        'Time of Need':('На 64-м нужно 72 силы. Со всеми поддержками занимает 55 духа. ' if level<90 else '')+'Исцеляет и снимает проклятия и стихийные состояния автоматически. Включи на обеих парах.',
        'Withering Presence':'На 100-м замени «Час нужды». Включи в обоих наборах. Держись рядом с боссом для накопления истощения.',
    }
    order = ['Engage','Eviscerate','Blade Conduit','Tear Through Reality','Blasphemy','Attrition',
             'Withering Presence' if level==100 else 'Time of Need']
    if level>=76:
        tips['Whispers of the Damned']=('Только I. В радиусе 6 м клич связывает врагов на 9,7 с. Бей хаосом по связанным целям. '
            '«Свирепый клич» даёт 4 свирепости за каждые 5 единиц угрозы. Затраты — 55 маны и 3% щита с «Горизонтом событий».')
        if level==76:
            tips['Engage']='Только II. Камень 15 и амулет +2 дают уровень 17. Попади двумя бивнями для зарядов. Расход 35 маны.'
            tips['Eviscerate']='Только I. С мечом +4 и амулетом +2 получишь уровень 23. Расход 97 маны. Сохрани Иш четвёртой, пятыми поставь «Возвышенные заряды».'
            tips['Time of Need']='Включи на обеих парах. В этом комплекте с тремя поддержками занимает 57 духа. Снимает проклятия и стихийные состояния.'
            tips['Shock and Awe']='Только I. При 50 Славы нажми LB между сериями. Расход 45 маны.'
        tips['Engage']+=' Если гнёзд три, Большая сфера златокузнеца откроет четвёртое. «Поиск уязвимости» действует на задетых врагов с полным здоровьем.'
        tips['Blade Conduit']=f'Только I. По желанию один раз на стоячей цели. Расход {blade} маны. Если есть один «Поиск уязвимости», отдай его RB.'

    if level>=66:
        if level>=90:
            tips['Shock and Awe']='Только I. При 50 Славы нажми LB между сериями. Усиление длится около 20,7 с, расход 48 маны. Пока оно действует, новая Слава для него не копится.'
        tips['Shock and Awe']+=' Третья поддержка усиливает сами разряды на 15%, но они летят на 30% медленнее. Если мешает, поставь ещё один экземпляр «Власти хаоса».'
        tips['Herald of Thunder']+=' С «Увеличенной областью II» радиус разряда растёт с 1 до 1,2 м. Дополнительный дух не нужен.'
        if level==66:
            tips['Eviscerate']='Только I. Сохрани «Сияние Иш» четвёртой. С 66-го поставь «Эффективность II» в третье гнездо вместо I. X стоит 79 маны, RB → X стоит 108. На II у «Наступления» по-прежнему «Эффективность I».'
        order[5:6]=['Shock and Awe','Herald of Thunder']
    if level>=76:
        order.insert(2,'Whispers of the Damned')
    assert set(order)==set(slots)
    cards, plan = [], []
    for name in order:
        gem,*links = slots[name]
        title, key = NAMES[name], KEY.get(name,'')
        names = [NAMES[t.get('nameSpec')] for t in links]
        tip = 'Камень '+gem.get('level')+'/'+gem.get('quality')+'. '+tips[name] if name!='Tear Through Reality' else tips[name]
        card = dict(name=title,key=key,id=gem.get('gemId').split('/')[-1],supports=names,tip=tip)
        if name=='Tear Through Reality':
            granted=card
            continue
        cards.append(card)
        if name=='Blasphemy':
            # BuildPlanner represents a nested curse by the curse gem. The meta gem is assigned manually.
            gem,links = links[0],[]
            text = 'Отчаяние · Вложи в «Богохульство» по порядку. '+' → '.join(names)+'. '+tips[name].split('. ',1)[1]
        else:
            text = ' · '.join(filter(None,[title,key,tip]))
        plan.append(dict(id=gem.get('gemId'),additional_text=text,support_skills=[
            dict(id=t.get('gemId'),additional_text=NAMES[t.get('nameSpec')]) for t in links]))
    if level>=90:
        for card in cards+[granted]:
            card['key']=controls(card['key'])
            card['tip']=controls(card['tip'])
        for skill in plan:
            skill['additional_text']=controls(skill['additional_text'])
    return cards, granted, plan


def rotation(stage, level):
    stage['skills'], stage['granted'], _ = setup(level)
    rb,x,_,_=COST[level]
    stage.update(clear=CLEAR,boss=BOSS+f' На связку RB → X оставь {rb+x} маны.')
    if level>=76:
        stage['clear']=PACK
        stage['boss']=f'Один босс — RB → X за {rb+x} маны. При появлении подкреплений вставь LT+X после RB. На полную связку нужно {rb+x+55} маны. Y оставь для отхода.'
    if level==76:
        stage['spiritOrder']=('На обеих парах включи «Богохульство» с «Отчаянием» за 60 духа, «Час нужды» с поддержками за 57 и «Вестник грома» за 30. '
                              'Итого 147 из 148. Клич дух не резервирует.')
    if level>=90:
        stage['boss']+=' В затяжном бою один на один можно заменить вестника на «Измор» за те же 30 духа.'
        sustain='«Час нужды»' if level==90 else '«Истощающее присутствие»'
        stage['spiritOrder']=('На обеих парах включи «Богохульство» с «Отчаянием», '+sustain+' с «Ясностью ума II» и «Вестник грома». '
                              'С поддержками требуется 142 духа. «Шок и трепет» тратит ману при активации.')


def route_data(filename):
    return json.loads(Path(__file__).with_name(filename).read_text())


def campaign(site, hero):
    route=route_data('hybrid-path.json')
    hero.update(nodes=route['nodes'],edges=route['edges'])
    hero['name']='Гибридный потрошитель'
    hero['style']='Потрошение хаосом и разряды молний'
    hero['intro']=INTRO+' С 66-го добавь «Шок и трепет» на LB и «Вестник грома» для зачистки.'
    hero['defense']='Начинай с полным щитом. Рывок на Y оставь для выхода из опасной зоны. Дай щиту восстановиться перед следующей группой.'
    for i,stage in enumerate(hero['stages']):
        if i in (2,3):
            stage['clear']=('До 41-го используй X → A. С 41-го ' if i==2 else '')+CLEAR
            stage['boss']='LT+RB по желанию. После попадания RB нажми X и дождись конца серии. Y оставь для отхода.'
        if i==4:
            stage['skills']=[r for r in stage['skills'] if r['key'] not in ('A','LB','Y')]
            stage['granted']=setup(64)[1]
            stage['granted'].update(supports=stage['granted']['supports'][:2],tip='Умение «Благослонности» на I. Перенеси Y на меч. Стойка для рывка не нужна.')
            stage.update(clear=CLEAR,boss='На боссе используй LT+RB по желанию, затем RB → X. Отходи через Y.',
                         goal='С 54-го надень «Благослонность» слева на I. Перенеси Y на «Прорыв сквозь реальность». На II оставь два бивня. До смены меча следуй акту IV.')
        if i>=5:
            rotation(stage,76 if i>=6 else 66)
            stage['goal']=('До 64-го сохраняй связки акта V и первые 4 очка Восхождения. '
                           'На 64-м включи проклятие и «Измор». На 65-м вставь Иш четвёртой в X. На 66-м замени «Измор» на «Вестник грома», добавь LB и замени «Эффективность I» в X на II.' if i==5 else MAP_GOAL)


def progression(doc):
    """Retain the starter links through 53. Switch skills and supports at their actual breakpoints."""
    old = {s['id']:s for s in doc['skills']}
    latest = {s['id']:s for s in setup(65)[2]}
    rows = []
    for gem,s in old.items():
        name = gem.split('SkillGem')[-1]
        lo,hi=s.get('level_interval',[1,100])
        if lo>=64:
            continue
        end = min(hi,53 if name in ('Skewer','RendingDash','ChargedSlash') else 63)
        next_row=latest.pop(gem,None)
        s['level_interval']=[lo,100 if next_row else end]
        retained=[]
        for link in s.get('support_skills',[]):
            a,b=link.get('level_interval',[lo,hi])
            if a<=end:
                link['level_interval']=[a,min(b,end)]
                retained.append(link)
        if next_row:
            for t in next_row['support_skills']:
                first = 65 if t['additional_text']=='Сияние Иш' else 64
                if name=='Eviscerate' and t['additional_text']=='Эффективность I':
                    retained.append(dict(t,level_interval=[first,65]))
                    new_x=next(s for s in setup(66)[2] if s['id']==gem)
                    retained.append(dict(new_x['support_skills'][2],level_interval=[66,100]))
                else:
                    retained.append(dict(t,level_interval=[first,100]))
            early = {
                'Engage':'С 41-го только на II с двумя бивнями.',
                'Eviscerate':'С 41-го только на I, камень 11 требует по 41 силы и ловкости.',
                'BladeConduit':'С 31-го RB. С 41-го перенеси на LT+RB.',
                'TimeOfNeed':'До 64-го используй уровень 10 без поддержек.',
            }[name]
            s['additional_text']=next_row['additional_text'].split(' · ')[0]+' · '+early+' '+next_row['additional_text'].split(' · ')[-1].replace('Камень ','С 64-го камень ',1)
            if name=='Eviscerate':
                s['additional_text']='Потрошение · X только на I. С 65-го поставь Иш четвёртой. С 66-го замени третью поддержку на «Эффективность II». На 66-м X стоит 79 маны, RB → X стоит 108.'
        elif name in ('WindDancer','GhostDance'):
            s['additional_text']=s['additional_text'].split('На картах')[0].strip()+' Сними при переходе на проклятие с 64-го.'
        s['support_skills']=retained
        rows.append(s)
    for s in latest.values():
        end=65 if s['id'].endswith('SkillGemAttrition') else 100
        rows.append(dict(s,level_interval=[64,end]))
    for gem in setup(66)[2]:
        if gem['id'].endswith(('SkillGemShockAndAwe','SkillGemHeraldOfThunder')):
            rows.append(dict(gem,level_interval=[66,100]))
    upgrades = {s['id']:s for s in setup(76)[2]}
    for s in rows:
        new=upgrades.pop(s['id'],None)
        if not new:
            continue
        if s['id'].endswith(('SkillGemEngage','SkillGemEviscerate')):
            s['support_skills'].append(dict(new['support_skills'][-1],level_interval=[76,100]))
        name=s['id'].split('SkillGem')[-1]
        s['additional_text']={
            'Engage':'Наступление · RB только на II с двумя бивнями с 41-го. Для трёх зарядов нужен итоговый уровень 16+. С амулетом +2 возьми камень 14, на 76-м — 15. В четвёртое гнездо поставь «Поиск уязвимости». Попади по цели с полным здоровьем.',
            'Eviscerate':'Потрошение · X только на I. С 65-го Иш четвёртой, с 66-го «Эффективность II» третьей. На 76-м камень 17/20, пятыми «Возвышенные заряды». Уровень 23 с мечом +4 и амулетом +2. Дай серии закончиться.',
            'BladeConduit':'Проводящий клинок · С 31-го RB. С 41-го LT+RB только на I. Необязателен. Если «Поиск уязвимости» один, с 76-го переставь его в RB.',
            'TimeOfNeed':'Час нужды · До 64-го уровень 10 без поддержек. С 64-го уровень 13. С 76-го в комплекте на 148 духа используй 14 на обеих парах.',
            'Despair':'Отчаяние · Вложи в «Богохульство» вручную. С 64-го оба камня 15, с 66-го 16, с 76-го 17/20. Включи на обеих парах. Вложение с 76-го — Отчаяние → Увеличенная область II → Возвышенное проклятие.',
            'ShockAndAwe':'Шок и трепет · LB только на I. Нажми при 50 Славы между сериями. Камень 15 стоит 45 маны, 16 — 52. Уже прокачанный камень можно оставить.',
            'HeraldOfThunder':'Вестник грома · 30 духа на обеих парах вместо «Измора». Убей атакой цель под шоком. Продолжай бить для разрядов. Уровень 13–14 по ловкости.',
        }[name]
    assert len(upgrades)==1
    warcry=next(iter(upgrades.values()))
    assert warcry['id'].endswith('SkillGemWhispersOfTheDamned')
    rows.append(dict(warcry,level_interval=[76,100]))
    doc['skills']=rows


def finalize(site, entry):
    route=route_data('hybrid-path.json')
    from atlas07 import VERSION, atlas_stage, extend_plan
    budget_route=route_data('hybrid-budget.json')
    final=route_data('hybrid-peak.json')
    entry['budget'].update(nodes=budget_route['nodes'],edges=budget_route['edges'])
    entry['peak'].update(nodes=final['nodes'],edges=final['edges'])
    act = entry['stages'][5]
    entry['peak']['stats'][0]='65 518 → 81 672'
    entry['peak']['stats'][-1]='+110'
    act['gear'] = [row.copy() for row in GEAR]
    act['gear'][0][2] += ' · Набор II · '+SWAP['Weapon2']
    act['gear'][1][2] += ' · Набор II · '+SWAP['Offhand2']
    act['gems'] = [
        ['Изумруд','ItemEmerald','Eagle Ruin · 10% урона атак, 3% скорости атак, 14% бонуса критического урона и 13% урона ударами по редким и уникальным целям.'],
        ['Изумруд','ItemEmerald','Honour Creed · 11% урона атак, 3% скорости атак, 16% бонуса критического урона и 12% урона ударами по редким и уникальным целям.'],
    ]
    act['spiritOrder'] = SPIRIT
    maps=entry['stages'][6]
    act['clear']='С 66-го включи «Вестник грома» вместо «Измора». '+CLEAR+' При 50 Славы нажми LB между сериями.'
    act['boss']=BOSS+' На 66-м с Иш и «Эффективностью II» запасай 108 маны на RB и X, ещё 52 на LB.'
    rotation(maps,76)
    maps['goal']=MAP_GOAL
    maps['gems'][1][2]+=' До шага 110 достаточно двух изумрудов. Для 07-200 поставь «Сердце Колодца» в гнездо 65 и перенеси второй изумруд в гнездо 110.'
    maps['gear']=[MAP_GEAR.get(slot,row).copy() for slot,row in zip(SLOTS,act['gear'])]
    act['goal'] = act['goal'].split(' Для комплекта на 64-й')[0]
    for i,level in [(7,90),(8,100)]:
        stage=entry['stages'][i]
        rotation(stage,level)
        if level==90:
            stage['goal']='07-200 · 110 очков, 8 Восхождения, три самоцвета и 142 духа. Сравнительный профиль PoB. Шаги 103–105 отличаются от основного маршрута. Если сохраняешь защиту и «Оздоровление», продолжай 07. Сохрани Иш и «Эффективность II», оставь пятыми «Возвышенные заряды». Для «Часа нужды» 19 нужно 114 силы.'
        else:
            stage['goal']=('07-max · 123 очка, 8 Восхождения и 142 духа. Оставь «Вестник грома» и LB. Замени «Час нужды» на «Истощающее присутствие», '
                           'а «Возвышенные заряды» на «Свирепость III» в X. На амулете нужна «Чакра мысли», в дереве — «Призма убеждений» с +3 к «Потрошению».')
        for field in ('boss','clear','goal','spiritOrder'):
            stage[field]=controls(stage[field])
    for stage in entry['stages'][4:]:
        stage['gear'][1][2]+=' · '+SWORD
    maps['t12']=atlas_stage(maps)
    entry['intro']=INTRO+' На Т12–Т13 включи «Оздоровление» и проверь, что «Потрошение» всегда возвращает комплект I.'
    entry['traits']=[entry['traits'][0], 'Добудь заряды попаданием «Наступления». Привязку каждого боевого умения к оружию проверь в игре вручную.']
    for file,level in [('07.build',64),('07-200.build',90),('07-max.build',100)]:
        path=site/'plans'/file
        doc=json.loads(path.read_bytes())
        basic=level==64
        doc['name']={64:'07 · Гибридный потрошитель · '+VERSION,90:'07-200 · Гибридный потрошитель · 90',100:'07-max · Гибридный потрошитель · 100'}[level]
        if file=='07.build':
            doc['passives']=route['passives']
        elif level==90:
            # Keep the jewel recommendations attached to their physical socket IDs.
            notes={p['id']:p['additional_text'].partition(chr(10))[2] for p in doc['passives'] if p['id'].startswith('jewel_slot')}
            doc['passives']=[p.copy() for p in budget_route['passives']]
            for point in doc['passives']:
                if point['id'] in notes:
                    point['additional_text']=point['additional_text'].splitlines()[0]+'\n'+notes[point['id']]
        elif level==100:
            doc['passives']=final['passives']
        if basic:
            progression(doc)
            doc['link']='https://xavoks-oura.jo3.org/poe2/#07/7/skills'
        else:
            doc['skills']=setup(level)[2]
            extra=('У 07-200 на 110 очков шаги 103–105 отличаются от 07 версии 3.9. Сверь дерево перед переходом. Гнёзда на 49, 65 и 110. ' if level==90 else '123 очка. ')
            pair=sum(COST[level][:2])
            doc['description']=(f'{level}-й уровень · '+extra+'8 Восхождения, 142 духа. Раскладка профиля PoB. Только II — RB. Только I — X, Y, LT+RB, LT+X и LB. '
                                'Постоянные эффекты включи на обеих парах. Вложи «Отчаяние» в «Богохульство». При 50 Славы нажми LB между сериями. '
                                f'В толпе нажми LT+X после удачного RB и сразу X. На RB и X вместе нужно {pair} маны. '+SWORD)
        if not basic:
            doc['description']=controls(doc['description'])
        for item in list(doc['inventory_slots']):
            slot=item['inventory_id']
            lo,hi=item.get('level_interval',[1,100])
            if basic and slot=='Weapon1' and lo>=54 and 'Заряженный разрез · цель' in item['additional_text']:
                lines=item['additional_text'].splitlines()
                item['additional_text']='\n'.join([lines[0],'Потрошение · X на I. Власть хаоса, Бой вплотную I (с 60-го II), Эффективность I (с 66-го II).',*lines[3:]])
            if basic and slot in SLOTS and 66<=lo<80:
                assert hi<80
                doc['inventory_slots'].remove(item)
                continue
            if basic and slot in SLOTS and lo<=64 and hi>=65:
                assert hi==65 and lo<64
                item['level_interval']=[lo,63]
                item=dict(item,level_interval=[64,79])
                doc['inventory_slots'].append(item)
                name,_,desc,_=GEAR[SLOTS.index(slot)]
                item['additional_text']=name+'\n'+desc.replace(' · ','\n')
                if slot in MAP_GEAR:
                    item['level_interval']=[64,75]
                    name,_,desc,_=MAP_GEAR[slot]
                    doc['inventory_slots'].append(dict(item,level_interval=[76,79],additional_text=name+'\n'+desc.replace(' · ','\n')))
            if slot=='Offhand1' and hi>=54 and 'Благослонность' in item['additional_text']:
                item['additional_text']+='\n'+SWORD
            if basic and slot in SWAP:
                item['additional_text']+='\nНа 64-м. '+SWAP[slot]
            if slot=='Weapon1' and hi>=65:
                item['additional_text']+=('\nПотрошение · С 65-го «Сияние Иш» в четвёртое гнездо на X. Урон хаосом от X может наложить шок.' if basic else
                                          '\nПотрошение · «Сияние Иш» в четвёртом гнезде позволяет наложить шок уроном хаосом. После убийства атакой врага под шоком следующие удары запускают Вестника грома.')
        if basic:
            extend_plan(doc, maps['t12'], SLOTS)
        path.write_bytes(pack(doc))
        if file=='07.build':
            (site/'witch'/file).write_bytes(path.read_bytes())
            (site/'plans/07-jewels.build').write_bytes(path.read_bytes())
