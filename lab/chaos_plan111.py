"""Rebuild plan 06 and the step data. Set P to PoB2 0.26.0 src."""
import gzip
import json
import os
import re
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = Path(os.environ["P"])
routes = root / "builds/witch"
page = routes / "index.html"
html = page.read_text()
before, tail = html.split("const data=", 1)
plans, end = json.JSONDecoder().raw_decode(tail)
release = root / "lab/results/v1.12"
order = json.loads((release/"path/normal.json").read_text())
late = json.loads((release/"path/delayed.json").read_text())
extra = json.loads((release/"tree/extension.json").read_text())["safe"]
assert len(order["ordinary"]) == 110 and len(extra) == 13
assert set(late["ordinary"]) == set(order["ordinary"]) and late["attributes"] == order["attributes"]
order["ordinary"].extend(n["id"] for n in extra)
raw = (src / "TreeData/1_0/tree.lua").read_text()
groups = {int(i): body for i, body in re.findall(
    r"^\t\t\[(\d+)\]=\{\n(.*?)^\t\t\}[,]?\s*$", raw, re.S | re.M) if "skill="+i in body}
edges = defaultdict(set)
for i, body in groups.items():
    for t in re.findall(r"^\t{5}id=(\d+),?$", body, re.M):
        if int(t) in groups:
            edges[i].add(int(t))
            edges[int(t)].add(i)

def pack(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))

def active(item, level):
    low, high = item.get("level_interval", [1, 100])
    return low <= level <= high

def gem(code, text, low, high=100, singular=False):
    return dict(id="Metadata/Items/"+("Gem/" if singular else "Gems/")+code,
                additional_text=text, level_interval=[low, high])

# 06 was derived from the 1.9 storm plan, before 01 acquired its own Skewer timings.
plan = json.loads(gzip.decompress((root / "lab/results/v1.13/01-before.build.gz").read_bytes()))
base = plans["swords"]
plan.update(name="06 · Мечи · Лич хаоса",
            link="https://github.com/Riannoni/poe2/blob/main/docs/CHAOS-v1.12.md",
            description="Ведьма → Лич. Шаги 1–123 по наличию очков, В1–В8 отдельно. Первые 21 обычное очко как у 01. До уникального меча играй молнией. С 54-го при наличии Benevolence (44 силы, 62 ловкости) переходи на хаос. Без него оставь старые поддержки. На картах вручную собери Богохульство + Отчаяние. Для взрывов вместо В7–В8 возьми путь к Разрыву души. Сохраняй больше 35% маны. Подробности и модель PoB по ссылке.")
entry = dict(name=plan["name"], file="MM-08B.build", ascName="Лич", className="ведьмы",
             steps=[], asc=base["asc"])
assert order["ascendancy"] == [x["id"] for x in entry["asc"]]
names = {s["id"]: s["name"] for s in base["steps"]}
names.update(dict.fromkeys([55909, 26885, 59775, 20782, 858, 58387, 52454, 46604,
                            12367, 36358, 19112], "Урон хаосом"))
names.update({42857:"Урон от атак", 10364:"Урон от атак", 64046:"Энтропия",
              2138:"Впасть в безумие", 3492:"Пустота"})
names.update({n["id"]: n["name"] for n in extra})
steps = entry["steps"]
asc = plan["passives"][-8:]
plan["passives"] = []
seen = {54447: 0}
for idx, node in enumerate(order["ordinary"], 1):
    assert node not in seen
    prev = max(seen[n] for n in edges[node] if n in seen)
    title = order["attributes"].get(str(node), names.get(node))
    assert title and (title in ("Интеллект", "Сила", "Ловкость")) == ('name="Attribute"' in groups[node])
    sid = re.search('stringId="([^"]+)"', groups[node])[1]
    steps.append({"id": node, "n": idx, "name": title, "from": prev})
    text = f"Шаг {idx} · {title}"
    if prev and prev != idx-1:
        text += f'\nВетка от шага {prev} · {steps[prev-1]["name"]}'
    if node == 22613:
        text += "\nИзумруд на урон и скорость атак или сапфир на щит и хаос."
    plan["passives"].append(dict(id=sid, weapon_set=0, additional_text=text))
    seen[node] = idx
plan["passives"].extend(asc)
assert steps[:21] == base["steps"][:21] and steps[21]["id"] != base["steps"][21]["id"]
assert len(set(s["id"] for s in plan["passives"])) == len(plan["passives"]) == 131

attack, sand, earth, dash, wind, ghost, need, heal, blade, herald = plan["skills"]
attack["additional_text"] += "\nС 54-го только с Benevolence. Без него оставь Власть молний, Стихийное оружие II и Быстрые атаки II. Меняй поддержки по наличию гнёзд."
early = []
for support in attack["support_skills"]:
    low, high = support.get("level_interval", [1, 100])
    if low < 54:
        support["level_interval"] = [low, min(high, 53)]
        early.append(support)
attack["support_skills"] = early + [
    gem("SupportGemChaosInfusion", "Власть хаоса · с уникальным мечом", 54),
    gem("SupportGemMartialTempoTwo", "Быстрые атаки II", 54),
    gem("SupportGemCloseCombat", "Бой вплотную I", 54, 59),
    gem("SupportGemCloseCombatTwo", "Бой вплотную II · когда доступен ранг 5", 60),
    gem("SupportGemRageThree", "Свирепость III · четвёртое гнездо", 75),
    gem("SupportGemEshsRadiance", "Сияние Иш · пятое гнездо, для шока бей обычной атакой", 90, singular=True)]
plan["skills"].remove(herald)
weakness = gem("SkillGemElementalWeakness", "Уязвимость к стихиям · по желанию перед боссом до смены меча. На 45-м ур. 11, на 53-м ур. 13. Проверь предел уровня цели.", 45, 53, True)
weakness["support_skills"] = [gem("SupportGemInspiration", "Эффективность I", 45, 53)]
plan["skills"].append(weakness)
need["support_skills"][0]["level_interval"][1] = 89
need["additional_text"] += "\nСними Ясность ума II перед Возвышенным проклятием, если не хватает духа."
blade["additional_text"] += "\nДополнительное умение. После перехода шок на основной атаке обеспечивает Сияние Иш."
plan["inventory_slots"] = [q for q in plan["inventory_slots"] if q["level_interval"][0] < 90]
for slot in plan["inventory_slots"]:
    low, high = slot["level_interval"]
    if high == 89:
        slot["level_interval"][1] = 100
    if low < 54:
        continue
    if slot["inventory_id"] == "Weapon1":
        lines = slot["additional_text"].splitlines()
        lines[2] = "Власть хаоса + Быстрые атаки II + Бой вплотную I → II. С четвёртым гнездом добавь Свирепость III, с пятым Сияние Иш."
        slot["additional_text"] = "\n".join(lines)
    elif slot["inventory_id"] == "Offhand1":
        slot["additional_text"] = "Благослонность (Benevolence) · Меч командира\nУровень 54, 44 силы и 62 ловкости. Даёт Воплощение хаоса и Прорыв сквозь реальность. Пока его нет, оставь второй редкий меч и молнию."
    elif slot["inventory_id"] == "BodyArmour1" and low >= 76:
        slot["additional_text"] += "\nСобери вручную Богохульство + Отчаяние 18/0. С 144 духа и подходящими характеристиками цель — 20/20 у обоих и у Заряженного разреза. Убери Ясность ума II, добавь Возвышенное проклятие."
    if high == 89:
        advice = {
            "Weapon1": "Качество 20%. Руна охоты Фаррул для редких врагов и боссов.",
            "Offhand1": "Сравни в первую очередь добавленный урон хаосом. Руна агонии Фенумы.",
            "Helm1": "Качество 20%. Идол Эгрина. Цель для свободного префикса — +67 к щиту.",
            "Gloves1": "Качество 20%. Идол Сирриуса. Цель — добавленный урон молнией к атакам.",
            "Boots1": "Качество 20%. Безупречная руна железа. Цель — +54 к щиту.",
            "BodyArmour1": "Качество 20%. Две Безупречные руны железа.",
            "Amulet1": "Мастер на все руки. Дальше 47% увеличения максимума щита. На +3 к ближнему бою переходи, только если хватает маны.",
            "Ring1": "Если есть место, ищи добавленный урон от молнии к атакам.",
            "Ring2": "Если есть место, ищи добавленный урон от молнии к атакам.",
        }
        note = advice.get(slot["inventory_id"])
        if note:
            slot["additional_text"] += "\n" + note
game_ids = set(re.findall(r'gameId = "([^"]+)"', (src / "Data/Gems.lua").read_text()))
for skill in plan["skills"]:
    for gem_info in [skill, *skill.get("support_skills", [])]:
        assert gem_info["id"] in game_ids, gem_info
for lvl in range(1, 101):
    live = [s for s in plan["skills"] if active(s, lvl)]
    assert attack in live and len(live) <= 9
    for skill in live:
        links = [s["id"] for s in skill.get("support_skills", []) if active(s, lvl)]
        assert len(links) == len(set(links)) <= 5
    slots = [(q["inventory_id"], q["slot_x"]) for q in plan["inventory_slots"] if active(q, lvl)]
    assert len(set(slots)) == len(slots) > 0
entry["late"] = []
seen = {54447: 0}
for idx, node in enumerate(late["ordinary"] + [n["id"] for n in extra], 1):
    prev = max(seen[n] for n in edges[node] if n in seen)
    row = next(s for s in steps if s["id"] == node)
    entry["late"].append({**row, "from": prev, "n": idx})
    seen[node] = idx
assert entry["late"][:27] == steps[:27] and entry["late"][27] != steps[27]
plans["chaos"] = entry
(routes / entry["file"]).write_text(pack(plan))
page.write_text(before + "const data=" + pack(plans) + tail[end:])
print("06 ready", len(pack(plan).encode()), "bytes")
