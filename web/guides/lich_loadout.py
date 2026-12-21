"""07. Keep the nine socketed skills separate from the sword's granted action."""
import json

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
TEAR = dict(id='SkillGemTearThroughReality', name='Прорыв сквозь реальность', key='LT+LB',
            supports=['Власть хаоса','Бой вплотную II','Ускорение перезарядки II'],
            tip='Умение левого меча I. Отдельный камень не вырезай. Используй для перемещения или перед RB. В четвёртое гнездо по желанию добавь «Быстрые атаки II».')
SWORD = 'LT+LB на I. «Прорыв сквозь реальность» даёт меч. ' + ' → '.join(TEAR['supports']) + '. Четвёртая по желанию — «Быстрые атаки II».'
SPIRIT = ('60 духа — два танца без поддержек. При 90 добавь «Час нужды», при 100 — «Ясность ума I», '
          'при 110 — «Точность I», при 130 — «Живучесть I», при 145 — «Каннибализм I». '
          'Если духа мало, убирай в обратном порядке. Проверь оба комплекта.')
CD = 'Ускорение перезарядки II'
NAMES = {'Быстрые атаки II':'MartialTempoTwo','Свирепость III':'RageThree',
         'Увеличенная область II':'MagnifiedEffectTwo','Точность I':'Precision',
         'Каннибализм I':'Cannibalism','Живучесть I':'Vitality',CD:'IngenuityTwo'}
ADDITIONS = {'RendingDash':['Быстрые атаки II'], 'Engage':['Свирепость III'],
             'BladeConduit':['Увеличенная область II'], 'WindDancer':['Точность I','Каннибализм I'],
             'GhostDance':['Живучесть I',CD], 'TimeOfNeed':[CD]}
TIPS = {
    'Engage':'Для трёх зарядов на II нужен уровень 16. Камень 14 и амулет +2 дают 16. Свирепость III можно временно заменить на II. Свирепость и заряды ярости работают отдельно.',
    'BladeConduit':'На I ставь под босса. С четвёртой поддержкой радиус растёт с 3 до 3,6 м. В модели на 64-м нужно 98 маны. Земля держится 6,4 с, перезарядка 4,29 с.',
    'RendingDash':'На I добивай подсвеченную цель для заряда. Третья поддержка ускоряет атаку. На 64-м нужно 75 маны.',
    'WindDancer':'Камень 4. С обеими поддержками нужно 55 духа. «Точность I» помогает попасть через RB. «Каннибализм I» добавляй последним, он полезен на зачистке.',
    'GhostDance':'Камень 10. С тремя поддержками нужно 60 духа. Время восстановления заряда в модели — 7,95 с.',
    'TimeOfNeed':'Камень 10. Нужно 30 духа, 51 силы и 22 интеллекта. С поддержкой срабатывает каждые 6,5 с.',
    'Eviscerate':'Камень 15 с обычным качеством 20% требует по 62 силы и ловкости. На I меч +4 и амулет +2. Нажми X один раз после появления зарядов и дай серии закончиться.',
}


def pack(plan):
    return json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode()


def campaign(site, hero):
    for key in ('file','respec'):
        path = site/'plans'/hero[key]
        plan = json.loads(path.read_bytes())
        for skill in plan['skills']:
            name = skill['id'].rsplit('/SkillGem',1)[-1]
            if name not in ADDITIONS:
                continue
            links = skill.setdefault('support_skills',[])
            for label in ADDITIONS[name]:
                gem = 'Metadata/Items/Gems/SupportGem'+NAMES[label]
                if name=='TimeOfNeed':
                    link, = [s for s in links if s['id']==gem]
                    link['level_interval'][0]=64
                else:
                    links.append(dict(id=gem,additional_text=label,
                                      level_interval=[64,skill['level_interval'][1]]))
            if name=='WindDancer':
                skill['additional_text'] += ' С 64-го до смены на проклятие. '+SPIRIT
            if name=='Engage':
                skill['additional_text'] += ' Свирепость III можно заменить на II. Она не даёт заряды ярости.'
        path.write_bytes(pack(plan))
    for i, stage in enumerate(hero['stages']):
        if i>=4:
            stage['granted'] = TEAR.copy()
            stage['clear'] = 'Попади RB, дождись зарядов и нажми X один раз. После серии добей через Y или бей A и LB. LT+LB оставь для перемещения.'
            stage['boss'] = 'Поставь LT+RB под босса. Если нужно сблизиться, нажми LT+LB. Попади RB, дождись зарядов и нажми X. Между сериями бей A или LB. При промахе пропусти X.'
        if i<5:
            continue
        for row in stage['skills']:
            name = row['id'].removeprefix('SkillGem')
            for label in ADDITIONS.get(name,[]):
                if label not in row['supports']:
                    row['supports'].append(label)
            if i==5 and name in TIPS:
                row['tip']=TIPS[name]
    hero["stages"][5]["boss"] += " На 64-м оставь 107 маны на RB и X."
    hero['stages'][5]['goal'] = ('На 64–65-м выбери обычный 07. Для 80 очков дерева и 4 очков восхождения сброс не нужен, если ты уже на этом маршруте. '
                                  'На II поставь «Наступление» 14 с амулетом +2, на I — «Потрошение» 15/20. RB и X вместе стоят 107 маны.')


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
    for i, stage in enumerate(entry['stages'][4:],4):
        stage['granted'] = TEAR.copy()
        stage['gear'][1][2] = stage['gear'][1][2].replace(' · Набор II · ', ' · '+SWORD+' · Набор II · ') if ' · Набор II · ' in stage['gear'][1][2] else stage['gear'][1][2]+' · '+SWORD
        if i in (5,7,8):
            pair, full, cost = {5:(107,259,54),7:(220,360,62),8:(151,282,53)}[i]
            stage['granted']['tip'] += f' Требуется {cost} маны. Перезарядка 2,87 с.'
            stage['boss'] = ('LT+RB под босса, при необходимости LT+LB для сближения. Попади RB, дождись зарядов и один раз нажми X. '
                             f'На RB и X нужно {pair} маны, на все четыре действия — {full}. Между сериями бей A или LB.')
            if i>5:
                stage['boss'] += ' Для восстановления щита нажми LT+Y.'
    for file in ('07.build','07-jewels.build','07-200.build','07-max.build'):
        path = site/'plans'/file
        doc = json.loads(path.read_bytes())
        basic = file in ('07.build','07-jewels.build')
        if file=='07.build':
            doc['link'] = 'https://xavoks-oura.jo3.org/poe2/#07/6/skills'
        doc['description'] += ' '+SWORD+' Сначала LT+RB, при необходимости LT+LB, затем RB → заряды → X. Ауры включи на I и II.'
        if basic:
            doc['description'] += ' На 64-м с поддержками нужно 145 духа. С 66-го при 116 интеллекта замени танцы на «Богохульство» с «Отчаянием».'
        for item in list(doc['inventory_slots']):
            slot = item['inventory_id']
            lo,hi = item.get('level_interval',[1,100])
            if basic and slot in SLOTS and lo<=64 and hi>=65:
                assert hi==65 and lo<64
                item['level_interval'] = [lo,63]
                item = dict(item,level_interval=[64,65])
                doc['inventory_slots'].append(item)
                name,_,desc,_ = GEAR[SLOTS.index(slot)]
                item['additional_text'] = name+'\n'+desc.replace(' · ','\n')
            if slot=='Offhand1' and hi>=54 and 'Благослонность' in item['additional_text']:
                item['additional_text'] += '\n'+SWORD
            if basic and slot in SWAP:
                item['additional_text'] += '\nНа 64-м. '+SWAP[slot]
        path.write_bytes(pack(doc))
        if file=='07.build':
            (site/'witch'/file).write_bytes(path.read_bytes())
