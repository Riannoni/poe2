"""Direct-hit CoC sensitivity, no extra hits or energy from shades.

Read checked native fixtures. Model one equally spaced stream of the strikes
PoB uses, independent crits, no energy at t=0, mean energy / critical event,
no overshoot carried between activations, reapplication refreshes duration.
The target stays within the curse area until activation. This does not model
actual combo timings, boss phases, movement, damage rolls or the full cycle.
"""
from pathlib import Path
from math import ceil, isclose
import json

root = Path(__file__).parent

def read(path):
    return json.loads((root / path).read_bytes())

def evaluate():
    snapshot = read("coc-despair-v13.json")["results"][0]
    direct = read("coc-source-control.json")["directOnly"]
    metrics = read("coc-fresh-audit-v13.json")["results"][0]["metrics"]
    assert direct["source"].endswith(": Shadow Assault")
    assert metrics["DpsMultiplier"] == 1
    assert metrics["HitChance"] == 100
    rate = metrics["Speed"]
    crit = metrics["CritChance"] / 100
    energy = direct["EnergyPerSecond"] / (rate * crit)
    needed = ceil(direct["MaxEnergy"] / energy - 1e-9)
    assert isclose(rate * crit / needed, direct["SkillTriggerRate"])
    delay = snapshot["curse"]["metrics"]["CurseDelay"]
    duration = direct["Duration"]
    baseline = snapshot["before"]["TotalDPS"]
    aura = snapshot["existingAura"]["TotalDPS"]
    active = snapshot["after"]["TotalDPS"]
    assert active > aura > baseline
    target = (aura - baseline) / (active - baseline)
    result = dict(rate=rate, crit=crit, averageEnergyPerCriticalHit=energy,
                  needed=needed, delay=delay, duration=duration,
                  expectedFirstApplication=1 / direct["SkillTriggerRate"] + delay,
                  uptimeToMatchAlwaysActiveAura=target, windows=[])
    # Probability mass over (crits since last trigger, time index of trigger).
    # At time i/rate + delay a trigger at i/rate will take effect. For each
    # state, integrate buff time up to the next such boundary or expiration.
    states = {(0, 0): 1.0}
    times = (5, 10, 15, 20, 30, 60)
    covered = dict.fromkeys(times, 0)
    for i in range(1, ceil(max(times) * rate) + 1):
        next_states = {}
        for (n, last), prob in states.items():
            for event, chance in ((0, 1 - crit), (1, crit)):
                key = (n + event, last) if n + event < needed else (0, i)
                next_states[key] = next_states.get(key, 0) + prob * chance
        assert isclose(sum(next_states.values()), 1)
        states = next_states
        start = i / rate + delay
        for (_, last), prob in states.items():
            if not last:
                continue
            end = min(start + 1 / rate, last / rate + delay + duration)
            for t in times:
                covered[t] += prob * max(0, min(t, end) - start)
    for t, seconds in covered.items():
        fraction = seconds / t
        assert 0 <= fraction <= 1
        result["windows"].append(dict(seconds=t, expectedCoverage=fraction,
                                      componentRatioVsAura=(baseline + (active - baseline) * fraction) / aura))
    return result

if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))

