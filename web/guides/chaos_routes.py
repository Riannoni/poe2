"""Specialisations of 06/06R. All use the same validated set of active skills."""
from copy import deepcopy
import json


def _window(objects, lo, hi):
    for obj in objects:
        start, end = obj.get('level_interval', [1, 100])
        if max(lo, start) <= min(hi, end):
            yield dict(obj, level_interval=[max(lo, start), min(hi, end)])


def delay(plan, storm):
    # Until 66, keep the same lightning attacks and two rares as the fallback guide.
    ref = {s['id']: s for s in storm['skills']}
    for gem in plan['skills']:
        if not gem['id'].endswith(('ChargedSlash', 'BladeConduit', 'Skewer', 'SandScour')):
            continue
        supports = gem['support_skills']
        gem['support_skills'] = [*_window(supports, 1, 53),
                                 *_window(ref[gem['id']]['support_skills'], 54, 65),
                                 *_window(supports, 66, 100)]
    slots = {(s['inventory_id'], s['level_interval'][0]): s for s in storm['inventory_slots']}
    for i, s in enumerate(plan['inventory_slots']):
        lo, hi = s['level_interval']
        if s['inventory_id'] in ('Weapon1','Offhand1') and 54 <= lo <= hi <= 65:
            plan['inventory_slots'][i] = deepcopy(slots[s['inventory_id'], lo])


def extra_plans(key, source, path, guide, ui, site, storm):
    multi = json.loads((ui/'multi-steps.json').read_text(encoding='utf-8'))
    steps = json.loads((ui/'jade-steps.json').read_text(encoding='utf-8'))
    if key == '06':
        geo = json.loads((ui/'jade-graph.json').read_text(encoding='utf-8'))
        assert len(geo['nodes']) == len(steps) == len(path['steps'])
        guide['pair'] = dict(nodes=[[s['name'],s['from'],*pos,s['id']] for s,pos in zip(steps,geo['nodes'])],
                             edges=geo['edges'])
        guide['oldMaps'] = guide['maps']['nodes']
    geo = json.loads((ui/'multi-graph.json').read_text(encoding='utf-8'))
    guide['maps'] = dict(nodes=[[s['name'],s['from'],*pos,s['id']] for s,pos in zip(multi,geo['nodes'])],
                         edges=geo['edges'])
    old = {s['id']: p['id'] for s,p in zip(path['steps'],source['passives'])}
    late = [dict(s, gameId=old[s['id']]) for s in path['late']]
    for mode, suffix, order, label in [('pair','J',steps,'Два гнезда'),('late','L',late,'Меч с 66-го'),
                                        ('maps','',multi,'3 гнезда')]:
        plan = deepcopy(source)
        name = key+suffix
        branch = 'Разрыв души' if key=='06R' else 'Очерневшее сердце'
        plan['name'] = name+' · '+branch+' · '+label
        plan['link'] = 'https://xavoks-oura.jo3.org/poe2/#'+key+('/8' if mode=='maps' else '/6')+'/tree&route='+mode
        if mode=='late':
            delay(plan, storm)
            plan['description'] = plan['description'].replace('С 54-го','По этому пути с 66-го')
        note = 'Шаги 49 и 65. С двумя изумрудами следи за расходом LB.' if mode=='pair' else 'Первое гнездо на шаге 76. До 66-го играй двумя редкими мечами.'
        if mode=='maps':
            note = 'Перестройка на 110 очках с тремя изумрудами. Проверь ловкость и запас маны.'
        plan['description'] = name+' · '+note+' '+plan['description'].split(' · ',1)[1]
        nodes = []
        socket = next(s['n'] for s in order if s['id']==22613)
        for i,s in enumerate(order,1):
            parent = s['from']
            assert s['n']==i and (0 < parent < i or (i==1 and not parent))
            assert s['id'] not in old or s['gameId']==old[s['id']]
            lines = [f"Шаг {i} · {s['name']}"]
            if parent and parent!=i-1:
                lines.append(f"Ветка от шага {parent} · {order[parent-1]['name']}")
            if s['name']=='Гнездо для самоцвета':
                lines.append('Изумруд на урон и скорость атак. Сапфир на щит, если нужна защита.')
            if s['name']=='Меридиан души':
                lines.append(f'Нужно гнездо на шаге {socket}.')
            nodes.append(dict(id=s['gameId'],weapon_set=0,additional_text='\n'.join(lines)))
        plan['passives'] = nodes+source['passives'][-8:]
        assert len(nodes)==123 and len({s['id'] for s in plan['passives']})==131
        filename = guide['respec'] if mode=='maps' else name+'.build'
        if mode!='maps':
            guide[mode+'File']=filename
        (site/'plans'/filename).write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
