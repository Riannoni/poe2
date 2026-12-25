"""The equipped 83 map setup, separate from the archived 76 and endgame PoB profiles."""
from copy import deepcopy

VERSION = '3.9'
KEYS = {'Engage':'A', 'Eviscerate':'X', 'WhispersOfTheDamned':'R1',
        'BladeConduit':'L2', 'ShockAndAwe':'R2', 'Convalescence':'L1'}
SUPPORTS = {
    'Губительное прикосновение':'Gems/SupportGemWitheringTouch',
    'Разъярение II':'Gem/SupportGemRageforgedTwo',
    'Ускорение перезарядки II':'Gems/SupportGemIngenuityTwo',
    'Продление II':'Gems/SupportGemPersistenceTwo',
    'Ясность ума I':'Gems/SupportGemClarity',
    'Точность I':'Gems/SupportGemPrecision',
    'Увеличенная область II':'Gems/SupportGemMagnifiedEffectTwo',
}
HEAL = ['Ускорение перезарядки II','Продление II','Ясность ума I','Точность I']
DASH = ['Быстрые атаки II','Ускорение перезарядки II','Добивание II','Очищающее пламя']
TIPS = {
    'Engage':'Наступление · A только на II с двумя «Зелёными бивнями». Попади по цели, проверь заряды и нажми X. Расход 41 маны.',
    'Eviscerate':'Потрошение · X только на I. Сними отметку II, иначе после A ударишь бивнями. Камень 18/20, меч +4 и амулет +2 дают 24. Расход 174 маны. Если мана проседает, верни «Эффективность II» вместо «Разъярения II».',
    'WhispersOfTheDamned':'Шёпот проклятых · R1 только на I. В плотной группе после A свяжи врагов, затем сразу нажми X. С «Горизонтом событий» следи за щитом. Расход 93 маны.',
    'BladeConduit':'Проводящий клинок · L2 только на I. По желанию поставь перед боссом, затем A → X. Проверь наведение правым стиком. Расход 119 маны.',
    'ShockAndAwe':'Шок и трепет · R2 только на I. Нажми между сериями при 50 Славы. Расход 51 маны. Четвёртая поддержка даёт шанс наложить истощение.',
    'HeraldOfThunder':'Вестник грома · Включи на обеих парах. После убийства врага под шоком продолжай бить для разрядов. В четвёртое гнездо поставь вторую копию «Губительного прикосновения».',
    'Blasphemy':'Богохульство · Обе пары. Вручную вложи «Отчаяние» 18/20, «Увеличенную область II» и «Возвышенное проклятие». Проклятие помогает и взрывам от «Разрыва души».',
    'Convalescence':'Оздоровление · Вместо «Часа нужды». Включи на обоих комплектах и назначь на L1. При неполном щите нажми для немедленного начала перезарядки. На 17-м уровне без качества откат 21,43 с. Доведи качество до 20%.',
}
EQUIPMENT = [
    ('Оплавленный короткий меч','ItemMoltenShortsword',
     'Мучительный рассекатель · 20% качества, 1,81 атаки/с, +4 к ближнему бою · 84–155 физического урона, 79–111 холодом, 7–159 молнией · Поджоги наносят урон на 24% быстрее · Руна агонии Фенумы даёт 13% дополнительного урона хаосом · Набор II · Правый «Зелёный бивень» с меткостью для «Наступления».'),
    ('Благослонность','ItemBenevolence',
     'Меч командира · 20% качества, 22,9% шанса крита · 132–319 урона хаосом, 265% увеличения силы поджога этим оружием · Оставь меч для конверсии, поджога и «Прорыва сквозь реальность» · Набор II · Левый «Зелёный бивень» для парирования при попадании «Наступлением».'),
    ('Нечестивое облачение','ItemVileRobe',
     'Зловещая шкура · 20% качества, 636 энергощита, +223 здоровья · +38% к огню, +23% к молнии, +20% к хаосу · Сначала добери сопротивления, затем повышай редкость предметов.'),
    ('Тиара волшебника','ItemMagusTiara',
     '267 энергощита, 160 рунического барьера, +154 здоровья · +36% к холоду, +33% к огню, ещё +14% к огню и хаосу · Проклятые враги получают на 6% больше урона.'),
    ('Длань мудрости и деяния','ItemHandOfWisdomAndAction',
     '80 рунического барьера · +24 ловкости, +20 интеллекта · Урон молнией за каждые 20 интеллекта · Получение свирепости при попадании в ближнем бою помогает «Разъярению II».'),
    ('Богатые тапочки','ItemLuxuriousSlippers',
     '35% скорости передвижения, 105 энергощита, 139 рунического барьера · +33 интеллекта, +18% к холоду, +43% к огню · +123 к порогу оглушения.'),
    ('Длинный ремень','ItemLongBelt',
     'Две ячейки оберегов, +158 здоровья, +26 силы · +34% к молнии, ещё +16% к молнии и хаосу · Сохрани минимум 82 силы для меча.'),
    ('Лунный амулет','ItemLunarAmulet',
     '+2 к ближнему бою, +48 духа, +27 к энергощиту · 54% увеличения максимума энергощита, 56% регенерации маны · Зачарование «Острый клинок» уже даёт этот узел. Повторно идти за ним не нужно.'),
    ('Кольцо с аметистом','ItemAmethystRing',
     '1–54 молнией к атакам · +110 здоровья, +91 маны · Сопротивления молнии и хаосу, 60% регенерации маны.'),
    ('Радужное кольцо','ItemPrismaticRing',
     '2–55 молнией к атакам · +115 здоровья, +33 интеллекта · +8% ко всем стихиям, +39% к холоду и 40% регенерации маны.'),
]


def atlas_stage(base):
    """Reuse the starter cards, changing only links that differ at T12."""
    s=deepcopy(base)
    s.update(goal='Т12–Т13 · 83-й уровень. Сохрани два бивня на II для A. Закрепи X за I и проверь переключение по подсказке на панели.',
             clear='Попади A и дождись зарядов. Нажми X один раз, дай серии закончиться. В плотной группе редких врагов используй A → R1 → X. Клич связывает ближайшие цели. При 50 Славы нажми R2 между сериями.',
             boss='На неподвижной цели можно начать с L2. Дальше A → X. Оставь Y для выхода из опасной зоны. Если щит просел, нажми L1 до следующего удара. На полную связку A → X нужно 215 маны.',
             spiritOrder='На I и II включи «Богохульство» с «Отчаянием», «Вестник грома» и «Оздоровление». В обоих наборах остаётся 6 из 148 духа. Для «Оздоровления» выбери «Все наборы». Если духа мало, сначала убери «Ясность ума I».',
             gear=[[n,icon,text,int(i in (1,4))] for i,(n,icon,text) in enumerate(EQUIPMENT)])
    s['granted'].update(supports=DASH,tip='Y только на I. «Очищающее пламя» даёт на 50% больше силы поджога ценой барьера. В игре расход 42 маны и 12 барьера, откат 2,86 с. Важнее сохранить рывок для уклонения.')
    s['gems'][1][2]='Сохрани второй изумруд в гнезде 65. Ищи урон от атак, скорость атаки и бонус к критическому урону.'
    s['gems'].append(['Изумруд','ItemEmerald','На шаге 110 поставь третий изумруд. Для версии 07-200 предусмотрено «Сердце Колодца» в гнезде 65.'])
    for row in s['skills']:
        name=row['id'].removeprefix('SkillGem')
        if name=='TimeOfNeed':
            name='Convalescence'
            row.update(name='Оздоровление',id='SkillGem'+name,supports=HEAL[:])
        if name=='Eviscerate':
            row['supports'][2]='Разъярение II'
        if name in ('ShockAndAwe','HeraldOfThunder'):
            row['supports'].append('Губительное прикосновение')
        if name=='WhispersOfTheDamned':
            row['supports']+=['Ускорение перезарядки II','Увеличенная область II']
        row.update(key=KEYS.get(name,''),tip=TIPS[name].split(' · ',1)[1])
    return s


def link(name):
    return dict(id='Metadata/Items/'+SUPPORTS[name],additional_text=name,level_interval=[83,100])


def extend_plan(doc, current, slots):
    """One uninterrupted .build, with the original 1–82 playthrough and the map swap."""
    cards={s['id']:s for s in current['skills']}
    for gem in doc['skills']:
        key=gem['id'].split('/')[-1]
        name=key.removeprefix('SkillGem')
        if name=='TimeOfNeed':
            gem['level_interval'][1]=82
            for t in gem['support_skills']:
                t['level_interval']=[t.get('level_interval',[54])[0],min(82,t.get('level_interval',[1,100])[1])]
            gem['additional_text']+=' С 83-го освободи место для «Оздоровления».'
        elif name=='Despair':
            gem['additional_text']+=' С 83-го «Отчаяние» 18/20. Включи на обеих парах.'
        elif key in cards:
            early=gem['additional_text'].split(' · ',1)[-1]
            gem['additional_text']=TIPS[name].replace(' · ',' · С 83-го · ',1)+'\nДо 83-го · '+early
            supports=gem['support_skills']
            if name=='Eviscerate':
                pos=next(i for i,t in enumerate(supports) if t['additional_text']=='Эффективность II')
                supports[pos]['level_interval'][1]=82
                supports.insert(pos+1,link('Разъярение II'))
            if name in ('ShockAndAwe','HeraldOfThunder','WhispersOfTheDamned'):
                supports.extend(link(n) for n in cards[key]['supports'][len(supports):])
    doc['skills'].append(dict(id='Metadata/Items/Gem/SkillGemConvalescence',
                              additional_text=TIPS['Convalescence'],level_interval=[83,100],
                              support_skills=[link(n) for n in HEAL]))
    for item in list(doc['inventory_slots']):
        slot=item['inventory_id']
        if slot not in slots or item.get('level_interval')!=[80,100]:
            continue
        item['level_interval'][1]=82
        title,_,text,_=current['gear'][slots.index(slot)]
        info=title+'\n'+text.replace(' · ','\n')
        if slot=='Offhand1':
            info+='\nY · Прорыв сквозь реальность, только I. '+' → '.join(DASH)+'.'
        doc['inventory_slots'].append(dict(item,level_interval=[83,100],additional_text=info))
    doc['name']='07 · Гибридный потрошитель · '+VERSION
    doc['description']=(
        '07 · '+VERSION+' · Карты Т12–Т13 с 83-го. Только II — A «Наступление». Только I — X «Потрошение», Y «Прорыв сквозь реальность», L2 «Проводящий клинок», R1 «Шёпот проклятых», R2 «Шок и трепет». '
        'Проверь галочки вручную. В обоих наборах включи «Богохульство» с «Отчаянием», «Вестник грома» и «Оздоровление» на L1. '
        'Обычно A → X, в толпе A → R1 → X. Если щит просел, нажми L1. '
        '103 и 104 дают по 15% щита, 105 — «Крепкий барьер». От шага 32 возьми 106–110 до «Морганы» и гнезда. '
        'Последние два очка Восхождения — область проклятий и «Разрыв души». Проверь активное «Предзнаменование возрождения» в инвентаре.')
