"""Generate 01 (2.1) and 06R (2.1) using the audited 1.12 inputs."""
import copy
import jewel_routes
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'builds/witch'
BASE = ROOT / 'lab/results/v1.13'
GEMS = 'Metadata/Items/Gems/'
LINK = 'https://xavoks-oura.jo3.org/poe2/guide/#'
OLD = gzip.decompress((BASE/'01-before.build.gz').read_bytes())
assert hashlib.sha256(OLD).hexdigest() == '0d635f31c316f49e376863f85c95c9590959b79cb4fb2c2f009074991b9ec4df'


def pack(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def gem(name, text, start, end=100):
    return dict(id=GEMS+name, level_interval=[start, end], additional_text=text)


def support(name, text, start, end=100):
    return gem('SupportGem'+name, text, start, end)


def skewer(chaos):
    end = 100 if chaos else 44
    note = ('Пронзание · отдельная кнопка для босса. Уровень героя 22, камень умения 7, 24 силы и 24 ловкости. '
            'Сначала 1–2 рывка. Сохрани X → A для пачек, Y для выхода. До Бездушной формы или при нехватке маны оставь Эффективность I.')
    first = [
        support('LightningInfusion', 'Власть молний · отдельная копия', 22, min(end, 53)),
        support('Inspiration', 'Эффективность I · 27 маны за рывок на камне 7', 22, 30),
        support('MartialTempo', 'Быстрые атаки I · после Бездушной формы при достатке маны', 31, min(end, 45))]
    if not chaos:
        note += '\nК 45-му для длинных серий вернись к обычной A без стойки. Этот камень можно снять.'
    else:
        note += ('\nС 54-го меняй Власть молний на Власть хаоса только с Benevolence. На картах в ауре Отчаяния дай два обычных A, затем серию Пронзаний. '
                 'Если не попадаешь в упор, держи A. При +5 к умениям или нехватке маны ставь Эффективность II вместо Мастерства.')
        first += [
            support('MartialTempoTwo', 'Быстрые атаки II · своя копия', 46),
            support('CloseCombat', 'Бой вплотную I · третье гнездо', 45, 59),
            support('ChaosInfusion', 'Власть хаоса · только с Benevolence', 54),
            support('CloseCombatTwo', 'Бой вплотную II · когда доступен ранг 5', 60),
            support('RageThree', 'Свирепость III · четвёртое гнездо', 75),
            support('PhysicalMastery', 'Мастерство физического урона · при дорогих рывках замени на Эффективность II', 90)]
    return dict(**gem('SkillGemSkewer', note, 22, end), support_skills=first)


def storm():
    plan = json.loads(OLD)
    plan.update(link='https://xavoks-oura.jo3.org/poe2/#01/3', description=(
        '01 · Грозовой лич · 2.1. Два меча, шаги 1–110 и В1–В8. С 16-го Живая молния на X. Попади взмахом X → A для вращения, Y для выхода. '
        'С 31-го RB — Проводящий клинок вблизи босса, затем A без стойки. В 22–44 Пронзание на LB по желанию. С 60-го при наличии пятого ранга поставь Свирепость III. '
        'На картах оставь Вестник грома. Для защиты можно сменить его на Богохульство со Слабостью вручную. Мана выше 35%.'))
    attack = plan['skills'][0]
    attack['additional_text'] += ('\nНа боссе бей без стойки. С 31-го поставь Проводящий клинок рядом с целью перед серией A. С 60-го при доступном пятом ранге замени Быстрые атаки II на Свирепость III. '
                                  'С пятым гнездом верни Быстрые атаки II. Если не хватает маны, используй Эффективность II.')
    links = attack['support_skills']
    for g in links:
        if g['id'].endswith('GemMartialTempoTwo') and g['level_interval'][0] == 46:
            g['level_interval'][1] = 59
        if g['id'].endswith('GemRageThree'):
            g['level_interval'][0] = 60
            g['additional_text'] = 'Свирепость III · ранг 5. До получения оставь Быстрые атаки II.'
    attack['support_skills'] = [g for g in links if not g['id'].endswith('GemInspirationTwo')]
    sand = next(s for s in plan['skills'] if s['id'].endswith('SkillGemSandScour'))
    sand['additional_text'] = '\n'.join(sand['additional_text'].splitlines()[:2]) + (
        '\nX · Попади взмахом по врагу. Не отпуская X, нажми A для вращения. Для Проводящего клинка стойка не нужна.'
        '\nС 16-го поставь в X Власть молний и Живую молнию I. На A оставь свои камни. '
        'Когда доступен ранг 4, замени I на II. Если X уже наносит урон молнией с вещей, вместо Власти можно взять Эффективность.'
        '\nПока нет нужных камней или не хватает маны, оставь Эффективность. Третье гнездо открывай по возможности.')
    # The game uses singular Gem for Living Lightning, plural Gems for Lightning Infusion.
    def living(suffix, text, start, end):
        return dict(id='Metadata/Items/Gem/SupportGemLivingLightning'+suffix,
                    additional_text=text, level_interval=[start, end])

    sand['support_skills'] = [
        support('Inspiration', 'Эффективность I · до получения Живой молнии', 1, 15),
        support('LightningInfusion', 'Власть молний · отдельная копия для X. Нужна, пока взмах не наносит урон молнией с вещей.', 16),
        living('', 'Живая молния I · ранг 2. Задень врага взмахом X с уроном молнией, затем нажми A.', 16, 45),
        living('Two', 'Живая молния II · ранг 4. Замени I, когда получишь II.', 46, 100),
        support('Inspiration', 'Эффективность I · в третье гнездо или вместо Власти, если у X есть молния с вещей.', 32, 75),
        support('InspirationTwo', 'Эффективность II · в третье гнездо. С молнией на вещах можно поставить вместо Власти.', 76),
        support('RageTwo', 'Свирепость II · в свободное гнездо после молний и Эффективности.', 76),
        dict(id='Metadata/Items/Gem/SupportGemCullingStrikeTwo', level_interval=[76, 100],
             additional_text='Добивание II · при наличии свободного гнезда.'),
    ]
    # Move the existing late-game gem into the slot previously used by Earthrend.
    skills = plan['skills']
    blade = next(s for s in skills if s['id'] == GEMS+'SkillGemBladeConduit')
    skills.remove(blade)
    blade['level_interval'] = [31, 100]
    blade['additional_text'] = (
        'Проводящий клинок · RB с 31-го уровня. Камень умения 9, 32 силы и 32 ловкости.\n'
        'Подойди к боссу, нажми RB и бей обычной A. Заряженная земля держится 4 с, базовая перезарядка 6 с. '
        'Повторяй, когда цель рядом. На группах оставь X → A.\n'
        'Сначала камень 9. Поднимай уровень по мане и характеристикам, ориентир на картах — 15.')
    blade['additional_text'] += '\nКамень 9. Две поддержки на урон стоят 57 маны, с третьей «Эффективностью I» расход падает до 40. При двух гнёздах и нехватке маны оставь «Власть молний» и «Эффективность I» за 34 маны.'
    blade['support_skills'] = [
        support('LightningInfusion', 'Власть молний · своя копия. При нехватке маны в двух гнёздах замени Стихийное оружие II на Эффективность I.', 31),
        support('PrimalArmamentTwo', 'Стихийное оружие II · своя копия для RB', 31),
        support('Inspiration', 'Эффективность I · третье гнездо при наличии', 32, 75),
        support('InspirationTwo', 'Эффективность II · третье гнездо', 76),
        support('IngenuityTwo', 'Ускорение перезарядки II · четвёртое гнездо', 76),
        support('CloseCombatTwo', 'Бой вплотную II · пятое гнездо по мане', 90),
    ]
    blade['additional_text'] += '\nКачество 20% и Ускорение перезарядки II сокращают откат примерно до 3,76 с.'
    for skill in skills:
        if skill['id'].endswith('GemRendingDash'):
            skill['level_interval'][0] = 14
            skill['support_skills'][0]['level_interval'][0] = 14
            skill['additional_text'] = skill['additional_text'].replace('6–15 → 5','14–15 → 5')
        if skill['id'].endswith('GemWindDancer'):
            skill['level_interval'][0] = 10
            skill['additional_text'] = 'Танцующий с ветром · с 10-го уровня и 21 ловкости. Камень духа 4. Нужно 30 духа.'
        if skill['id'].endswith('GemGhostDance'):
            skill['additional_text'] = 'Призрачный танец · на 32-м достаточно камня 9. С 36-го можно 10. Для двух танцев нужно 60 духа.'
        if skill['id'].endswith('GemTimeOfNeed'):
            skill['additional_text'] += '\nС тремя аурами нужно 90 духа. Ясность ума I требует ещё 10, II ещё 20.'
        skill['additional_text'] = skill['additional_text'].replace('76–89 → 18','76–77 → 17  78–89 → 18').replace('76–100 → 18','76–77 → 17  78–100 → 18')
    skills[next(i for i,s in enumerate(skills) if s['id'] == GEMS+'SkillGemEarthrend')] = blade
    dash = skewer(False)
    dash['additional_text'] = (
        'Пронзание · LB по желанию на уровнях 22–44. Камень умения 7, 24 силы и 24 ловкости. '
        'Используй для сближения. С 31-го в упор нажми RB, затем удерживай A. '
        'При нехватке маны оставь Эффективность I или убери Пронзание.')
    skills.append(dash)
    # Keep both swords from entry90. The old 90+ gear was a separate focus experiment.
    items = []
    for q in plan['inventory_slots']:
        lo, hi = q['level_interval']
        key = q['inventory_id']
        if lo == 90:
            continue
        if hi == 89:
            q['level_interval'][1] = 100
        if key == 'Weapon1' and lo == 54:
            old = copy.deepcopy(q)
            old['level_interval'][1] = 59
            items.append(old)
            q['level_interval'][0] = lo = 60
        if key == 'Weapon1' and lo >= 60:
            lines = q['additional_text'].splitlines()
            lines[2] = 'Власть молний + Стихийное оружие II + Свирепость III (пока её нет, Быстрые атаки II)'
            if lo >= 66:
                lines[2] += ' + Бой вплотную II'
            if lo == 80:
                lines[1] = 'Заряженный разрез · ур. 18 → цель 20/20'
                lines[2] += '. В пятое гнездо Быстрые атаки II, без дублей.'
            q['additional_text'] = '\n'.join(lines)
        if key == 'Offhand1' and 6 <= lo <= 75:
            lines = q['additional_text'].splitlines()
            assert lines[1].startswith('Разрез земли')
            if lo < 16:
                lines[1] = 'Попади взмахом X, затем нажми A. С 14-го оставляй Y для отхода.'
            elif lo < 31:
                lines[1] = 'С 22-го Пронзание на LB по желанию. С 31-го Проводящий клинок на RB, затем обычная A.'
            else:
                lines[1] = 'На боссе подойди вплотную, нажми RB (Проводящий клинок) и удерживай A. Оставь Y для отхода.'
            q['additional_text'] = '\n'.join(lines)
        if key == 'Offhand1' and lo == 80:
            q['additional_text'] += '\nВторой меч оставь и на 90-м. Вестник грома для карт. При 144 духа для защиты можно вместо Вестника собрать Богохульство + Слабость без усиления проклятия.'
        items.append(q)
    plan['inventory_slots'] = items
    data = json.JSONDecoder().raw_decode((OUT/'index.html').read_text().split('const data=',1)[1])[0]
    jewel_routes.apply(plan,data['swords']['steps'],storm=True)
    return plan


def rupture():
    plan = json.loads((OUT/'MM-08B.build').read_text())
    plan.update(name='06R · Лич хаоса · Разрыв души', link='https://xavoks-oura.jo3.org/poe2/#06R/5', description=(
        '06R · До Benevolence играй молнией. С 54-го с мечом переходи на хаос в обеих атаках. '
        'В7–В8 от старта Лича к Разрыву души. На картах вложи Отчаяние в Богохульство вручную. Взрывы при убийстве проклятых рядом. '
        'Группы X → A. На боссе с 31-го RB в упор, затем A и Пронзание на LB. Оставляй больше 35% маны.'))
    plan['passives'][-2:] = [
        dict(id='AscendancyWitch3Small2', weapon_set=0, additional_text='В7 · Область действия проклятий\nИспытание 4 · от старта Лича. 15% увеличения области проклятий.'),
        dict(id='AscendancyWitch3Notable2', weapon_set=0, additional_text='В8 · Разрыв души\nИспытание 4 · от В7. У проклятых врагов, погибших рядом от тебя или союзника, 33% шанса взорваться на четверть максимума здоровья хаосом.')]
    dash = skewer(True)
    dash['additional_text'] = (
        'Пронзание · LB с 22-го уровня, камень умения 7, 24 силы и 24 ловкости. В начале хватит 1–2 рывков. '
        'С 54-го меняй Власть молний на Власть хаоса только с Benevolence. Для двух атак нужны свои копии поддержек. '
        'С Сиянием Иш в разрезе дай два обычных A, затем держи LB. Если проскакиваешь мимо, бей A. '
        'С Призмой на Пронзание или при нехватке маны замени Мастерство на Эффективность II.')
    plan['skills'].insert(3, dash)
    plan['skills'][0]['additional_text'] += '\nСияние Иш оставь в разрезе. Обычная A может наложить шок при уроне хаосом.'
    for slot in plan['inventory_slots']:
        if slot['inventory_id'] == 'BodyArmour1' and slot['level_interval'][0] == 66:
            slot['additional_text'] += '\nНа картах включи Богохульство с Отчаянием. Для взрывов после В8 убивай проклятых рядом.'
    return plan


def build():
    storm_plan = storm()
    alt = rupture()
    page = OUT/'index.html'
    before, tail = page.read_text().split('const data=', 1)
    data, end = json.JSONDecoder().raw_decode(tail)
    guide = copy.deepcopy(data['chaos'])
    guide.update(name=alt['name'], file='MM-08R.build')
    guide['asc'][-2:] = [
        {'n':7, 'id':62797, 'name':'Область действия проклятий', 'from':0},
        {'n':8, 'id':23352, 'name':'Разрыв души', 'from':7}]
    data['rupture'] = guide
    page.write_text(before+'const data='+pack(data)+tail[end:])
    for name, plan in [('MM-07B.build',storm_plan),('MM-08R.build',alt)]:
        (OUT/name).write_text(pack(plan))
        print(name, len(pack(plan).encode()), 'bytes')


if __name__ == '__main__':
    build()
