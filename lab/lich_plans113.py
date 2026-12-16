"""Generate 01 (1.14) and 06R (1.13) using the audited 1.12 inputs."""
import copy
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
    plan.update(link=LINK+'arc114', description=(
        '01 · Грозовой лич · 1.14. Два меча, шаги 1–110 и В1–В8. С 16-го Живая молния на X. Попади взмахом X → A для вращения, Y для выхода. '
        'В 22–44 попробуй Пронзание по боссу, с 45-го держи обычную A. С 60-го при наличии пятого ранга поставь Свирепость III. '
        'На картах оставь Вестник грома. Для защиты можно сменить его на Богохульство со Слабостью вручную. Мана выше 35%.'))
    attack = plan['skills'][0]
    attack['additional_text'] += ('\nНа боссе бей без стойки. Пронзание с 22-го временно. С 60-го при доступном пятом ранге замени Быстрые атаки II на Свирепость III. '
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
        '\nX · Попади взмахом по врагу. В стойке нажми A для вращения или RB для клинков.'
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
        living('Two', 'Живая молния II · ранг 4. Замени I, когда получишь II. Для RB с 76-го нужна ещё одна копия.', 46, 100),
        support('Inspiration', 'Эффективность I · в третье гнездо или вместо Власти, если у X есть молния с вещей.', 32, 75),
        support('InspirationTwo', 'Эффективность II · в третье гнездо. С молнией на вещах можно поставить вместо Власти.', 76),
        support('RageTwo', 'Свирепость II · в свободное гнездо после молний и Эффективности.', 76),
        dict(id='Metadata/Items/Gem/SupportGemCullingStrikeTwo', level_interval=[76, 100],
             additional_text='Добивание II · при наличии свободного гнезда.'),
    ]
    plan['skills'].append(skewer(False))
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
        if key == 'Offhand1' and lo == 80:
            q['additional_text'] += '\nВторой меч оставь и на 90-м. Вестник грома для карт. При 144 духа для защиты можно вместо Вестника собрать Богохульство + Слабость без усиления проклятия.'
        items.append(q)
    plan['inventory_slots'] = items
    return plan


def rupture():
    plan = json.loads((OUT/'MM-08B.build').read_text())
    plan.update(name='06R · Лич хаоса · Разрыв души', link=LINK+'dual06R', description=(
        '06R · Два меча · 1.13. Первые 21 очко как у 01. До Benevolence играй молнией. С 54-го с мечом переходи на хаос. '
        'В7–В8 от старта Лича к Разрыву души. На картах вручную вложи Отчаяние в Богохульство и включи ауру. '
        'Убивай проклятых рядом. Пачки X → A, босс A → A → Пронзание с отдельной кнопки. Убери Проводящий клинок. Держи ману выше 35%.'))
    plan['passives'][-2:] = [
        dict(id='AscendancyWitch3Small2', weapon_set=0, additional_text='В7 · Область действия проклятий\nИспытание 4 · от старта Лича. 15% увеличения области проклятий.'),
        dict(id='AscendancyWitch3Notable2', weapon_set=0, additional_text='В8 · Разрыв души\nИспытание 4 · от В7. У проклятых врагов, погибших рядом от тебя или союзника, 33% шанса взорваться на четверть максимума здоровья хаосом.')]
    plan['skills'] = [g for g in plan['skills'] if not g['id'].endswith('SkillGemBladeConduit')]
    plan['skills'].append(skewer(True))
    plan['skills'].append(gem('SkillGemDespair',
        'Отчаяние · вложи в Богохульство вручную. Включи ауру, оставь 60 духа под проклятие. Взрывы после В8. '
        'Цель на картах 18/0, затем 20/20 при 157 интеллекта. При 144 духа сними Ясность ума II перед Возвышенным проклятием.', 76))
    plan['skills'][0]['additional_text'] += '\nНа картах оставь Сияние Иш в разрезе. Два обычных удара для шока, затем Пронзание.'
    for slot in plan['inventory_slots']:
        key = slot['inventory_id']
        lo = slot['level_interval'][0]
        if key == 'Weapon1' and lo >= 76:
            slot['additional_text'] += '\nВместо Проводящего клинка оставь Пронзание. Для двух атак нужны свои копии поддержек.'
        if key == 'BodyArmour1' and lo == 66:
            slot['additional_text'] += '\nНа картах при запасе духа включи Богохульство с Отчаянием. Для взрывов после В8 убивай проклятых рядом.'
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
