"""Optional map-only respecs. Keep the campaign plan and its saved progress separate."""
from copy import deepcopy

SOCKET = 'Гнездо для самоцвета'
# Parent numbers refer to the current campaign guide. New nodes follow in graph order.
ELEMENTS = [
    (144, 'elemental27', 'Урон от стихий и накопление заморозки'),
    (61246, 'elemental26', 'Урон от стихий и накопление заморозки'),
    (64213, 'elemental16', 'Урон от стихий и накопление заморозки'),
    (12611, 'elemental32', 'Подчинение стихий'),
    (31683, 'jewel_slot1963', SOCKET)]
FLASK = [
    (41437, 'mana_flasks16', 'Регенерация маны'),
    (57424, 'mana_flasks17', 'Регенерация маны'),
    (54425, 'mana_flasks18', 'Небесная смесь'),
    (36130, 'jewel_slot2007', SOCKET)]
ARMOUR = [
    (40377, 'energy_shield_and_armour21', 'Броня от стихий и начало перезарядки щита'),
    (7554, 'energy_shield_and_armour22', 'Начало перезарядки щита и броня от стихий'),
    (23039, 'energy_shield_and_armour23', 'Начало перезарядки щита и броня от стихий'),
    (64770, 'energy_shield_and_armour24', 'Моргана'),
    (344, 'jewel_slot2012', SOCKET)]
SECOND = [(61419, 'jewel_slot1972', SOCKET)]


def variant(key, path, source):
    plan = deepcopy(source)
    early = path['steps'][:110]
    if key == '01':
        drop = {16,17,18,106,107}
        attributes = {i:'Интеллект' for i in [3,4,5]}
        branches = [(102, ELEMENTS)]
    elif key in ('06','06R'):
        drop = {16,17,18,83,84,85,86,94,97}
        attributes = {3:'Интеллект',4:'Интеллект',5:'Интеллект',6:'Интеллект',7:'Сила',8:'Сила'}
        branches = [(57,FLASK),(88,ARMOUR)]
    elif key in ('03','04'):
        drop = {105}
        attributes = {}
        branches = [(99,SECOND)]
    else:
        return
    nodes = []
    mapped = {0:0}
    steps = []
    def add(num, pid, name, parent):
        n = len(nodes)+1
        assert parent < n and (n==1 or parent>0)
        lines = [f'Шаг {n} · {name}']
        if parent and parent!=n-1:
            lines.append(f"Ветка от шага {parent} · {steps[parent-1]['name']}")
        if name == SOCKET:
            if key in ('03','04') and num==61419:
                lines.append('Сапфир на 15% максимума щита, урон от стихий и бонус критического урона.')
            else:
                lines.append('Изумруд на атаки и скорость. В одно гнездо можно поставить Голоса с обычными самоцветами.')
        nodes.append(dict(id=pid,weapon_set=0,additional_text='\n'.join(lines)))
        steps.append(dict(n=n,id=num,name=name,**{'from':parent}))
        return n
    def keep(step):
        i=step['n']
        mapped[i]=add(step['id'],source['passives'][i-1]['id'],attributes.get(i,step['name']),mapped[step['from']])
    for s in early:
        if s['n'] not in drop:
            keep(s)
    for start,branch in branches:
        parent=mapped[start]
        for num,pid,name in branch:
            parent=add(num,pid,name,parent)
    assert len(steps)==110
    for s in path['steps'][110:]:
        keep(s)
    plan['passives']=nodes+source['passives'][-8:]
    assert len(set(n['id'] for n in plan['passives']))==len(source['passives'])
    count = sum(s['name']==SOCKET for s in steps)
    assert count == (2 if key in ('03','04') else 3)
    plan['name']=key+' · '+path['name'].split(' · ')[-1]+' · '+str(count)+' гнезда'
    plan['link']='https://xavoks-oura.jo3.org/poe2/#'+key+'/7/tree&route=maps'
    tip = ('Нужен сапфир с 15% максимума щита.' if count==2 else
           'Проверь требования предметов и камней, меткость и ману в бою без убийств. При нехватке маны верни основной путь.')
    plan['description']=f'Перестройка на 110 обычных очках. {tip} Кампания и её нумерация шагов в основном плане.'
    return plan,steps
