"""Jewel rows in the planner's socket order. Chapter indices start at zero."""


def gems(code, chapter):
    """Return one [name, image stem, hint] row per tree socket at the end of the stage."""
    code = {'01J': '01', '06R': '06', '06RJ': '06'}.get(code, code)
    if code not in ('01', '06', '07') or not 2 <= chapter <= 8:
        return []
    if chapter == 8:
        # The four emeralds occupy Sinister sockets inside Voices.
        # They do not consume additional tree points.
        voices = ['Голоса', 'ItemVoices',
                  'Вставь 4 изумруда. На каждом ищи 12% урона атак, 18% урона ударами по редким и уникальным целям, 4% скорости атак и 18% увеличения бонуса критического урона.']
        other = 'Громоотвод' if code == '01' else 'Чистый хаос'
        mega = ['Мания величия', 'ItemMegalomaniac',
                f'«Острый клинок» и «{other}» на одном самоцвете. Оба узла даются без затрат очков.']
        if code == '07':
            mega[2] += ' Если встретишь третьим «Сокрушительный приговор», в модели удар X вырастет с 77 175 до 83 748. В основной расчёт этот бонус не заложен.'
            last = ['Призма убеждений', 'ItemPrismOfBelief',
                    '+3 к уровню «Потрошения». После установки проверь расход маны на серию.']
        else:
            gain = ('15% урона в виде дополнительного урона молнией, 8% скорости умений'
                    if code == '01' else
                    '13% урона в виде дополнительного урона хаосом, 60% увеличения щита от нагрудника')
            last = ['Сердце Колодца', 'ItemHeartOfTheWell',
                    gain + ', 12% увеличения бонуса критического урона и 3% скорости атак.']
        return [voices, mega, last]

    # The first socket is available during act III and the second by the end of act IV.
    early = chapter <= 3
    first = ('Ищи 8–12% урона от атак и 2–4% скорости атак. Пока камня нет, отложи гнездо.'
             if early else
             'Цель на каждом изумруде — 10% урона от атак, 3% скорости атак и 15% увеличения бонуса критического урона.')
    rows = [['Изумруд', 'ItemEmerald', first]]
    if chapter == 2:
        return rows
    if early:
        second = ('Возьми ещё один на урон и скорость атак. Если камня нет, сначала повысь скорость умений молнии.'
                  if code == '01' else
                  'Ищи урон и скорость атак. Если щит часто пробивают, временно поставь сапфир на максимум щита.')
    elif code == '01' and chapter == 7:
        second = 'Для боссов вместо одного изумруда можно взять «Манию величия» с «Острым клинком» и «Громоотводом».'
    else:
        second = 'Для боссов ищи четвёртое свойство — 12–18% увеличения урона ударами по редким и уникальным целям.'
    return rows + [['Изумруд', 'ItemEmerald', second]]
