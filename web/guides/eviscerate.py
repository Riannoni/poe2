"""07 shares the validated regular and ascendancy paths of 06RJ. Keep both charge methods separate."""
from copy import deepcopy
import json

PREFIX = 'Metadata/Items/Gems/'
LABELS = {
    'LightningInfusion':'Власть молний', 'PrimalArmamentTwo':'Стихийное оружие II',
    'MartialTempo':'Быстрые атаки I', 'MartialTempoTwo':'Быстрые атаки II',
    'ChaosInfusion':'Власть хаоса', 'CloseCombat':'Бой вплотную I',
    'CloseCombatTwo':'Бой вплотную II', 'Inspiration':'Эффективность I',
    'InspirationTwo':'Эффективность II', 'RageThree':'Свирепость III',
    'PhysicalMastery':'Мастерство физического урона'
}


def link(key, lo, hi=100):
    return dict(id=PREFIX+'SupportGem'+key, additional_text=LABELS[key], level_interval=[lo,hi])


def active(row, level):
    a,b = row.get('level_interval',[1,100])
    return a <= level <= b


def eviscerate(mark):
    hint = 'Поставь метку и дождись крита по цели.' if mark else 'Закончи выпад RB на комплекте II и дождись зарядов.'
    return dict(id=PREFIX+'SkillGemEviscerate', level_interval=[41,100],
        additional_text='Потрошение · X с 41-го. Камень 11 требует по 41 силы и ловкости. '+hint+
        ' Бей на комплекте I. Начинай с одного заряда, на боссе лучше с полным запасом. Не прерывай серию. Обычное качество 20% даёт четвёртый удар за заряд. До меча хаоса сохрани молнию.',
        support_skills=[
            link('LightningInfusion',41,53),link('PrimalArmamentTwo',41,53),link('CloseCombat',45,53),
            link('ChaosInfusion',54),link('CloseCombat',54,59),link('CloseCombatTwo',60),
            link('Inspiration',54,75),link('InspirationTwo',76),link('RageThree',75),
            link('PhysicalMastery',90)
        ])


def charger(mark):
    if mark:
        return dict(id=PREFIX+'SkillGemSnipersMark',level_interval=[41,100],support_skills=[],
            additional_text='Метка снайпера · RB с 41-го. Оставь камень 7 за 33 маны. До начала X попади критом с A или LB. На уникальной цели получишь 3 заряда, на редкой 2. Пока метка не готова, продолжай A.')
    return dict(id=PREFIX+'SkillGemEngage',level_interval=[41,100],
        additional_text='Наступление · только RB на II. Поставь два «Зелёных бивня». Для трёх зарядов нужен итоговый уровень 16. На 64-м бери камень 13 с амулетом +3, 14 с +2 или 15 с +1. Без бонуса подними до 16 с 66-го. После попадания проверь заряды и нажми X один раз.',
        support_skills=[link('Inspiration',41),link('MartialTempo',41,45),link('MartialTempoTwo',46)])


def make_plan(base, mark, maps):
    plan=deepcopy(base)
    code='07M' if mark else '07'
    config='Метка' if mark else 'Наступление'
    plan['name']=code+' · Лич потрошения · '+config+(' · 3 гнезда' if maps else '')
    plan['link']='https://xavoks-oura.jo3.org/poe2/#'+code+('/8/tree&route=maps' if maps else '/6/skills')
    plan['description']=code+' · '+('Эндгейм, гнёзда на шагах 61, 101 и 106. ' if maps else 'Гнёзда на шагах 49 и 65. ')+(
        'До 41-го X → A. С 41-го X = Потрошение, A = Заряженный разрез, LB = Пронзание, Y = Разрывающий рывок. '
        'Проводящий клинок перенеси на LT+RB. ')+(
        'RB = Метка снайпера. На боссе дождись крита A или LB.' if mark else
        'RB = Наступление на II с двумя «Зелёными бивнями». X, A, LB, LT+RB и Y закрепи за I вручную.')+(
        ' С 54-го хаос только с Благослонностью. На картах вручную вложи Отчаяние в Богохульство. Держи ману выше 35%.')
    skills={s['id'].split('/')[-1]:s for s in plan['skills']}
    plan['skills'].remove(skills['SkillGemConvalescence'])
    sand=skills['SkillGemSandScour']
    sand['level_interval']=[1,40]
    sand['additional_text']='Песчаное очищение · X до 40-го. Во время стойки нажми A для вращения. С 41-го освободи это гнездо для Потрошения.'
    sand['support_skills']=[dict(g,level_interval=[g['level_interval'][0],min(40,g['level_interval'][1])])
                            for g in sand['support_skills'] if g['level_interval'][0]<=40]
    plan['skills'][2:2]=[eviscerate(mark),charger(mark)]
    skills['SkillGemBladeConduit']['additional_text']='Проводящий клинок · с 31-го RB, с 41-го LT+RB. Ставь у босса для заряженной земли. Оставь на первом комплекте.'
    skills['SkillGemRendingDash']['additional_text']='Разрывающий рывок · Y с 14-го. Добей подсвеченного врага ради заряда для X или сохрани рывок для отхода.'
    skills['SkillGemChargedSlash']['additional_text']='Заряженный разрез · A. До 41-го удерживай X и нажми A для вращения. Затем бей A без стойки, пока нет зарядов. С 54-го меняй поддержки только вместе с Благослонностью.'
    skills['SkillGemSkewer']['additional_text']='Пронзание · LB с 22-го. Вход в бой и урон по стоящей цели между сериями X. Для экономии маны замени Бой вплотную на Эффективность.'
    if not mark:
        for hand,tip in [('Weapon2','Справа на II. Позволяет считать удар поглощающим парирование.'),
                         ('Offhand2','Слева на II. Обязателен для получения зарядов через Наступление без ручного парирования.')]:
            plan['inventory_slots'].append(dict(inventory_id=hand,slot_x=0,level_interval=[41,100],
                additional_text='Зелёный бивень (Greentusk) · Алтарный меч\n'+tip+' Привяжи Наступление к II, а Потрошение к I.'))
    for item in plan['inventory_slots']:
        if item['level_interval'][1]>=41:
            item['additional_text']=item['additional_text'].replace('нажми RB','нажми LT+RB').replace('кнопкой RB','кнопкой LT+RB')
    return plan


def add_hybrid(heroes,site,assets):
    directory=site/'plans'
    source=heroes['06R']
    for mark in (False,True):
        code='07M' if mark else '07'
        hero=deepcopy(source)
        for key in ('pairFile','lateFile'):
            hero.pop(key)
        hero.update(name='Лич потрошения',campaign=code,file=code+'.build',respec=code+'-jewels.build',
            slug='eviscerate-mark' if mark else 'eviscerate',style='Серия ударов за заряды ярости',
            intro='Прыгай между врагами с двумя мечами. На боссе собирай заряды и атакуй сериями. Между сериями бей обычной A или сближайся через LB.')
        if not mark:
            hero.update(heroes['06']['pair'])
            hero['maps']=heroes['06']['maps']
        for maps in (True,False):
            src=source['respec' if maps else 'pairFile']
            plan=make_plan(json.loads((directory/src).read_bytes()),mark,maps)
            file=hero['respec' if maps else 'file']
            body=json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode()
            (directory/file).write_bytes(body)
            if not maps:
                (site/'witch'/file).write_bytes(body)
        for i,level in enumerate([15,31,45,53,60,65,75,90]):
            stage=hero['stages'][i]
            if level<41:
                if i==1:
                    stage['goal']+=' До 41-го сохрани «Песчаное очищение» на X.'
                continue
            stage['goal']=[
                'До 40-го держи X и нажимай A для вращения. На 41-м при 41 силы и 41 ловкости замени X на «Потрошение» 11. Гнездо самоцвета на шаге 49.',
                'Сохрани молнию до смены меча. До 54-го подготовь 44 силы и 62 ловкости. Для второго гнезда на шаге 65 нужен ещё один изумруд.',
                'С 54-го поставь «Благослонность» слева в основной паре. Смени поддержки A, X, LB и клинка. Для X первым делом собери «Власть хаоса» и «Бой вплотную I».',
                'Перед Зверем проверь сопротивления, ману и заряды. Обычное качество «Потрошения» 20% добавляет один удар за каждый заряд. При 90 духа к двум танцам добавь «Час нужды».',
                'С 66-го при 116 интеллекта собери «Богохульство» с «Отчаянием» вместо танцев. Включи ауру вручную. Взрывы откроются после четвёртого испытания.',
                'Собери «Разрыв души» и держи проклятых врагов рядом. Проверь «Потрошение» с качеством 20%. На 110 очках с готовым третьим изумрудом сравни оба дерева.'
            ][i-2]
            stage['clear']=('Сбей здоровье слабой цели через A. Добей её Y ради заряда и нажми X. Если нет добивания, поставь метку на редкого и бей A.' if mark else
                'Попади RB по краю группы и дождись зарядов. Нажми X один раз. После серии добей подсвеченного врага через Y или снова используй RB.')
            stage['boss']=('Поставь клинок через LT+RB. Нажми RB, бей A или LB до крита. Когда появятся заряды, нажми X. Пока метка восстанавливается, вернись к A.' if mark else
                'Поставь клинок через LT+RB. Когда босс остановится, попади RB и нажми X. Не прерывай серию. Перед опасной фазой оставь Y для отхода.')
            if i==5:
                stage['boss']='На Звере дождись конца рывка. '+stage['boss']
            if i==2:
                stage['clear']='С 41-го. '+stage['clear']
            stage['skills']=[g for g in stage['skills'] if g['id']!='SkillGemConvalescence']
            keys={g['id']:g for g in stage['skills']}
            def row(name,title,key,tip):
                gem=next(s for s in plan['skills'] if s['id'].endswith('/SkillGem'+name))
                assert 'SkillGem'+name+'.webp' in assets
                return dict(id='SkillGem'+name,name=title,key=key,tip=tip,
                    supports=[s['additional_text'].split(' · ')[0] for s in gem['support_skills'] if active(s,level)])
            tip='Камень 11 с 41-го. До 45-го оставь две поддержки.' if i==2 else 'Пока нет «Благослонности», сохраняй связку молнии из акта IV.' if i>=4 else 'Поднимай уровень камня при запасе маны. Для запуска нужен минимум один заряд ярости.'
            if i==4:
                tip+=' До 60-го бери «Бой вплотную I».'
            if i>=6:
                tip+=' Четвёртая поддержка с 75-го, пятая с 90-го при наличии гнёзд.'
            if i==5 and not mark:
                tip += ' При 62 силы и ловкости доступен камень 15. С мечом +4 и амулетом +2 базовый расход растёт с 57 до 92 маны. После трёх поддержек уйдёт 78. Подними качество до 20% до повышения уровня.'
            stage['skills'][1]=row('Eviscerate','Потрошение','X',tip)
            charge=row('SnipersMark','Метка снайпера','RB','Оставь камень 7. За 33 маны дождись крита A или LB до начала X. Перезарядка 6 секунд.') if mark else row(
                'Engage','Наступление','RB','Только II. По «Зелёному бивню» в каждую руку. Для трёх зарядов нужен уровень умения 16. На 64-м это камень 13 с амулетом +3, 14 с +2 или 15 с +1. Без бонуса бери 16 с 66-го.')
            keys['SkillGemBladeConduit'].update(key='LT+RB',tip='На первом комплекте. С 41-го перенеси на вторую панель. Ставь у босса, когда он остановился.')
            keys['SkillGemRendingDash']['tip']='Добивание даёт заряды. Если нужен отход, побереги Y.'
            keys['SkillGemChargedSlash']['tip']='После смены X бей A без стойки. Не жди зарядов, если цель уже уходит.'+(' До 60-го ставь «Бой вплотную I».' if i==4 else '')
            stage['skills'].insert(2,charge)
        heroes[code]=hero
