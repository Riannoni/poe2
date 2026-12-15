"""Generate the five Russian routes from the same profiles as the planner."""
import base64
import hashlib
from pathlib import Path
import re
import zlib

STAGES=('Старт','Акт 1','Акт 2','Акт 3','Акт 4','Акт 5','Акт 6','Первые карты','Первый комплект','Вариант на урон')
GUIDES='[Быстрый старт](../START-v1.5.md) · [Импорт в игру](../GAME-v1.5.md) · [Офлайн-планировщик](../../offline-guide-v1.5.zip)'
INTRO={
    'MM-07B':'Для зачистки используйте молнии и быстрые удары мечами. На боссе без прислужников держите дистанцию для клинков и следите за маной. Как только взят «Проводник некромантии», старайтесь держать больше 35% маны.',
    'MM-03B':'Урон дают мечи, а контроль времени помогает пережить ошибку. После получения «Временного разрыва» при отходе помните, где стояли несколько секунд назад. Возврат восстановит прежние здоровье, щит и ману, но может вернуть в опасную зону.',
    'MM-06B':'Следите за шоком на цели. Урон по группе с «Вестником грома» трудно повторить на одиночном боссе. После получения «Силы воли» проверяйте ману под входящим уроном, даже если на неподвижной цели её хватает.',
    'MM-01B':'В начале наносите удары кинжалом, затем добавляйте тени. На картах оставьте «Клинок ночи» для групп и переходите на «Нападение из тени» против босса. После получения «Проводника некромантии» сохраняйте больше 35% маны.',
    'MM-02A':'Сначала освойте вход под «Покровом», затем научитесь подводить тени к одной цели. Получив «Временной разрыв», проверяйте место возврата перед прыжком. Короткая панель позволяет обойтись без «Оздоровления».',
}
GEAR={
    5:'Сначала найдите один подходящий клинок. На броне ищите здоровье и первое сопротивление, на обуви — скорость передвижения. Два оружия в образце показывают цель после первых находок.',
    15:'Сравните физический урон и скорость каждого клинка. На поясе и кольцах доберите характеристики для оружия. Сапоги со скоростью помогут выходить из-под ударов.',
    31:'Поменяйте слабейшее оружие. Сохраните нужную ловкость и силу при смене украшений. На нагруднике ценны здоровье и энергетический щит.',
    45:'Подберите нагрудник со щитом и сопротивлениями. Для третьей поддержки особенно полезно восстановление маны на кольцах.',
    53:'Сравните щит на нагруднике и шлеме. Перед заменой проверьте, какое сопротивление станет самым низким. Недостающие характеристики удобно добрать на поясе и кольцах.',
    60:'Сохраните сопротивления при смене нагрудника. Перед включением ещё одного постоянного эффекта проверьте запас духа. Ману и её восстановление ищите на украшениях.',
    65:'После штрафа проверьте огонь, холод и молнию по отдельности. На броне и кольцах доберите недостающее до 75%. Затем поднимайте сопротивление хаосу.',
    75:'Сначала сохраните сопротивления и характеристики. Ищите скорость передвижения на сапогах, щит на нагруднике и шлеме, восстановление маны на кольцах.',
    90:'Приоритет у нагрудника со щитом, жизнью и сопротивлениями. На амулете оставьте достаточно духа. До покупки второго клинка сверьте характеристики, скорость атаки и расход маны.',
    100:'Собирайте дорогие предметы по одному. Перед заменой проверьте уровень камней, характеристики и сопротивления на всём комплекте. Отдельно сверьте самоцветы и пассивное умение на амулете.',
}
GATE={
    5:'Убедитесь, что после двух серий хватает маны на основную атаку. При необходимости используйте флакон.',
    15:'По обычным группам хватает основной атаки. Оставляйте ману на отход.',
    31:'После испытания проверьте, хватает ли характеристик оружию и камням. Если атака прерывается, отложите ускорение.',
    45:'До открытия третьего гнезда оставьте две поддержки. После открытия проверьте длинную серию по одной цели.',
    53:'Сохраните нужные характеристики после смены брони и проверьте сопротивления после штрафов.',
    60:'Все запланированные постоянные умения включаются. Если духа пока мало, оставьте прежний набор и доберите награду.',
    65:'Перед выходом на карты доберите по 75% сопротивления каждой стихии и проверьте запас маны после подготовки.',
    75:'Сравните новый комплект со старым на одной карте. Повышайте уровень основной атаки, когда сохраняется непрерывная серия.',
    90:'Остановиться на этом этапе можно надолго. Сначала убедитесь, что хватает маны при реальном движении и серия не обрывается на боссе.',
    100:'Этот комплект предполагает четыре постоянные награды Великой экспедиции. Если они ещё не собраны, выберите вариант до экспедиции.',
}

def fmt(value, digits=0, sign=False):
    return format(value,('+' if sign else '')+f',.{digits}f').replace(',',' ').replace('.',',').replace('-','−')

def pack(lines):
    text=' '.join(dict.fromkeys(t.strip() for t in lines if t and t.strip()))
    return re.sub(r'; (.)',lambda m:'. '+m[1].upper(),text)

def name(skill):
    return skill['name'].split(' ·')[0]

def gems(group):
    return ' → '.join([group['name'], *group['supports']])

def main(v):
    return next(g for g in v['skills'] if g['enabled'] and name(g)==v['mainSkill'])

def selected(b):
    variants={v['id']:v for v in b['variants']}
    return [*sorted(b['campaignProfiles'],key=lambda x:x['level']),variants['entry90'],variants['ideal100']]

def idents(v, ascend):
    return {n['id']:n['name'] for n in v['tree']['nodes']
            if bool(n.get('ascendancy'))==ascend and n['type'] in ('Notable','Keystone')}

def delta(v,previous,ascend):
    latest=idents(v,ascend)
    old=idents(previous,ascend) if previous else {}
    order={n['id']:n['point'] for n in v.get('passiveOrder',[])}
    return [latest[k] for k in sorted(latest.keys()-old.keys(),key=lambda k:(order.get(k,1000),k))]

def references():
    return {hashlib.sha256(p.read_bytes()).digest():p for p in sorted(Path('lab/results').rglob('*.xml'))}

def xml_link(v,refs,text='Открыть XML для PoB'):
    raw=zlib.decompress(base64.urlsafe_b64decode(v['code']+'==='))
    source=v.get('origin')
    candidate=Path(source) if isinstance(source,str) and source.startswith('lab/results/') and '..' not in Path(source).parts else None
    if not candidate or not candidate.is_file() or candidate.read_bytes()!=raw:
        candidate=refs.get(hashlib.sha256(raw).digest())
    if not candidate:
        return text if text!='Открыть XML для PoB' else '[Код в офлайн-планировщике](../../offline-guide-v1.5.zip)'
    return f'[{text}](../../{candidate.as_posix()})'

def cell(text):
    return text.replace('|',r'\|').replace('\n',' ')

def kit(v):
    names={q['slot']:q for q in v['items']}
    rows=[]
    for slot in ('Правая рука','Левая рука','Нагрудник','Шлем','Сапоги','Перчатки','Амулет','Кольцо 1','Кольцо 2','Пояс'):
        if slot not in names:
            continue
        i=names[slot]
        mods=[l for l in i['raw'].splitlines()[2:] if l.startswith(('+','−','-','Добавляет ','Похищение ','Восстановление ','Увеличения и уменьшения ')) or re.match(r'^\d+',l) or l.startswith(('Даёт пассивное','Руна','Большая руна','Малая руна'))]
        if mods:
            rows.append(f"| {slot} | {cell(i['name'])} | {cell(' · '.join(mods))} |")
    if not rows:
        return ''
    return '\n'.join(['<details><summary>Предметы и свойства в образце</summary>','','| Место | Предмет | Примеры свойств |','|---|---|---|',*rows,'','</details>'])

def alternatives(b,refs):
    by_id={v['id']:v for v in b['variants']}
    lines=['### Как улучшить комплект на 90-м уровне']
    if b['id'] in ('MM-07B','MM-03B','MM-06B'):
        lines+=['Если маны хватает, начните с бюджетной замены оружия. Для коротких схваток попробуйте «Быстрые атаки II». Для длинной фазы босса сравните со «Свирепостью III», которой нужно время на разгон. При остановках серии верните «Эффективность II».']
        choices=['swap-rapid90','swap-rage90'] if all(q in by_id for q in ('swap-rapid90','swap-rage90')) else ['rapid90','rage90']
    else:
        text=('С фокусом на неподвижном боссе попробуйте «Крещендо II». При пропуске второй волны теней верните «Быстрые атаки II».'
              if b['id']=='MM-01B' else
              'С фокусом попробуйте «Быстрые атаки II» вместо «Эффективности II». Верните прежнюю поддержку, если не хватает маны.')
        lines+=[text+' Этот комплект требует «Корону глаз», «Нить света» и нагрудник с духом. Проверьте сопротивления после замены. [Расчёт цикла и пропусков теней](../../lab/results/v1.5/cycle/README.md).']
        choices=['swap90','focus90']
    if b['id']=='MM-07B' and 'focus-rage90' in by_id:
        choices+=['focus-rapid90','focus-rage90']
        lines.append('Позже попробуйте [меч с фокусом и автоматической «Слабостью»](../../lab/results/v1.5/swords/focus/README.md). Понадобятся «Корона глаз», «Нить света» с 12% и нагрудник на 44 духа. Расчёт с парой за 20 сфер на этот комплект не распространяется.')
    for k in choices:
        if k not in by_id:
            continue
        w=by_id[k]
        label=xml_link(w,refs,w['choice'])
        lines.append(f"**{label}** · {fmt(w['netMana'],1,True)} маны/с · {w['spirit']['unreserved']} духа свободно.\n\n{gems(main(w))}.")
        if k=='swap-rapid90':
            lines.append(pack([w['tradeoff']]))
        if w.get('notes'):
            lines.append(pack([w['notes']]).replace('в броню две большие руны вдохновения','по одной большой руне вдохновения в нагрудник и шлем').replace('Две большие руны вдохновения в броню.','По одной большой руне вдохновения в нагрудник и шлем.'))
    return lines

def subskills(v,keep):
    other=[g for g in v['skills'] if g['enabled'] and name(g) not in keep]
    if not other:
        return ''
    rows=[]
    for g in other:
        text=' → '.join(g['supports']) or 'Без поддержек'
        rows.append(f"| {cell(g['name'])} | {cell(text)} |")
    return '\n'.join(['<details><summary>Остальные включённые умения и поддержки</summary>','','| Умение | Камни в гнёздах |','|---|---|',*rows,'','</details>'])

def navigation(levels,i):
    a=[]
    if i:
        a.append(f'[← Ур. {levels[i-1]}](#lvl-{levels[i-1]})')
    a.append('[К оглавлению](#route)')
    if i+1<len(levels):
        a.append(f'[Ур. {levels[i+1]} →](#lvl-{levels[i+1]})')
    else:
        a.append('[Все комплекты →](#kits)')
    return ' · '.join(a)

def changes(v,previous):
    old={n['id']:n for n in previous['tree']['nodes']} if previous else {}
    new={n['id']:n for n in v['tree']['nodes'] if not n.get('ascendancy') and n['type']!='ClassStart'}
    ordered=v.get('passiveOrder',[])
    rows=[]
    for n in ordered or new.values():
        idx=n['id']
        if idx not in new:
            continue
        if idx in old and new[idx]['name']==old[idx]['name']:
            continue
        label=new[idx]['name']
        if idx in old:
            label=old[idx]['name']+' → '+label
        rows.append(f"| {n.get('point','—')} | {cell(label)} | {idx} |")
    if not rows:
        return ''
    text=('Номера шагов даны для полного дерева этого этапа. Уже взятые узлы пропущены.' if ordered else
          'Сверяйте путь в XML. Здесь перечислены только изменения относительно предыдущего этапа.')
    return '\n'.join([f'<details><summary>Изменения дерева · всего обычных очков {v["points"]}</summary>','',text,'','| Шаг | Что взять или поменять | Узел |','|---:|---|---:|',*rows,'','</details>'])

def section(b,i,route,refs):
    v=route[i]
    previous=route[i-1] if i else None
    level=v['level']
    lines=[f'<a id="lvl-{level}"></a>',f'## {i+1}. {STAGES[i]} · уровень {level}',xml_link(v,refs)]
    if level==90:
        lines.append('**Начальная точка сравнения** — торговая пара и основная атака 18-го уровня. Когда маны хватает, сразу проверьте [следующее улучшение](#upgrade).')
    if level==100:
        lines.append('**Необязательный ориентир.** В этом варианте важны сразу оружие, уровни камней, самоцветы и награды. Урон и защита относятся только к этому набору.')
    if v.get('advice'):
        lines.append(pack([v['advice']]))
    if v.get('unlock'):
        lines.append(pack([v['unlock']]))
    primary=main(v)
    lines += ['### Связки и управление',f"**{primary['name']}**"+(' → '+' → '.join(primary['supports']) if primary['supports'] else ' · без поддержек')]
    keep={v['mainSkill']}
    for g in v['skills']:
        if g['enabled'] and name(g) in ('Клинок ночи','Нападение из тени') and name(g) not in keep:
            role='По группам' if name(g)=='Клинок ночи' else 'Против сильной цели'
            lines.append(f'**{role}** · '+gems(g))
            keep.add(name(g))
    if previous:
        before=main(previous)
        if previous['mainSkill']!=v['mainSkill']:
            lines.append(f"В расчёте основной атаки «{previous['mainSkill']}» сменяется на «{v['mainSkill']}». Сравнивайте их по отдельности.")
        else:
            minus=[s for s in before['supports'] if s not in primary['supports']]
            plus=[s for s in primary['supports'] if s not in before['supports']]
            diff=[]
            if minus:
                diff+=['Снимите '+', '.join('«'+q+'»' for q in minus)+'.']
            if plus:
                diff+=['Добавьте '+', '.join('«'+q+'»' for q in plus)+'.']
            if diff:
                lines+=[' '.join(diff)]
    lines.append(f"**На панели · {v['buttons']}**\n\n"+' · '.join(v['actions']))
    flow=v['flow']
    play=['- **Зачистка** — '+pack(flow['clear']),'- **Босс** — '+pack(flow['boss'])]
    if v.get('automatic') and 'автоматических эффектов в плане нет' not in v['automatic']:
        play+=['- **Автоматически** — '+pack([v['automatic']])]
    if flow.get('safety'):
        play+=['- **Защита и мана** — '+pack(flow['safety'])]
    lines+=['\n'.join(play),subskills(v,keep),'### Снаряжение и дерево',GEAR[level]]
    armor={q['slot']:q['name'] for q in v['items']}
    hands=[armor[s]for s in ('Правая рука','Левая рука') if s in armor]
    if len(hands)==2 and hands[0]==hands[1]:
        hands=[hands[0]+' × 2']
    lines.append('**В образце** — '+' + '.join(hands)+'. Нагрудник — '+armor['Нагрудник']+'. Обувь — '+armor['Сапоги']+'.')
    for line in v['plan'].get('gear',[]):
        if line.startswith(('Нужно по расчёту','Требования к характеристикам')):
            lines.append(line)
    lines.append(kit(v))
    asc=delta(v,previous,True)
    notable=delta(v,previous,False)
    if asc:
        lines.append('**Восхождение** — '+', '.join('«'+q+'»' for q in asc)+'. Возьмите после испытания.')
    if notable:
        lines.append('**Новые ключевые узлы** · '+' · '.join(notable))
    if previous:
        old={n['id']:n['name']for n in previous['tree']['nodes']}
        current={n['id']for n in v['tree']['nodes']}
        removed=[f"{label} ({id_})" for id_,label in old.items() if id_ not in current]
        if removed:
            lines.append('**Верните очки** · '+' · '.join(removed))
    lines.append(changes(v,previous))
    r=v['resists']
    res=' / '.join(fmt(r[k])+'%'for k in ('fire','cold','lightning','chaos'))
    lines.append(f"**В расчёте** · здоровье {fmt(v['life'])} · щит {fmt(v['es'])} · свободно духа {fmt(v['spirit']['unreserved'])} из {fmt(v['spirit']['total'])}. Сопротивления огню, холоду, молнии и хаосу — {res}.")
    lines.append('**Когда двигаться дальше.** '+GATE[level] if level!=100 else '**Проверка комплекта.** '+GATE[level])
    if level==90:
        lines+=['<a id="upgrade"></a>',*alternatives(b,refs)]
    if level==100:
        profiles={q['id']:q for q in b['variants']}
        if 'campaign100' in profiles:
            lines.append(xml_link(profiles['campaign100'],refs,'Скачать вариант до Великой экспедиции'))
        if 'recovery100' in profiles:
            alt=profiles['recovery100']
            lines.append('Если часто погибаете от удара, сравните '+xml_link(alt,refs,'защитный комплект')+f". Его порог физического удара по модели составляет {fmt(alt['physMaxHit'])} против {fmt(v['physMaxHit'])} в варианте на урон.")
        if 'ideal100-manual' in profiles:
            alt=profiles['ideal100-manual']
            lines.append('Для длинной фазы босса сравните '+xml_link(alt,refs,'ручное «Отчаяние»')+'. '+pack([alt['tradeoff']]))
        for aura in ('ideal100-auto','aura100'):
            if aura in profiles:
                alt=profiles[aura]
                lines.append('Чтобы освободить кнопку, сравните '+xml_link(alt,refs,'вариант с аурой')+'. Следите за расстоянием до босса и потерей защиты. '+pack([alt['tradeoff']]))
    lines.append(navigation([w['level'] for w in route],i))
    return lines

def render(b,refs):
    route=selected(b)
    assert [v['level'] for v in route]==[5,15,31,45,53,60,65,75,90,100]
    intro=[f"# {b['name']} · {b['weapon'].lower()}",'[Все маршруты](README.md) · '+GUIDES,
           f"**{b['className']} → {b['ascendancy']}** · {b['theme']}",INTRO[b['id']],
           'Первые уровни проходите с тем, что нашли. Цифры и состав вещей показывают образец для проверки. Копировать дорогой комплект 100-го уровня для выхода на карты не требуется.',
           '<a id="route"></a>','## Оглавление']
    rows=['| Этап | Уровень | Основная атака | Поддержки | Кнопки | Импорт |','|---|---:|---|---:|---:|---|']
    asc=[]
    for i,v in enumerate(route):
        lv=v['level']
        rows.append(f"| [{STAGES[i]}](#lvl-{lv}) | {lv} | {main(v)['name']} | {len(main(v)['supports'])} | {v['buttons']} | {xml_link(v,refs,'XML')} |")
        for a in delta(v,route[i-1] if i else None,True):
            asc.append(f'[{a}](#lvl-{lv})')
    intro+=['\n'.join(rows),'[Улучшения на 90-м уровне](#upgrade) · [Сравнить все комплекты](#kits) · [Награды и камни](../../lab/results/v1.5/campaign/README.md)',
            '**Восхождение по испытаниям**\n\n'+' → '.join(asc),
            'В каждой связке первым указано умение, затем поддержки. Римская цифра обозначает версию поддержки. Уровень камня показан до бонусов предметов. Встроенные умения оружия и дерева не нужно вырезать из камней.']
    body=[]
    for i in range(len(route)):
        body+=section(b,i,route,refs)
    table=['| Вариант и XML | Кнопки | Урон/с | Щит | Физ. удар | Дух свободно | Мана/с |','|---|---:|---:|---:|---:|---:|---:|']
    for w in b['variants']:
        table.append(f"| {xml_link(w,refs,cell(w['label']))} | {w['buttons']} | {fmt(w['dps'])} | {fmt(w['es'])} | {fmt(w['physMaxHit'])} | {fmt(w['spirit']['unreserved'])} | {fmt(w['netMana'],1,True)} |")
    end=['<a id="kits"></a>','## Все комплекты после кампании',
         'Для сравнения выберите одинаковую цель и проверьте условия усилений. В таблице приведён урон основной атаки. Паузы на подготовку, движение, попадания теней и дополнительные эффекты меняют результат боя. Порог физического удара относится к условиям профиля.',
         '\n'.join(table),
         '[Цены и подбор вещей](../../lab/results/v1.4/market/README.md) · [Фокус и дух](../../lab/results/v1.4/market/focus.md) · [Проверка расчётов](../../lab/results/v1.5/audit/README.md)',
         '[К оглавлению](#route) · [Все маршруты](README.md)']
    return '\n\n'.join(line for line in intro+body+end if line)+'\n'

def make(data,folder='docs/roadmaps-v1.5'):
    out=Path(folder)
    out.mkdir(exist_ok=True,parents=True)
    refs=references()
    rows=['| Маршрут | Класс | Восхождение | Уровень 90 | Все варианты |','|---|---|---|---|---|']
    for b in data['builds']:
        filename=b['id']+'.md'
        (out/filename).write_text(render(b,refs),encoding='utf-8')
        rows.append(f"| [{b['name']}]({filename}) | {b['className']} | {b['ascendancy']} | [Снаряжение]({filename}#lvl-90) | [Комплекты]({filename}#kits) |")
    (out/'README.md').write_text('\n\n'.join(['# Пять маршрутов · версия 1.5', GUIDES,
        'Выберите класс и оружие. В каждом маршруте есть десять этапов с основной связкой, кнопками, порядком Восхождения, приоритетами брони и файлами для PoB. При первом прохождении начните с берега. На картах откройте нужный уровень.',
        '\n'.join(rows),'[Открыть архив планов для игры](../../poe2-game-v1.5.zip) · [Рынок](../../lab/results/v1.4/market/README.md) · [Сравнение с сообществом](../../lab/results/v1.5/sources/README.md)'])+'\n',encoding='utf-8')
