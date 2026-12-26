"""Skills for the two-sword Lich. Share sockets between the guide and the native plan."""
from xml.etree import ElementTree as ET

from lich_loadout import NAMES

TITLES = {
    **NAMES, 'Rending Dash': 'Разрывающий рывок', 'Elemental Conflux': 'Слияние стихий',
    'Elemental Armament II': 'Стихийное оружие II', 'Rageforged II': 'Разъярение II',
    'Clarity I': 'Ясность ума I', 'Elemental Focus': 'Концентрация стихий',
    'Elemental Weakness': 'Уязвимость к стихиям', 'Lightning Mastery': 'Мастерство молнии',
    'Cold Mastery': 'Мастерство холода', "Uhtred's Omen": 'Знамение Утреда',
}
KEYS = {'Engage': 'A', 'Eviscerate': 'X', 'Rending Dash': 'Y', 'Blade Conduit': 'L2', 'Shock and Awe': 'R2'}
SPIRIT = '168 / 169'
SPIRIT_ORDER = (
    'На I и II включи «Богохульство» (50), «Час нужды» (27), «Слияние стихий» с «Ясностью ума I» (64) '
    'и «Вестник грома» (27). Занято 168 из 169 духа. После смены оружия проверь все четыре значка. '
    'Если духа не хватает, временно отключи вестника. Без него нужно 141.'
)
CLEAR = (
    'На II оставь только A. Попади двумя «Зелёными бивнями», дождись зарядов ярости и один раз нажми X. '
    'Проверь, что X вернул пару I. Дай серии закончиться. При 50 Славы нажми R2 между сериями. '
    'Для отхода оставь Y. Все четыре постоянных умения включи на I и II.'
)
BOSS = (
    'Подойди вплотную, чтобы босс попал под проклятие. По желанию поставь L2 у его ног, затем повторяй A → X. '
    'На одиночном боссе без прислужников заряды вестника не пополняются. На A → X оставь 289 маны с камнем X уровня 18, 305 с уровнем 19 и 322 с уровнем 20.'
)
TIPS = {
    'Engage': 'Только II. Попадание двумя бивнями даёт три заряда ярости. Расход 52 маны. При промахе подойди ближе и повтори A. Во время X дождись конца серии.',
    'Eviscerate': 'Только I. Сними отметку II. Два меча по +4, амулет +3 и перчатки +2 дают суммарно +13. На 84-м подними камень до 19 (итог 32), на 90-м до 20 (итог 33). Пока нет нужного камня, оставь 18/20. При нехватке маны временно замени «Разъярение II» на «Эффективность II».',
    'Rending Dash': 'Только I. Рывок на Y стоит 115 маны и перезаряжается за 2,67 с. При 20% качества ширина удара растёт с 1,2 до 1,6 м. Если добил врага и получил заряды ярости, сразу жми X.',
    'Blade Conduit': 'Только I. Умение создаёт заряженную землю вокруг тебя. Подойди к боссу, нажми L2 один раз и начни серию. Расход 72 маны. «Астральная проекция» не нужна.',
    'Shock and Awe': 'Только I. При 50 Славы нажми R2 между сериями. Усиление длится 17,56 с и стоит 48 маны. Последние две поддержки усиливают заряженные разряды примерно на 51%. Сами разряды не накладывают шок.',
    'Blasphemy': 'Обе пары. Вручную вложи «Уязвимость к стихиям» 18/20 вместо «Отчаяния». Две поддержки увеличивают радиус ауры с 4,1 до 5 м и поднимают проклятие до 19-го уровня для всех трёх стихий.',
    'Time of Need': 'Обе пары. Для 15-го уровня нужно 88 силы. Оставь третье гнездо пустым. «Знамение Утреда» даёт +2 уровня, только если рядом ровно одна другая поддержка. На 17-м уровне благословение раз в 6 с восстанавливает 483 здоровья и снимает проклятия и стихийные состояния.',
    'Elemental Conflux': 'Обе пары. Выточи до 20% качества. «Мастерство молнии» повышает уровень всего умения до 19. Другие мастерства с ним не складываются. Каждые 8 с стихия выбирается случайно и может повториться. Продолжай атаковать в любой фазе.',
    'Herald of Thunder': 'Обе пары. Оставь уровень 13 при 102 ловкости. Для 14 нужно 103. Убей атакой цель под шоком, затем продолжай бить для разрядов. Поставь отдельную копию «Концентрации стихий». «Потрошение» на X должно накладывать шок.',
}


def skills(profile):
    """Read the exact active gem groups from the final PoB profile."""
    groups = {g[0].get('nameSpec'): g for g in ET.parse(profile).findall('Skills/SkillSet/Skill')
              if not g.get('source') and g.get('enabled') != 'false'}
    assert groups.keys() == TIPS.keys(), groups.keys() ^ TIPS.keys()
    cards, plan = [], []
    for name, hint in TIPS.items():
        group = groups[name]
        sets = (group.get('set1'), group.get('set2'))
        assert sets == ('false' if name == 'Engage' else 'true',
                        'false' if name in KEYS and name != 'Engage' else 'true'), (name, sets)
        gem, *links = [g for g in group.findall('Gem') if g.get('enabled') != 'false']
        title, key = TITLES[name], KEYS.get(name, '')
        tip = f"Камень {gem.get('level')}/{gem.get('quality')}. {hint}"
        supports = [TITLES[g.get('nameSpec')] for g in links]
        cards.append(dict(name=title, key=key, id=gem.get('gemId').split('/')[-1], tip=tip, supports=supports))
        if name == 'Time of Need':
            cards[-1]['socketNote'] = 'Третье гнездо оставь пустым, иначе пропадут +2 уровня от Утреда.'
        if name == 'Blasphemy':
            # BuildPlanner lists the curse separately. The player inserts it into the meta gem.
            gem, *links = links
            assert gem.get('nameSpec') == 'Elemental Weakness'
            title = supports[0]
            tip = 'Вручную вложи в «Богохульство» вместо «Отчаяния» вместе с обеими поддержками. Оба камня умений 18/20. Включи на I и II.'
        plan.append(dict(id=gem.get('gemId'), additional_text=' · '.join(filter(None, [title, key, tip])),
                         support_skills=[dict(id=g.get('gemId'), additional_text=TITLES[g.get('nameSpec')]) for g in links]))
    return cards, plan
