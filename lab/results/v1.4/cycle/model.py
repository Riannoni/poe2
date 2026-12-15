"""Discrete action and delayed hit checks on one target. No random seed or dependencies."""
import csv
import gzip
import json
from collections import Counter
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = {p.name.split('.')[0]: json.loads(gzip.decompress(p.read_bytes()))
        for p in sorted(HERE.glob('*.json.gz'))}
DELAYS = json.loads((HERE/'delays.json').read_text()) if (HERE/'delays.json').exists() else {}
EPS = 1e-8


def simulate(tier, ident, route, horizon, retreat, regen=1.0, custom=None, free_mana=False):
    """retreat is the unavailable tail of each five-second window, in seconds."""
    row = custom if custom is not None else DATA[tier][ident]
    dag = 'strike' in row['boss']
    mapping = horizon == 2
    mode = 'map' if mapping else 'boss'
    panel = row[mode]
    key = 'strike' if dag else 'base'
    main = panel[key]
    repeat = ('finalSpeed' in panel) if custom is not None else tier.endswith(('repeat', 'final'))
    if custom is not None:
        ref = panel
    else:
        source = tier.removesuffix('-repeat') if tier.endswith('-repeat') else 'original'
        source = {'middle':'medium'}.get(source,source)
        if tier == 'manual-final':
            source = 'repeat'
        ref = DATA[source][ident][mode]
    final_speed = (panel.get('finalSpeed') or ref[key]['Speed'])
    if repeat and custom is None and tier == 'manual-final':
        final_speed = DATA['original'][ident]['boss'][key]['Speed']
    manual = tier.startswith('manual') and custom is None
    guard = 'rift' if 'rift' in panel else 'heal'
    full = route.startswith('full')
    both = route != 'native' and route != 'one'
    limit = {'native': 0, 'hands': 0, 'three': 3, 'eclipse3': 3}.get(route, 1)
    shade_cap = panel.get('limit', 3 if custom is not None else 5)
    if route == 'five' or custom is not None and route in ('three', 'eclipse3'):
        limit = shade_cap
    if route in ('locked','fresh','eclipse30','timed'):
        limit = 3
    shades_busy_until = 0.
    contact = 5 - retreat
    mana = low = cap = main['ManaUnreserved']
    recovery = max(EPS, main['ManaRegenRecovery'] * regen)
    reserve = .35 * main['Mana'] if ident in ('MM-07B', 'MM-01B') else 0
    count, amounts = Counter(), Counter()
    casts, shocks, shades, events, blades = [], [], [], [], []
    eclipse = shroud = earth = conduit = curse = 0.
    rescue = 10.
    penalty = t = waited = spent = 0.
    sequence = 0
    previous = None
    loss = 0

    def advance(dt):
        nonlocal t, mana
        mana = min(cap, mana + recovery * dt)
        t += dt

    def queue(action, at, n=1, paired=False):
        if n and at <= horizon + EPS:
            events.append((at, action, n, paired))

    def length(a, fin):
        m = panel[a]
        if a == 'strike' and repeat and fin:
            return 1 / final_speed   # +25% increased speed applies only to first two
        if m.get('Cooldown'):
            return 1 / (m.get('MainHandCastRate') or m.get('CastRate') or m['Speed'])
        return 1 / m['Speed']

    def pick():
        if manual and t >= curse and horizon - t > 2.5 and (route != 'timed' or sequence == 0):
            return ['curse']
        if full and t >= rescue:
            return [guard]
        if dag:
            if route.startswith('eclipse') and not count['eclipse']:
                return ['eclipse']
            if (full or route == 'shroud') and t >= shroud:
                return ['shroud', 'knivesA', 'knivesA', 'strike'] if full else ['shroud', 'strike']
            if full and t >= earth:
                return ['night']
            if route == 'sweep':
                return ['night']
            return ['strike']
        if route in ('full', 'ready1', 'ready3', 'blade', 'miss') and t >= earth:
            return ['sand', 'earthReady'] if route.startswith('ready') else ['earth']
        if route in ('conduit', 'full', 'ready1', 'ready3') and t >= conduit:
            return ['conduit']
        if route in ('spin','bolt') and not count['spin']:
            return ['sand', 'spin']
        return ['base']

    for start in range(0, horizon, 5 if retreat else horizon):
        end = min(start + contact if retreat else horizon, horizon)
        if t < start:
            advance(start - t)
        sequence = 0
        previous = None
        while t < end - EPS:
            actions = pick()
            # Do not begin a setup that would be interrupted by the next movement.
            room = sum(length(a, True) + (0.1 if j or previous and a != previous else 0)
                       for j, a in enumerate(actions))
            if room + t > end + EPS:
                actions = [key]
            for a in actions:
                m = panel[a]
                stealth = a == 'strike' and (previous in ('shroud', 'knivesA') or t < eclipse)
                fin = a == 'strike' and (sequence >= 2 or stealth)
                paired = both and (a == 'conduit' or a == 'strike' and (sequence == 0 or fin))
                switch = .1 if previous and a != previous else 0.
                cost = m['ManaCost']
                wait = 0. if free_mana else max(0., (cost + reserve + EPS - mana) / recovery - switch)
                dt = length(a, fin)
                if switch + wait + dt + t > end + EPS:
                    advance(end - t)
                    break
                advance(switch + wait)
                waited += wait
                penalty += switch
                spent += cost
                mana -= 0 if free_mana else cost
                low = min(mana, low)
                advance(dt)
                previous = a
                count[a] += 1
                if a != 'strike':
                    sequence = 0
                if a == 'curse':
                    delay = DELAYS[tier][ident]['delay']
                    casts.append((t + delay, t + delay + m['Duration']))
                    curse = t + .9 * m['Duration'] - dt
                elif a == guard:
                    rescue = t + max(10, m.get('Cooldown', 0))
                elif a == 'eclipse':
                    eclipse = t + 3.
                elif a == 'strike':
                    if fin:
                        if stealth:
                            if t > eclipse and count['shroud']:
                                shroud = t + panel['shroud']['Cooldown']
                            sequence = 0
                        else:
                            sequence = 3 if repeat and sequence == 2 else 0
                        shades = [x for x in shades if x > t] + [max(t, eclipse) + 6]
                        shades = shades[-shade_cap:]
                        delay = 1 / (panel.get('shadeSpeed') or ref['shade']['Speed'])
                        n = min(len(shades), limit)
                        if route in ('locked','fresh') and t < shades_busy_until:
                            n = 0 if route == 'locked' else 1
                        elif n:
                            shades_busy_until = t + delay
                        if t + delay <= end + EPS:
                            queue('shade', t + delay, n, both)
                        else:
                            loss += n
                    else:
                        sequence += 1
                elif a == 'shroud':
                    shades = (shades + [t + 6])[-shade_cap:]
                elif a == 'night':
                    earth = t + 6.
                elif a in ('earth', 'earthReady'):
                    earth = t + 6
                    if route != 'miss':
                        queue('eruption', t)
                        blades.append((t + panel['zap']['Duration'], 3 if route == 'ready3' else 1))
                elif a == 'conduit':
                    conduit = t + m['Cooldown']
                    shocks.append((t, min(end, t + m['Duration']), 1.))
                elif a == 'spin' and route == 'bolt':
                    queue('projectile', t)
                elif a == 'base':
                    if route == 'herald' and count['base'] <= 2:
                        queue('herald', t)
                    if route != 'native' and not mapping:
                        p = 1 - prod(1 - m.get(h+'ShockChance', 0)/100 for h in ('MainHand', 'OffHand'))
                        shocks.append((t, t + m.get('ShockDuration',0), max(0., min(1., p))))
                    for expiry, n in blades:
                        stop = min(expiry, t + panel['zap']['DurationSecondary'], end)
                        for j in range(1, int((stop - t + EPS) / .8) + 1):
                            queue('zap', t + j * .8, n)
                    blades.clear()
                queue(a, t, paired=paired)
        if retreat:
            blades.clear()

    def hit(m, paired):
        if paired and not m.get("dual") and "OffHandAverageDamage" in m:
            return m['MainHandAverageDamage'] + m['OffHandAverageDamage']
        if m.get('dual'):
            return m['TotalDPS'] / m['Speed']
        return m['AverageDamage']

    for when, skill, n, paired in events:
        m = panel[skill]
        if manual and skill != 'curse' and not any(l <= when < r for l, r in casts):
            m = ref[skill]
        damage = hit(m, paired)
        if route == 'eclipse30' and skill == 'strike' and when <= eclipse:
            # Sensitivity only, base 30 darkness on direct hits before any tree or gear bonuses.
            damage *= 1 + .02 * 30
        if shocks and damage:
            p = 1 - prod(1 - p for l, r, p in shocks if l < when < r)
            damage += p * (hit(row['shock'][skill], paired) - damage)
        amounts[skill] += damage * n
        if skill in ('shade','zap'):
            count[skill] += n
    total = sum(amounts.values())
    assert low >= reserve - EPS or custom is not None
    return dict(tier=tier, build=ident, route=route, seconds=horizon,
                movePct=20*retreat, regenPct=int(regen*100), dps=round(total/horizon, 1),
                damage=round(total), main=round(amounts[key]), shade=round(amounts['shade']),
                lightning=round(amounts['zap']), other=round(total-amounts[key]-amounts['shade']-amounts['zap']),
                lateShade=loss, manaCost=spent, minMana=round(low, 1), wait=round(waited, 3),
                switches=round(penalty, 2), events=' '.join(k+'='+str(n) for k,n in sorted(count.items()) if n))


def scenarios():
    for tier, builds in DATA.items():
        for ident, data in builds.items():
            dag = 'strike' in data['boss']
            if tier in ('medium', 'original'):
                for route in (['native', 'hands', 'sweep', 'three'] if dag else ['native', 'spin','bolt','herald']):
                    yield simulate(tier, ident, route, 2, 0)
            routes = (['native','hands','one','pair','three','five','locked','fresh','eclipse1','eclipse3','eclipse30','full','shroud']
                      if dag else ['native','self','conduit','blade','miss','full','ready1','ready3'])
            if tier not in ('medium','original') and not tier.endswith('-final'):
                routes = ['native','hands','pair','three','five','locked','fresh']
            if tier.startswith('manual'):
                routes += ['timed']
            for retreat in (0, 1, 2):
                for horizon in (5, 15, 30, 60):
                    for route in routes:
                        yield simulate(tier, ident, route, horizon, retreat)
            yield simulate(tier, ident, 'pair' if dag else 'self', 60, 0, .5)


def export(rows, filename):
    with (HERE / filename).open('w', encoding='utf-8', newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


if __name__ == '__main__':
    rows = list(scenarios())
    export(rows, 'scenarios.csv')
    summary = {}
    for r in rows:
        if r['seconds'] == 30 and r['movePct'] == 20:
            k = (r['tier'],r['build'])
            summary.setdefault(k, {})[r['route']] = r['dps']
    for k, s in sorted(summary.items()):
        print(*k, ' '.join(f'{a} {b:,.0f}' for a,b in s.items()))
