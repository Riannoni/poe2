"""Join the native 1.3 additions to the original 1.2 planner, before RU localization."""
import base64
from copy import deepcopy
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import xml.etree.ElementTree as ET
import zlib

RESULTS = Path(__file__).resolve().parent / "results/v1.3"
SLOTS = {
    "Amulet": "Амулет", "Belt": "Пояс", "Body Armour": "Нагрудник",
    "Boots": "Сапоги", "Gloves": "Перчатки", "Helmet": "Шлем",
    "Ring 1": "Кольцо 1", "Ring 2": "Кольцо 2", "Weapon 1": "Оружие · правая рука",
    "Weapon 2": "Оружие · левая рука", "Flask 1": "Флакон жизни",
    "Flask 2": "Флакон маны", **{f"Charm {i}": f"Оберег {i}" for i in range(1, 4)},
}


def _num(value, digits=1):
    return f"{value:.{digits}f}".replace(".", ",")


def _gain(ratio):
    return "+" + _num(100 * (ratio - 1)) + "%"


def _original_actions(build, variant):
    # Exclude persistent effects, the implicit basic attack, and the spare dash on MM-03B.
    enabled = {s["name"].split(" · ")[0].split(" / ")[-1] for s in variant["skills"] if s["enabled"]}
    if "Shadow Assault" in enabled:
        order = ["Blade of Night", "Shroud", "Ethereal Knives", "Shadow Assault", "Eclipse",
                 "Convalescence", "Temporal Rift"]
    else:
        order = ["Charged Slash", "Earthrend", "Sand Scour", "Blade Conduit", "Convalescence",
                 "Temporal Rift" if build["id"] == "MM-03B" else "Rending Dash", "Shock and Awe"]
    actions = [name for name in order if name in enabled]
    assert len(actions) in (6, 7)
    variant.update(buttons=len(actions), actions=actions)
    if variant["id"] == "aura100":
        base = next(p for p in build["variants"] if p["id"] == "ideal100")
        variant.update(
            mode="aura", baseProfile="ideal100", steadyDps=variant["dps"],
            tradeoff=(
                f"«Богохульство» накладывает «Отчаяние» без отдельной кнопки. "
                f"В радиусе ауры урон основной атаки растёт на {_gain(variant['dps'] / base['dps'])[1:]}. "
                f"На нагруднике +61 к Духу заменяет +250 к здоровью. "
                f"Итого −{base['life']-variant['life']} здоровья и −{base['es']-variant['es']} щита."
            ),
        )


def _items(profile, base, xml, spec):
    # The native overlay omits both flasks and all three charms. Read the actual
    # selected XML slots so inactive copies left in the inventory cannot leak in.
    raw = {i.get("id"): i.text.strip() for i in xml.findall("Items/Item")}
    selected = xml.find("Items").get("activeItemSet")
    equipped = {s.get("name"): raw[s.get("itemId")]
                for s in xml.findall(f"Items/ItemSet[@id='{selected}']/Slot")
                if s.get("itemId") in raw}
    equipped.update({"Jewel " + s.get("nodeId"): raw[s.get("itemId")]
                     for s in spec.findall("Sockets/Socket") if s.get("itemId") in raw})
    by_slot = {x["slot"]: x for x in profile["items"]}
    result = {x["slot"]: deepcopy(x) for x in base["items"]}
    assert len(equipped) == len(result) == len(by_slot) + 5
    for slot, item in equipped.items():
        dest = result[SLOTS.get(slot, slot)]
        if slot in by_slot:
            assert item == by_slot[slot]["raw"]
            dest.update(name=by_slot[slot]["base"], raw=item)
        else:
            assert dest["raw"] == item
    return list(result.values())


def _gem(g):
    text = f"{g['name']} · ур. {g['level']}"
    if g["corruptLevel"]:
        text += f" (+{g['corruptLevel']} от осквернения)"
    if g["quality"]:
        text += f" · кач. {g['quality']}%"
    return text


def _skills(profile, xml):
    selected = xml.find("Skills").get("activeSkillSet")
    groups = xml.findall(f"Skills/SkillSet[@id='{selected}']/Skill")
    assert len(groups) == len(profile["skills"])
    result = []
    for group, encoded in zip(profile["skills"], groups):
        gems = group["gems"]
        assert group["enabled"] == (encoded.get("enabled") == "true")
        assert [(g["name"], g["level"], g["quality"]) for g in gems] == [
            (g.get("nameSpec"), int(g.get("level")), int(g.get("quality"))) for g in encoded]
        result.append(dict(
            name=_gem(gems[0]), enabled=group["enabled"] and gems[0]["enabled"],
            supports=[_gem(g) if g["name"] == "Despair" else g["name"] for g in gems[1:] if g["enabled"]],
        ))
    return result


def _tradeoff(p, base, stats):
    if p["automation"]["mode"] == "manual":
        c = p["curse"]["metrics"]
        period = p["manualRefreshPeriod"]
        fraction = c["Time"] / period
        assert isclose(fraction, p["manualCastFraction"])
        assert isclose(p["damageRatio"] * (1 - fraction), p["manualSteadyComponentRatio"])
        result = (
            f"«Отчаяние» вручную даёт {_gain(p['damageRatio'])} к урону основной атаки. "
            f"С учётом времени на чары остаётся {_gain(p['manualSteadyComponentRatio'])}. "
            f"Нужна ещё одна кнопка и {c['ManaCost']} маны раз в {_num(period, 2)} с. "
            f"Произнесение занимает {_num(c['Time'], 2)} с, задержка проклятия ещё {_num(c['CurseDelay'], 2)} с."
        )
    else:
        result = (
            f"«Богохульство» накладывает «Отчаяние» без отдельной кнопки. "
            f"Пока цель в радиусе ауры, основная атака получает {_gain(p['damageRatio'])} к урону. "
            f"На нагруднике +{stats['Spirit'] - base['spirit']['total']} к Духу заменяет "
            f"{p['bodyPrefix']['removed'].split()[0]} к здоровью. "
            f"Итого −{base['life'] - stats['Life']} здоровья и "
            f"−{base['physMaxHit'] - stats['PhysicalMaximumHitTaken']} к пределу физического удара."
        )
    if p["changes"]:
        result += " Убрана «Зазубренная кромка». Потеря её прокола в приросте не учтена."
    return result


def _make(p, base):
    path = RESULTS / "profiles" / f"{p['buildId']}-{p['newProfileId']}.xml"
    proof = p["nativeProof"]
    assert path.name == Path(p["xmlPath"]).name
    assert proof["status"] == "pass" and not proof["failed"] and not proof["warnings"]
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == proof["sha256"]
    assert zlib.decompress(base64.urlsafe_b64decode(p["code"] + "===")) == raw
    xml = ET.fromstring(raw)
    assert int(xml.find("Build").get("level")) == base["level"]
    # Preserve the annotated 1.2 edges after verifying the complete allocation.
    spec = xml.findall("Tree/Spec")[int(xml.find("Tree").get("activeSpec")) - 1]
    assert {int(i) for i in spec.get("nodes").split(",")} == {n["id"] for n in p["tree"]}
    assert [{**n, "ascendancy": bool(n.get("ascendancy"))} for n in p["tree"]] == base["tree"]["nodes"]
    m = p["metrics"]
    assert isclose(m["CombinedDPS"] / base["dps"], p["damageRatio"])
    assert p["resourceStress"]["valid"] and p["curse"]["compatible"]
    mode = p["automation"]["mode"]
    actions = list(p["resourceStress"]["boundActions"])
    if mode == "manual":
        actions.append("Despair")
    assert len(actions) == p["automation"]["mainPanelButtons"]
    steady = base["dps"] * p["manualSteadyComponentRatio"] if mode == "manual" else m["CombinedDPS"]
    variant = deepcopy(base)
    variant.update(
        id=p["newProfileId"], label=f"{base['level']} · {p['label']}",
        actions=actions, buttons=len(actions), mode=mode, baseProfile=p["baseProfile"],
        recommendedForStage=p["recommendedForStage"], tradeoff=_tradeoff(p, base, m),
        dps=m["CombinedDPS"], steadyDps=steady, mainSkill=m["effect"],
        es=m["EnergyShield"], life=m["Life"], mana=m["Mana"], netMana=p["netAfterUtility"],
        manaScope="Все назначенные умения без похищения маны и флаконов",
        physMaxHit=m["PhysicalMaximumHitTaken"],
        eleMaxHit=min(m[e + "MaximumHitTaken"] for e in ("Fire", "Cold", "Lightning")),
        hitChance=m["HitChance"],
        resists={e.lower(): m[e + "Resist"] for e in ("Fire", "Cold", "Lightning", "Chaos")},
        spirit={"total": m["Spirit"], "unreserved": m["SpiritUnreserved"]},
        items=_items(p, base, xml, spec), skills=_skills(p, xml),
        code=p["code"], download="downloads/" + path.name,
        notes=base["notes"] + " Урон основной атаки рассчитан при действующем проклятии. "
              "Время первого наложения и суммарный урон всех теней в сравнении не моделируются.",
        conditions=[dict(name="Без замены, базовый комплект", dps=base["dps"]),
                    dict(name=("С учётом времени на чары" if mode == "manual" else "В радиусе ауры"),
                         dps=steady)],
    )
    return variant


def merge(data):
    """Populate the planner in memory. Running again on the same input is safe."""
    additions = json.loads((RESULTS / "website-overlay.json").read_text(encoding="utf-8"))["additions"]
    assert len(additions) == 7
    for build in data["builds"]:
        extras = [p for p in additions if p["buildId"] == build["id"]]
        ids = {p["newProfileId"] for p in extras}
        variants = {v["id"]: v for v in build["variants"] if v["id"] not in ids}
        for v in variants.values():
            _original_actions(build, v)
        for p in extras:
            variants[p["newProfileId"]] = _make(p, variants[p["baseProfile"]])
        build["variants"] = list(variants.values())
        build["buttons"]["max"] = max(v["buttons"] for v in variants.values())
    assert sum(len(b["variants"]) for b in data["builds"]) == 30
    return data
