"""Map the archived orders to the v2.1 routes. Indices in old orders are one-based."""
from copy import deepcopy


def order(storm=False, late=False):
    if storm:
        # Keep the attack speed path, then take Pure Power, a second socket,
        # both ES nodes and the accuracy cluster in time for level 75.
        return [*range(1,79),110,102,103,104,0,108,109,*range(89,96),
                *range(98,102),*range(79,88),96,97,105,106,107]
    first, cut, count = (76 if late else 64, 48 if late else 106, 123)
    seq = [i for i in range(1,110) if i != cut]
    seq.insert(seq.index(first)+1,110)
    seq += [0] + list(range(111,count+1))
    return seq


def updated(ids, storm=False, late=False):
    assert ids[109] == 22613 and ids[87 if storm else 47 if late else 105] == 32123
    extra = 61419 if storm else 52971
    return [ids[i-1] if i else extra for i in order(storm,late)]


def route(steps, storm=False, late=False):
    seq = order(storm, late)
    old = {s['n']: s for s in steps}
    mapping = {i:n for n,i in enumerate(seq,1) if i}
    if storm:
        extra = {'id':61419,'name':'Гнездо для самоцвета','from':103}
    else:
        extra = {'id':52971,'name':'Меридиан души','from':110}
    result = []
    for n, i in enumerate(seq,1):
        s = deepcopy(old[i] if i else extra)
        s['n'] = n
        s['from'] = mapping[s['from']] if s['from'] else 0
        assert s['from'] < n
        result.append(s)
    assert [s['id'] for s in result] == updated([s['id'] for s in steps],storm,late)
    return result


def apply(plan, steps, storm=False):
    seq = order(storm)
    old = plan['passives']
    assert len(old) == len(seq) + 8 and old[109]['id']=='jewel_slot1996'
    assert len(steps) == len(seq)
    jewel = 'Изумруд на урон от атак и скорость атаки. Без самоцвета пропусти этот шаг и вернись позже.'
    tips = {22613:jewel + (' Для защиты подойдёт сапфир на щит и хаос.' if not storm else ''),
            61419:'Второй изумруд или сапфир на щит и стихии. Пока гнездо пустует, иди к узлам щита на шагах 84–85.',
            52971:'Дешевле атаки и резервирование духа. Требуется гнездо на шаге 65.'}
    out = []
    for i, s in zip(seq, steps):
        p = deepcopy(old[i-1]) if i else dict(weapon_set=0,id='jewel_slot1972' if storm else 'energy_shield_recovery13')
        n, parent = s['n'],s['from']
        lines = [f"Шаг {n} · {s['name']}"]
        if parent and parent!=n-1:
            lines.append(f"Ветка от шага {parent} · {steps[parent-1]['name']}")
        if s['id'] in tips:
            lines.append(tips[s['id']])
        p['additional_text'] = '\n'.join(lines)
        out.append(p)
    plan['passives'] = out + old[len(seq):]
