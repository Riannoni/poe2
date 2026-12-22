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
SWAP = {
    'Weapon2':'Правый «Зелёный бивень» с +18 ловкости. Ядро душ Визомы даёт +150 меткости.',
    'Offhand2':'Левый «Зелёный бивень» с +11 ловкости. Ядро душ Квиполатля даёт +5% скорости атаки.',
}

REPORT = Path(__file__).resolve().parents[2] / 'lab/results/v3.3'
PROFILES = {64:'07-act6', 90:'07-200', 100:'07-100-ma-wither-event'}
KEY = {'Engage':'RB','Eviscerate':'X','Tear Through Reality':'Y','Blade Conduit':'LT+RB'}
NAMES = {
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
    'Physical Mastery':'Мастерство физического урона',
}
SPIRIT = ('С 64-го выключи «Танцующего с ветром» и «Призрачный танец». В обоих наборах включи «Богохульство» с «Отчаянием» за 60 духа. '
          'При 90 добавь «Час нужды», при 100 — «Точность I» в него, при 130 — «Измор», при 145 — «Каннибализм I» в «Час нужды». '
          'Ускорение перезарядки II духа не требует. Если не хватает, сними последнюю поддержку на 15 духа.')
CLEAR = 'Попади RB с двух бивней. Увидел заряды — нажми X один раз. Дай серии закончиться и повтори. При промахе подойди ближе и повтори RB.'
BOSS = 'По желанию начни с LT+RB по боссу с полным здоровьем. Дальше только RB → X. Если босс ушёл с земли, продолжай серию. Y побереги для выхода.'
SWORD = 'Y на I · «Прорыв сквозь реальность» даёт меч. Быстрые атаки II → Ускорение перезарядки II → Добивание II. Последнюю ставь с 64-го.'
INTRO = 'Два «Зелёных бивня» дают заряды для серии ударов. Попади «Наступлением», затем нажми «Потрошение». С 54-го используй рывок от меча.'
COST = {64:(29,78,38,129), 90:(32,135,42,119), 100:(27,124,37,119)}


def pack(plan):
    return json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode()


def setup(level):
    """Both the guide and the game's gem IDs come from the same PoB export."""
    root = ET.parse(REPORT/(PROFILES[level]+'.xml'))
    slots = {s[0].get('nameSpec'):s for s in root.findall('Skills/SkillSet/Skill')
             if s.get('enabled')!='false' and (not s.get('source') or s.get('source').startswith('Item:'))}
    rb,x,y,blade = COST[level]
    tips = {
        'Engage': ('Только II. Камень и амулет '+('+2' if level==64 else '+3')+
                   f' дают 16. На попадании получаешь три заряда ярости. Расход {rb} маны. Свирепость усиливает атаки отдельно.'),
        'Eviscerate': (f'Только I. Одно нажатие стоит {x} маны. Не прерывай серию нажатием RB. '+
                       {64:'На 64-м используй камень 15 с обычным качеством 20%. Меч +4 и амулет +2 повышают его до 21.',
                        90:'Поддержка «Эффективность I» снижает расход. Свирепость накапливай через RB.',
                        100:'С «Призмой убеждений» на +3 и мастерством итоговый уровень 31.'}[level]),
        'Tear Through Reality':f'Только I. Меч даёт рывок без отдельного камня. {y} маны, откат 2,87 с. Для обычного рывка стойка не нужна. Добивает редких и уникальных врагов, заряды сам не даёт.',
        'Blade Conduit':f'Только I. Один удар перед RB по неподвижной цели. «Поиск уязвимости» срабатывает на полном здоровье. Земля держится 6,4 с, расход {blade} маны. Можно пропустить целиком.',
        'Blasphemy': 'Вручную вложи «Отчаяние» в «Богохульство». Включи на обеих парах. Враги рядом теряют сопротивление хаосу. '+('На 64-м оба камня 15-го уровня. Предел «Отчаяния» — враги до 74-го.' if level==64 else 'Для полного комплекта оба камня 20/20.'),
        'Attrition':'30 духа на обоих комплектах. Каждые 2 секунды рядом с редким врагом или боссом урон ударов по нему растёт на 1%. В долгом бою включается добивание.',
        'Time of Need':('На 64-м нужно 72 силы. Со всеми поддержками занимает 55 духа. ' if level==64 else '')+'Исцеляет и снимает проклятия и стихийные состояния автоматически. Включи на обеих парах.',
        'Withering Presence':'На 100-м замени «Час нужды». Включи в обоих наборах. Держись рядом с боссом для накопления истощения.',
    }
    order = ['Engage','Eviscerate','Blade Conduit','Tear Through Reality','Blasphemy','Attrition',
             'Withering Presence' if level==100 else 'Time of Need']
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
    return cards, granted, plan


def rotation(stage, level):
    stage['skills'], stage['granted'], _ = setup(level)
    rb,x,_,_=COST[level]
    stage.update(clear=CLEAR,boss=BOSS+f' На связку RB → X оставь {rb+x} маны.')


def campaign(site, hero):
    hero['intro']=INTRO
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
            rotation(stage,64)
            stage['goal']=('До 64-го сохраняй связки акта V. С 64-го выбирай 07. Для 80 обычных очков и 4 очков Восхождения на этом маршруте сброс не нужен. '
                           'Два танца замени на проклятие и «Измор».' if i==5 else
                           'Продолжай 07. С 66-го при 116 интеллекта подними «Богохульство» и «Отчаяние» до 16, с 78-го при 137 — до 18. С амулетом +3 для RB достаточно камня 13.')
            if i>=6:
                stage['boss']=BOSS
                for s in stage['skills']+[stage['granted']]:
                    s['tip']={
                        'RB':'Только II. С амулетом +2 нужен камень 14, с +3 достаточно камня 13. Проверь итоговый уровень 16.',
                        'X':'Только I. Сохрани 20% обычного качества и достаточно маны для RB и X. Повышай уровень постепенно.',
                        'Y':'На I даёт меч. Добивание действует на редких и уникальных врагов.',
                        'LT+RB':'Открой бой до первого попадания, чтобы сработал «Поиск уязвимости».'
                    }.get(s['key'], {
                        'Богохульство':'Вложи «Отчаяние» вручную. Повышай уровень проклятия по мере роста уровня врагов.',
                        'Час нужды':'Сохрани камень 13, пока не поднимешь силу. Проверяй расход духа на обеих парах.',
                        'Измор':'Включи на двух парах. Эффект растёт в бою с боссом.',
                    }.get(s['name']))


def progression(doc):
    """Retain the starter links through 53. Switch skills and supports at their actual breakpoints."""
    old = {s['id']:s for s in doc['skills']}
    latest = {s['id']:s for s in setup(64)[2]}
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
                retained.append(dict(t,level_interval=[64,100]))
            early = {
                'Engage':'С 41-го только на II с двумя бивнями.',
                'Eviscerate':'С 41-го только на I, камень 11 требует по 41 силы и ловкости.',
                'BladeConduit':'С 31-го RB. С 41-го перенеси на LT+RB.',
                'TimeOfNeed':'До 64-го используй уровень 10 без поддержек.',
            }[name]
            s['additional_text']=next_row['additional_text'].split(' · ')[0]+' · '+early+' С 64-го используй '+next_row['additional_text'].split(' · ')[-1].replace('Камень ','камень ',1)
        elif name in ('WindDancer','GhostDance'):
            s['additional_text']=s['additional_text'].split('На картах')[0].strip()+' Сними при переходе на проклятие с 64-го.'
        s['support_skills']=retained
        rows.append(s)
    for s in latest.values():
        if s['id'].endswith('SkillGemDespair'):
            s['additional_text']+=' С 66-го оба камня 16, с 78-го 18 при 137 интеллекта.'
        rows.append(dict(s,level_interval=[64,100]))
    doc['skills']=rows


def finalize(site, entry):
    act = entry['stages'][5]
    act['gear'] = [row.copy() for row in GEAR]
    act['gear'][0][2] += ' · Набор II · '+SWAP['Weapon2']
    act['gear'][1][2] += ' · Набор II · '+SWAP['Offhand2']
    act['gems'] = [
        ['Изумруд','ItemEmerald','Eagle Ruin · 10% урона атак, 3% скорости атак, 14% бонуса критического урона и 13% урона ударами по редким и уникальным целям.'],
        ['Изумруд','ItemEmerald','Honour Creed · 11% урона атак, 3% скорости атак, 16% бонуса критического урона и 12% урона ударами по редким и уникальным целям.'],
    ]
    act['spiritOrder'] = SPIRIT
    act['goal'] = act['goal'].split(' Для комплекта на 64-й')[0]
    for i,level in [(7,90),(8,100)]:
        stage=entry['stages'][i]
        rotation(stage,level)
        if level==90:
            stage['goal']='07-200 · 110 очков, 8 Восхождения, три самоцвета и 142 духа. Вместо ручного восстановления щита работает «Измор». Для «Часа нужды» 19 нужно 114 силы.'
    for stage in entry['stages'][4:]:
        stage['gear'][1][2]+=' · '+SWORD
    for file,level in [('07.build',64),('07-jewels.build',64),('07-200.build',90),('07-max.build',100)]:
        path=site/'plans'/file
        doc=json.loads(path.read_bytes())
        basic=level==64
        if basic:
            progression(doc)
            doc['link']='https://xavoks-oura.jo3.org/poe2/#07/6/skills'
            prefix=('07 · Гнёзда на шагах 49 и 65. До 41-го X → A. С 41-го поставь два бивня на II и перенеси клинок на LT+RB. '
                    'С 54-го надень «Благослонность» на I и замени Y на умение меча. С 64-го при 145 духа сними оба танца. '
                    'На 90-м с 110 очками и 8 очками Восхождения выбери 07-200. ')
        else:
            doc['skills']=setup(level)[2]
            prefix=f'{level}-й уровень · '+('110 очков, 8 Восхождения. ' if level==90 else '123 очка, 8 Восхождения. ')+'Нужно 142 духа. '
        pair=sum(COST[level][:2])
        doc['description']=(prefix+'Только II — RB. Только I — X, Y, LT+RB. Попади RB, дождись зарядов, нажми X и дай серии закончиться. '
                            f'На {level}-м в примере нужно {pair} маны на RB и X. LT+RB по желанию один раз перед боем с боссом. '+SWORD+
                            ' Включи постоянные эффекты на обеих парах, «Отчаяние» вложи в «Богохульство». Держи ману выше 35%.')
        for item in list(doc['inventory_slots']):
            slot=item['inventory_id']
            lo,hi=item.get('level_interval',[1,100])
            if basic and slot=='Weapon1' and lo>=54 and 'Заряженный разрез · цель' in item['additional_text']:
                lines=item['additional_text'].splitlines()
                item['additional_text']='\n'.join([lines[0],'Потрошение · X на I. Власть хаоса, Бой вплотную I (с 60-го II), Эффективность I.',*lines[3:]])
            if basic and slot in SLOTS and lo<=64 and hi>=65:
                assert hi==65 and lo<64
                item['level_interval']=[lo,63]
                item=dict(item,level_interval=[64,65])
                doc['inventory_slots'].append(item)
                name,_,desc,_=GEAR[SLOTS.index(slot)]
                item['additional_text']=name+'\n'+desc.replace(' · ','\n')
            if slot=='Offhand1' and hi>=54 and 'Благослонность' in item['additional_text']:
                item['additional_text']+='\n'+SWORD
            if basic and slot in SWAP:
                item['additional_text']+='\nНа 64-м. '+SWAP[slot]
        path.write_bytes(pack(doc))
        if file=='07.build':
            (site/'witch'/file).write_bytes(path.read_bytes())
