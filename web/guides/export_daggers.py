"""Text-only export for the 02/05 dual-dagger guides (v1.10 lineage, aura-u1)."""
from copy import deepcopy


_SWAP = 'Вручную замени «Жестокость II» на «Объятия Уул-Нетол».'
_AURA = ('Отключи «Мрачную сделку». Вручную вложи «Отчаяние» '
         'в «Богохульство» и включи ауру за 60 духа.')


def revise(plan):
    """Return a separate game plan. Keep all game IDs, slots and level gates intact."""
    result = deepcopy(plan)
    hero = result['name'][:2]
    if hero not in ('02', '05'):
        return result

    detail = ('После второго испытания держи ману выше 35%.' if hero == '02' else
              'После третьего испытания вынеси «Временной разрыв» на отдельную кнопку.')
    result['description'] = (
        'Два кинжала. Шаги 1–110 бери по порядку, В1–В8 отдельно по два за испытание. '
        'Пачки — «Покров» → «Клинок ночи». На боссе доводи «Нападение из тени» до конца. '
        f'{detail} С 90-го в «Нападении из тени» нужно пять гнёзд. {_SWAP} {_AURA}'
    )
    skills = {s['id'].split('/')[-1]: s for s in result['skills']}
    attack = skills['SkillGemShadowAssault']
    # Level bands in the game show the next target before a gem is usable.
    headers = attack['additional_text'].splitlines()[:2]
    headers[1] = headers[1].replace('6–15 → 5', '14–15 → 5')
    attack['additional_text'] = '\n'.join(headers + [
        'Третий удар зовёт всех теней. Из засады он срабатывает сразу.',
        f'С 90-го, пять гнёзд. {_SWAP}',
    ])
    for key, old, new in (('SkillGemShadowExtraction', '16–31 → 7', '22–31 → 7'),
                          ('SkillGemEclipse', '46–65 → 13', '52–65 → 13')):
        skill = skills[key]
        skill['additional_text'] = skill['additional_text'].replace(old, new)
    skills['SkillGemGrimBargain']['additional_text'] = (
        'Мрачная сделка · ур. 18\nС 90-го переходи на ауру. ' + _AURA
    )

    # Both aura-u1 XMLs use the same rare items as the 80–89 hints.
    # Reuse their translated stats, dropping the earlier support and spirit notes.
    slots = result['inventory_slots']
    previous = {s['inventory_id']: s['additional_text'] for s in slots
                if s.get('level_interval') == [80, 89]}
    for item in slots:
        if item.get('level_interval') != [90, 100]:
            continue
        slot = item['inventory_id']
        text = previous[slot]
        if slot == 'Offhand1':
            lines = text.splitlines()
            start = next(i for i, line in enumerate(lines) if line.endswith('увеличения физического урона'))
            text = '\n'.join(lines[:2] + [
                'Власть хаоса + Бой вплотную II + Свирепость III + Быстрые атаки II + Объятия Уул-Нетол',
                _SWAP,
            ] + lines[start:])
        elif slot == 'Amulet1':
            text += '\n' + _AURA
        item['additional_text'] = text
    return result
