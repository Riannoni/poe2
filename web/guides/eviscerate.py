"""07 shares the validated regular and ascendancy paths of 06RJ. Keep the earlier 07M links working."""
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


def eviscerate():
    return dict(id=PREFIX+'SkillGemEviscerate', level_interval=[41,100],
        additional_text='Потрошение · X с 41-го. Камень 11 требует по 41 силы и ловкости. Нажми один раз, когда есть хотя бы один заряд ярости. '
        'При обычном качестве 20% получаешь четыре удара за заряд. Пока зарядов нет, бей A или LB. До меча хаоса сохрани молнию.',
        support_skills=[
            link('LightningInfusion',41,53),link('PrimalArmamentTwo',41,53),link('CloseCombat',45,53),
            link('ChaosInfusion',54),link('CloseCombat',54,59),link('CloseCombatTwo',60),
            link('Inspiration',54,75),link('InspirationTwo',76),link('RageThree',75),
            link('PhysicalMastery',90)
        ])


def optional_mark():
    return dict(id=PREFIX+'SkillGemSnipersMark',level_interval=[41,100],support_skills=[],
        additional_text='Метка снайпера · LT+RB по желанию. Оставь камень 7. Бей отмеченного врага как обычно. '
        'Крит до начала X даст 3 заряда на уникальной цели или 2 на редкой. Если места мало, пропусти метку.')


def make_plan(base, mark, maps):
    plan=deepcopy(base)
    code='07M' if mark else '07'
    plan['name']=code+' · Лич потрошения · одна пара'+(' · 3 гнезда' if maps else '')
    plan['link']='https://xavoks-oura.jo3.org/poe2/#'+code+('/8/tree&route=maps' if maps else '/6/skills')
    plan['description']=code+' · '+('Эндгейм, гнёзда на шагах 61, 101 и 106. ' if maps else 'Гнёзда на шагах 49 и 65. ')+(
        'До 41-го X → A. Дальше играй одной парой. A — Заряженный разрез, LB — Пронзание, RB — Проводящий клинок. '
        'Y — Разрывающий рывок. После добивания можно нажать X для Потрошения. На боссе метка на LT+RB по желанию. '
        'С 54-го хаос только с Благослонностью. На картах вручную вложи Отчаяние в Богохульство. Держи ману выше 35%.')
    skills={s['id'].split('/')[-1]:s for s in plan['skills']}
    plan['skills'].remove(skills['SkillGemConvalescence'])
    sand=skills['SkillGemSandScour']
    sand['level_interval']=[1,40]
    sand['additional_text']='Песчаное очищение · X до 40-го. Во время стойки нажми A для вращения. С 41-го освободи это гнездо для Потрошения.'
    sand['support_skills']=[dict(g,level_interval=[g['level_interval'][0],min(40,g['level_interval'][1])])
                            for g in sand['support_skills'] if g['level_interval'][0]<=40]
    plan['skills'][2:2]=[eviscerate(),optional_mark()]
    skills['SkillGemBladeConduit']['additional_text']='Проводящий клинок · RB с 31-го. Ставь рядом с боссом для заряженной земли.'
    skills['SkillGemRendingDash']['additional_text']='Разрывающий рывок · Y с 14-го. Добей подсвеченного врага ради заряда для X или сохрани рывок для отхода.'
    skills['SkillGemChargedSlash']['additional_text']='Заряженный разрез · A. До 41-го удерживай X и нажми A для вращения. Затем бей A без стойки, пока нет зарядов. С 54-го меняй поддержки только вместе с Благослонностью.'
    skills['SkillGemSkewer']['additional_text']='Пронзание · LB с 22-го. Вход в бой и урон по стоящей цели между сериями X. Для экономии маны замени Бой вплотную на Эффективность.'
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
            slug='eviscerate-mark' if mark else 'eviscerate',style='Одна пара мечей · серии по готовности',
            intro='Бей на A и LB. С 41-го добавляй серию на X, когда есть заряд ярости. Можно пройти босса без метки и без смены оружия.')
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
                'Перед Зверем проверь сопротивления и ману. Обычное качество «Потрошения» 20% добавляет один удар за каждый заряд. При 90 духа к двум танцам добавь «Час нужды».',
                'С 66-го при 116 интеллекта собери «Богохульство» с «Отчаянием» вместо танцев. Включи ауру вручную. Взрывы откроются после четвёртого испытания.',
                'Собери «Разрыв души» и держи проклятых врагов рядом. Проверь «Потрошение» с качеством 20%. На 110 очках с готовым третьим изумрудом сравни оба дерева.'
            ][i-2]
            stage['clear']='Бей A и сближайся через LB. Если Y добил врага, нажми X один раз. Без заряда продолжай на A.'
            stage['boss']='Бей A и используй LB в упор. На стоящей цели поставь клинок на RB. Если хочется серии, добавь метку на LT+RB и продолжай атаковать. Нажми X, когда появятся заряды.'
            if i==5:
                stage['boss']='На Звере дождись конца рывка. '+stage['boss']+' Сохрани Y для выхода.'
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
            stage['skills'][1]=row('Eviscerate','Потрошение','X',tip)
            charge=row('SnipersMark','Метка снайпера','LT+RB','По желанию. Камень 7, базовая стоимость 33 маны. Крит по отмеченному боссу до начала серии даёт 3 заряда. Если места мало, пропусти метку.')
            keys['SkillGemBladeConduit'].update(key='RB',tip='Ставь рядом с боссом, когда он остановился.')
            keys['SkillGemRendingDash']['tip']='Добивание даёт заряды. Если нужен отход, побереги Y.'
            keys['SkillGemChargedSlash']['tip']='После смены X бей A без стойки. Не жди зарядов, если цель уже уходит.'+(' До 60-го ставь «Бой вплотную I».' if i==4 else '')
            stage['skills'].append(charge)
        heroes[code]=hero
