"""One public progression per archetype. Old plans remain available by URL."""
from pathlib import Path
import hashlib
import json

from endplans import END_PROFILES, make_endplans
from gear import gear
from budgetplans import apply_budget
from gems import gems
from storm90 import apply_storm
from witch90 import witch_guide

UI = Path(__file__).parent
ORDER = ('01','06','07','10','08','09','02','03','04','05')
TRAITS = {
    '01': ('Начинай с двух редких мечей. Вращение зачищает пачки, обычный удар подходит для босса.',
           'Если через стойку крутиться у одиночной цели, сложнее поддерживать шок. Следи за маной.'),
    '06': ('Взрывы проклятых врагов разбирают плотные группы. «Пронзание» можно удерживать на боссе.',
           'До 54-го играешь молнией. Для серии LB нужно стоять близко, а для взрывов нужно четвёртое испытание.'),
    '07': ('«Наступление» на второй паре открывает серии «Потрошения» даже на одиночной цели. Шок от Иш запускает разряды вестника при зачистке.',
           'Для X нужен заряд ярости. При промахе подойди ближе и повтори RB. С 41-го закрепи умения за двумя наборами вручную.'),
    '02': ('Тени помогают сосредоточить удары на одной цели.', 'Для сильной серии приходится заново заходить в «Покров».'),
    '03': ('Можешь отменить неудачный вход в бой возвратом во времени.', '«Временной разрыв» иногда возвращает прямо в опасную зону.'),
    '04': ('Два шока усиливают следующие удары по редким целям.', 'Для автоматических заклинаний нужны дух и стабильное наложение шока.'),
    '05': ('Возврат во времени помогает пережить отложенный урон.', 'Отслеживай и положение прошлого образа, и время действия формы.'),
}
PEAK = {
    '01': ('Собери два мессера, проверь скорость атак и удерживай ману выше 35%. На амулете нужна «Чакра мысли».',
           'Наложи шок обычной A. Зажми X и нажми A для вращения под «Вестником грома». Догони следующую группу через LB.',
           'Поставь «Проводящий клинок» на RB и бей обычной A вплотную. После перемещения босса обнови землю.',
           ('A DPS', 'A · урон/с', 'A')),
    '06': ('Замени «Оздоровление» на «Истощающее присутствие». Оставь «Час нужды». На амулете нужна «Чакра мысли».',
           'Держи пачку в ауре «Отчаяния». Зажми X, нажми A и убей слабого врага рядом с редким, чтобы взрыв задел обоих.',
           'Поставь RB в упор. Дважды ударь обычной A, затем держи LB. Когда босс отходит, возвращайся к A.',
           ('LB DPS', 'LB · урон/с', 'LB')),
    '07': ('Поставь «Призму убеждений» на +3 к «Потрошению». Замени «Час нужды» на «Истощающее присутствие». На амулете нужна «Чакра мысли».',
           'Попади RB, дождись зарядов и один раз нажми X. На Y оставь рывок для перемещения.',
           'По желанию открой бой с LT+RB. Попади RB, дождись зарядов и один раз нажми X. На RB и X нужно 165 маны.',
           ('X за руку', 'X · удар одной рукой', 'LB')),
}

def pack(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',',':')).encode()


def catalog(site, heroes, summary):
    end = make_endplans(site, heroes)
    groups = json.loads((UI/'groups.json').read_text())
    index = dict(order=ORDER, builds={}, rewards=json.loads((UI/'quests.json').read_text()), groups=groups)
    for code in ORDER:
        if code in ('08','09','10'):
            from storm_evis import storm_guide
            entry = storm_guide(site) if code=='10' else witch_guide(site, code)
            body = pack(entry)
            index['builds'][code] = [entry['name'],entry['style'],hashlib.sha256(body).hexdigest()[:10]]
            (site/'v2'/f'guide-{code}.json').write_bytes(body)
            continue
        key = '06R' if code == '06' else code
        original = heroes[key].copy()
        if code == '06':
            original.update(heroes['06']['pair'], file=original['pairFile'], upgrade=heroes['06']['upgrade'])
        entry = {k:original[k] for k in ('name','intro','style','defense','asc','trials','origin','ascName','file','nodes','edges')}
        entry.update(traits=TRAITS[code], stages=[s.copy() for s in original['stages']])
        if code == '01':
            entry['previous'] = original['previous']
        if code in ('03','04'):
            entry.update(maps=original['maps'],respec=original['respec'])
        if code == '06':
            entry['stages'][2]['goal'] = 'На шаге 49 вставь первый изумруд. С 31-го при запасе маны поставь «Быстрые атаки I» в «Пронзание».'
            entry['stages'][3]['goal'] += ' Второй изумруд ставь на шаге 65.'
        if code == '07':
            entry['stages'][7]['goal'] = 'Возьми «Разрыв души» и держи проклятых врагов рядом. Подними качество «Потрошения» до 20%.'
            for skill in entry['stages'][6]['skills']:
                if skill['key']=='LB':
                    skill['tip']='С 75-го ставь «Эффективность II». До четвёртого гнезда при нехватке маны замени «Бой вплотную».'
        if key in end:
            goal, clear, boss, (field, label, cost) = PEAK[code]
            profile = END_PROFILES[key][0]
            row = summary[profile]
            opening = summary[profile.replace('wither','warm')]
            def fmt(n):
                return f'{int(n):,}'.replace(',', ' ')
            damage = fmt(row[field])
            if row[field] != opening[field]:
                damage = fmt(opening[field]) + ' → ' + damage
            stats = [damage,label,fmt(row['Щит']),f"{int(row['мана/с '+cost]):+d}"]
            if code=='07':
                stats[-1] = '+105'  # 716.55 recovery minus 611.51 for X alone
            assert row['Жизнь'] == '2831' and all(row[x]=='75' for x in ('Огонь','Холод','Молния','Хаос'))
            entry['peak'] = {k:end[key][k] for k in ('nodes','edges')}
            entry['peak'].update(profile=profile,stats=stats,spirit='8' if code=='07' else row['Дух свободно'],file=entry['file'].replace('.build','-max.build'))
            entry['stages'].append(dict(goal=goal,clear=clear,boss=boss,skills=end[key]['skills']))
        for i, stage in enumerate(entry['stages']):
            stage['gear'] = gear(code,original,i)
            stage.pop('items',None)
            stage['gems'] = gems(code,i)
            for skill in stage['skills']:
                for name in skill['supports']:
                    assert name in groups, (code,i,name)
        if code == '01':
            apply_storm(site, entry, groups)
        elif code in ('06','07'):
            apply_budget(site, code, entry, groups)
        if code=='07':
            from lich_loadout import finalize
            finalize(site,entry)

        body = pack(entry)
        index['builds'][code] = [entry['name'],entry['style'],hashlib.sha256(body).hexdigest()[:10]]
        (site/'v2'/f'guide-{code}.json').write_bytes(body)
    return pack(index)
