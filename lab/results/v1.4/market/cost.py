"""Цена набора камней простых комплектов по сохранённой выборке обмена."""
from collections import Counter
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "gems.json").read_text(encoding="utf-8"))
PRICES = DATA["rates"]
SPIRIT = {"Time of Need", "Jagged Edge", "Convalescence", "Herald of Thunder", "Grim Bargain"}
BUILTIN = {"Dagger Stab", "Sword Slash", "Parry", "Temporal Rift"}


def estimate(path):
    tree = ET.parse(path)
    active = tree.find('Skills').get('activeSkillSet')
    selected = tree.find(f'Skills/SkillSet[@id="{active}"]')
    if selected is None:
        raise ValueError(f"{path.name}: отсутствует активный набор")
    groups = {}
    for skill in selected.findall('Skill'):
        if skill.get('enabled') != 'true':
            continue
        gems = [g for g in skill.findall('Gem') if g.get('enabled') == 'true']
        name = gems[0].get('nameSpec')
        level = int(gems[0].get('level'))
        if name in BUILTIN:
            assert len(gems) == 1
            continue
        assert name in DATA['costBySkill'][path.name[:6]], name
        assert name not in groups
        origin = 'uncut-' + ('spirit' if name in SPIRIT else 'skill') + '-gem-' + str(level)
        counts = Counter({origin: 1})
        for support in gems[1:]:
            label = support.get('nameSpec')
            if label == "Rakiata's Flow":
                counts['rakiatas-flow'] += 1
            else:
                counts['uncut-support-gem-' + str(DATA['supportRank'][label])] += 1
        if len(gems) > 3:
            counts[{4:'lesser', 5:'greater', 6:'perfect'}[len(gems)] + '-jewellers-orb'] += 1
        value = sum(PRICES[k] * n for k, n in counts.items())
        groups[name] = {'level':level, 'input':dict(counts), 'ex':round(value, 4)}
    return groups


if __name__ == "__main__":
    for path in sorted((ROOT.parent / 'gear').rglob("MM-*-90.xml")):
        modes = { 'gear':'основа', 'entry':'старт', 'cheap':'простая пара', 'upgrade':'уровни', 'rakiata':'Поток Ракиаты' }
        mode = path.parent.name
        if mode not in modes:
            continue
        groups = estimate(path)
        if mode == "cheap":
            assert DATA['costBySkill'][path.name[:6]] == groups
        total = sum(v['ex'] for v in groups.values())
        print(f"{path.name[:6]} · {modes[mode]} · {total:.2f} В")
