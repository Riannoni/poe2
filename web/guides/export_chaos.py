"""Generate the controller layout for both Lich variants without editing historical plans."""
from copy import deepcopy


def _skills(plan):
    return {s['id'].rsplit('/SkillGem', 1)[-1]: s for s in plan['skills']}


def _support(name, label, lo, hi=100):
    return dict(id='Metadata/Items/Gems/SupportGem' + name,
                level_interval=[lo, hi], additional_text=label)


def _skewer(storm):
    lb = deepcopy(storm['Skewer'])
    lb['additional_text'] = (
        'Пронзание · LB с 22-го. Камень 7 требует 24 силы и 24 ловкости. Для рывка хватит 7, для урона поднимай вслед за A. '
        'После смены меча поставь свои копии поддержек. До 75-го при нехватке маны замени «Бой вплотную» на «Эффективность I». '
        'С 75-го добавь «Эффективность II». С 90-го возьми Свирепость III и Мастерство, при нехватке маны верни Эффективность II вместо Мастерства. '
        'С «Сиянием Иш» начни с двух A, затем держи LB. Если проскакиваешь мимо, бей A.'
    )
    lb['support_skills'] = [
        _support('LightningInfusion', 'Власть молний · до смены меча', 22, 53),
        _support('Inspiration', 'Эффективность I', 22, 30),
        _support('MartialTempo', 'Быстрые атаки I', 31, 45),
        _support('MartialTempoTwo', 'Быстрые атаки II', 46, 53),
        _support('CloseCombat', 'Бой вплотную I · третье гнездо', 45, 53),
        _support('ChaosInfusion', 'Власть хаоса · только с Благослонностью', 54),
        _support('MartialTempoTwo', 'Быстрые атаки II', 54),
        _support('CloseCombat', 'Бой вплотную I · третье гнездо', 54, 59),
        _support('CloseCombatTwo', 'Бой вплотную II · когда доступен ранг 5', 60),
        _support('InspirationTwo', 'Эффективность II · четвёртая до 90-го', 75, 89),
        _support('RageThree', 'Свирепость III · четвёртое гнездо', 90),
        _support('PhysicalMastery', 'Мастерство физического урона · пятое гнездо', 90),
    ]
    return lb


def _sand(storm):
    x = deepcopy(storm['SandScour'])
    x['additional_text'] = (
        'Песчаное очищение · X. Начни с 1, к концу третьего акта достаточно камня 9–10. '
        'Попади взмахом и, удерживая X, нажми A для вращения. Поддержки X усиливают сам взмах. '
        'Пока нет «Благослонности», сохраняй молнию. После перехода «Живая молния» перестаёт срабатывать. '
        'Обеспечь поддержками сначала A и LB. Если копий мало, оставь на X одну «Эффективность».'
    )
    early = []
    for gem in x['support_skills']:
        lo, hi = gem['level_interval']
        if lo <= 53:
            gem['level_interval'] = [lo, min(hi, 53)]
            early.append(gem)
    # Copy Living Lightning and Culling Strike, whose game IDs use Items/Gem.
    late = [g for g in x['support_skills']
            if g['id'].endswith(('SupportGemRageTwo', 'SupportGemCullingStrikeTwo'))]
    x['support_skills'] = early + [
        _support('Inspiration', 'Эффективность I', 54, 75),
        _support('InspirationTwo', 'Эффективность II', 76),
        _support('ChaosInfusion', 'Власть хаоса · с Благослонностью, после A и LB', 54),
        _support('MartialTempoTwo', 'Быстрые атаки II · третье гнездо', 54),
    ] + late
    return x


def revise_chaos(key, source, storm):
    """Return a new 06 or 06R game plan. Trees, item IDs and equipment gates stay intact."""
    if key not in ('06', '06R'):
        raise ValueError(key)
    plan = deepcopy(source)
    base = _skills(storm)
    skills = _skills(plan)
    if 'Skewer' not in skills:
        plan['skills'].insert(3, _skewer(base))
    else:
        skills['Skewer'].update(_skewer(base))
    skills['SandScour'].update(_sand(base))

    branch = ('В7–В8 ведут к «Разрыву души». Убивай проклятых рядом для взрывов.'
              if key == '06R' else 'В7–В8 ведут к «Очерневшему сердцу». На боссе бей A, по неподвижной цели можно держать LB.')
    plan['description'] = (
        key + ' · Лич хаоса. С 54-го меняй молнию на хаос только с «Благослонностью» (44 силы, 62 ловкости). '
        'Группы X → A. С 22-го сближайся через LB. С 31-го ставь RB вблизи босса и бей A. Y оставь для отхода. '
        'Держи ману выше 35%. На картах вложи «Отчаяние» в «Богохульство» вручную. ' + branch
    )
    skills['ChargedSlash']['additional_text'] = (
        'Заряженный разрез · A. Уровень героя → доступный уровень камня\n'
        '1 → 1  14 → 5  26 → 8  31 → 9  41 → 11  46 → 12  52 → 13  58 → 14  64 → 15  66 → 16  72 → 17  78 → 18  84 → 19  90 → 20\n'
        'До «Благослонности» оставь молнию. С мечом начинай с «Власти хаоса» и «Быстрых атак II». '
        'Третьей добавь «Бой вплотную I», с 60-го при наличии пятого ранга замени на II. '
        'С «Сиянием Иш» для шока бей A без стойки.'
    )
    skills['RendingDash']['additional_text'] = (
        'Разрывающий рывок · Y с 14-го, камень 5. Оставляй для отхода или добивания. '
        'Камень 11 доступен с 41-го, 13 с 52-го, 15 с 64-го, 17 с 72-го и 18 с 78-го.'
    )
    skills['Convalescence']['additional_text'] = (
        'Оздоровление · камень 15. Держи на второй панели для восстановления щита. На LB оставь «Пронзание».'
    )
    weakness = skills['ElementalWeakness']
    weakness['additional_text'] = (
        'Уязвимость к стихиям · по желанию перед боссом на второй панели до смены меча. '
        'На 45-м камень 11, с 52-го можно 13. Проверь ограничение уровня цели.'
    )
    skills['TimeOfNeed']['additional_text'] = (
        'Час нужды · камень 10. Для него и двух танцев нужно 90 духа. При 100 добавь к танцам «Ясность ума I». '
        'С 66-го для «Богохульства» с «Отчаянием» и «Часа нужды» без поддержек тоже нужно 90 духа. '
        'Если духа мало, сними дополнительные поддержки. Камень 18 доступен с 78-го.'
    )
    for slot in plan['inventory_slots']:
        if slot['inventory_id'] != 'Weapon1':
            continue
        lines = slot['additional_text'].splitlines()
        for i, line in enumerate(lines):
            if line.startswith('Заряженный разрез · ур.'):
                lines[i] = 'Заряженный разрез · цель к концу этапа ' + line.split('ур. ')[1]
            elif line.startswith('Стихийное оружие II + Быстрые атаки'):
                lines[i] = 'Власть молний + Стихийное оружие II + ' + line.split(' + ')[1]
            elif line.startswith('Власть хаоса +'):
                lines[i] = ('С «Благослонностью» поставь «Власть хаоса», «Быстрые атаки II» и «Бой вплотную I» '
                            '(с 60-го можно II). С 75-го добавь «Свирепость III», с 90-го — «Сияние Иш», если открыты гнёзда.')
        slot['additional_text'] = '\n'.join(lines)
    return plan
