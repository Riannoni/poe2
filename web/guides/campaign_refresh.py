"""Align active dagger and Sorceress plans with the guide's controller layout."""
import json

# poe2db.tw/ru/Shadow_Assault, Shadow_Extraction, Eclipse, Rending_Dash, Wind_Dancer
UNLOCK = {'ShadowAssault':14, 'ShadowExtraction':22, 'Eclipse':52, 'RendingDash':14, 'WindDancer':10}
KEY = {'ViperStrike':'A', 'BladeOfNight':'A', 'ShadowAssault':'X', 'ShadowExtraction':'RB',
       'Shroud':'Y', 'Eclipse':'LB', 'ChargedSlash':'A', 'SandScour':'X', 'RendingDash':'Y',
       'BladeConduit':'RB', 'Earthrend':'RB до 76-го'}
WIND = 'С 10-го уровня при 21 ловкости и 30 духа. Начни с камня духа 4.'
DAGGER = ('На уровнях 76–89 используй «Мрачную сделку». С 90-го отключи её и вручную вложи '
          '«Отчаяние» в «Богохульство» за 60 духа.')


def _lineup(plan, dagger):
    gems = {s['id'].split('/')[-1][8:]:s for s in plan['skills']}
    for gem, row in gems.items():
        tip = row['additional_text']
        if gem in UNLOCK:
            lo = UNLOCK[gem]
            assert row['level_interval'][0] <= lo
            row['level_interval'][0] = lo
            for support in row.get('support_skills', []):
                if 'level_interval' in support:
                    assert support['level_interval'][1] >= lo
                    support['level_interval'][0] = max(lo, support['level_interval'][0])
        if gem == 'GrimBargain':
            tip = tip.replace('ур. 18','камень 18 с 78-го, до этого 17')
        if gem == 'WindDancer':
            tip = 'Танцующий с ветром · '+WIND+' С 14-го камень 5, с 26-го при 48 ловкости доступен камень 8.'
        if gem == 'RendingDash':
            tip = tip.replace('6–15 → 5','14–15 → 5')
        if gem == 'Earthrend':
            row['level_interval'][1] = 75
            row['support_skills'] = [s for s in row['support_skills'] if s['level_interval'][0]<=75]
            tip = tip.split('  76–',1)[0]+'\nС 76-го освободи RB для «Проводящего клинка».'
        if gem == 'BladeConduit':
            tip += '\nС 76-го замени «Разрез земли» на основной панели.'
        key = ('вторая панель' if dagger else 'LB') if gem=='Convalescence' else KEY.get(gem)
        if key:
            tip = tip.replace(' · ', ' · '+key+' · ', 1)
        row['additional_text'] = tip.replace('76–100 → 18', '76–77 → 17  78–100 → 18').replace('76–89 → 18', '76–77 → 17  78–89 → 18')
    if not dagger:
        # Keep the older support in place through level 75. At 90 it returns as the fifth link.
        links = gems['ChargedSlash']['support_skills']
        late, = [s for s in links if s['additional_text']=='Быстрые атаки II' and s['level_interval'][0]==90]
        links.remove(late)
        links.append(late)
    # The game planner can list the curse, but socketing it in Blasphemy is manual.
    curse, instruction = (('Despair','Отчаяние · Вложи в «Богохульство» вместо «Мрачной сделки».')
                          if dagger else ('Enfeeble','Слабость · Вложи в «Богохульство» вместе с «Возвышенным проклятием».'))
    plan['skills'].append(dict(id='Metadata/Items/Gems/SkillGem'+curse,level_interval=[90,100],
                               additional_text=instruction,support_skills=[]))
    return gems


def _cards(guide, gems, dagger, code):
    stages = guide['stages']
    final = stages[7]
    def tip(n, skill, text):
        row, = [g for g in stages[n]['skills'] if g['id']=='SkillGem'+skill]
        row['tip'] = text
    def add(n, skill, key, level, text):
        row = gems[skill]
        tags = [s['additional_text'] for s in row.get('support_skills', [])
                if s.get('level_interval',[1,100])[0]<=level<=s.get('level_interval',[1,100])[1]]
        stages[n]['skills'].append(dict(id='SkillGem'+skill, key=key,
            name=row['additional_text'].split(' · ')[0], supports=tags, tip=text))
    tip(0,'WindDancer',WIND)
    if dagger:
        tip(0,'ShadowAssault','С 14-го уровня при 17 ловкости и интеллекта. Камень 5. Из «Покрова» сразу срабатывает третий удар.')
        tip(1,'ShadowExtraction','С 22-го при 24 ловкости и интеллекта. Камень 7.')
        tip(3,'Eclipse','С 52-го при 51 ловкости и интеллекта. Камень 13. Нужно 100 славы.')
        for n in range(3,7):
            add(n,'WindDancer','',53 if n==3 else 60,'До 75-го, если хватает духа.')
            if n>3:
                add(n,'GhostDance','',60,'До 75-го. Если духа мало, оставь «Час нужды».')
        final['goal'] = DAGGER + (' Проверь запас тьмы.' if code=='02' else '')
        if code=='02':
            add(7,'Convalescence','',90,'С 76-го на второй панели. Восстанавливает щит.')
        tip(7,'Blasphemy',DAGGER)
        tip(7,'ShadowAssault','С 90-го и при пяти гнёздах вручную замени «Жестокость II» на «Объятия Уул-Нетол». Поддержки ниже показаны после замены.')
        tip(7,'Shroud','До 76-го оставь на RB «Извлечение тени». С 76-го запасной навык — «Бесплотные ножи» с «Жестокостью II», «Эффективностью II» и «Проколом».'
            + (' Для «Зазубренной кромки» возьми «Продление II».' if code=='05' else ''))
    else:
        for i in range(4,7):
            add(i,'Earthrend','RB',60,'По желанию. С 76-го освободи кнопку для «Проводящего клинка».')
        add(7,'RendingDash','Y',90,'Сохрани для отхода.')
        add(7,'TimeOfNeed','',90,'С 76-го проверь запас духа перед включением «Вестника грома».')
        tip(7,'BladeConduit','С 76-го замени «Разрез земли» на RB.')
        aura, = [g for g in final['skills'] if g['id']=='SkillGemBlasphemy']
        aura['tip'] += ' Вручную вложи «Слабость» и «Возвышенное проклятие» в «Богохульство».'


def refresh(site, heroes):
    for code in ('02','03','04','05'):
        guide = heroes[code]
        dagger = code in ('02','05')
        for field in ('file','respec'):
            if field not in guide:
                continue
            path = site/'plans'/guide[field]
            plan = json.loads(path.read_bytes())
            plan['link'] = 'https://xavoks-oura.jo3.org/poe2/#'+code+('/1' if field=='file' else '/8/tree&route=maps')
            gems = _lineup(plan,dagger)
            if field=='file':
                _cards(guide,gems,dagger,code)
            else:
                plan['description'] += ' С 76-го используй на RB «Проводящий клинок». На 90-м вручную вложи «Слабость» и «Возвышенное проклятие» в «Богохульство».'
            body = json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode()
            path.write_bytes(body)
            if field=='file':
                (site/'witch'/path.name).write_bytes(body)
