"""Cross-check release 1.11 against measured outputs and the five existing plans."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent / "results/v1.11"
ORIGINALS = {
    "MM-01B": "70705b96d350e17da7d5b03adeb413443687dce3784200f904eb6db7fc9dda03",
    "MM-02A": "d8a16928b45b8aa94a0c77d4c0a55d7d76609d0223f445e3fea741fdf4ffc27e",
    "MM-03B": "98c61eeb9fdfa5614e48a558a154215ee617ef657d792848f9e6124319d4a04d",
    "MM-06B": "34c617b4ccfe7ac7ce440ac8239740da0ef1b53caf820e894adeabebd169d6c4",
    "MM-07B": "0d635f31c316f49e376863f85c95c9590959b79cb4fb2c2f009074991b9ec4df",
}


def rows(name):
    with (ROOT/name).open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def active(item, level):
    lo, hi = item.get("level_interval", [1, 100])
    return lo <= level <= hi


def verify(folder, plans):
    witch = folder / "witch"
    for plan, digest in ORIGINALS.items():
        raw = (witch/(plan+".build")).read_bytes()
        if plan == "MM-07B":
            # 1.13 updates 01 in place. Its original data remains pinned for the 1.11 comparison.
            raw = gzip.decompress((ROOT.parent/"v1.13/01-before.build.gz").read_bytes())
        assert hashlib.sha256(raw).hexdigest() == digest
    order = json.loads((ROOT/"path/order.json").read_text())
    assert plans["chaos"]["steps"][:21] == plans["swords"]["steps"][:21]
    assert plans["chaos"]["steps"][21]["id"] == 42857
    assert len(rows("path/comparison.csv")) == 158
    build = json.loads((witch/"MM-08B.build").read_bytes())
    assert build["ascendancy"] == "Witch3" and "Benevolence" in build["description"]
    assert "фокус" not in json.dumps(build, ensure_ascii=False).lower()
    for level in range(1, 101):
        skills = [s for s in build["skills"] if active(s, level)]
        assert len(set(s["id"] for s in skills)) == len(skills) <= 9
        assert skills[0]["id"].endswith("SkillGemChargedSlash")
        for s in skills:
            links = [g["id"] for g in s.get("support_skills", []) if active(g, level)]
            assert len(links) == len(set(links)) <= 5
            if s == skills[0]:
                assert any(i.endswith("ChaosInfusion") for i in links) == (level >= 54)
                assert any(i.endswith("LightningInfusion") for i in links) == (level < 54)
                assert len(links) == 2 + (level >= 32) + (level >= 75) + (level >= 90)
        slots = [(q["inventory_id"], q["slot_x"]) for q in build["inventory_slots"] if active(q, level)]
        assert len(slots) == len(set(slots)) and ("Offhand1", 0) in slots
    guide = (folder/"guide/index.html").read_text()
    for anchor in ("dual06", "elements", "chaosKit", "chaosBranch", "elementMode"):
        assert guide.count('id="'+anchor+'"') == 1
    assert (witch/"chaos-pob.zip").read_bytes() == (ROOT/"optimization/profiles.zip").read_bytes()
    with ZipFile(witch/"chaos-pob.zip") as z:
        assert len(z.namelist()) == 4
        for name in z.namelist():
            root = ET.fromstring(z.read(name))
            nodes = set(map(int, root.find("Tree/Spec").get("nodes").split(",")))
            assert set(order["ordinary"]) <= nodes
            if "heart" in name:
                assert set(order["ascendancy"]) <= nodes
            assert "All Elemental Damage Converted to Chaos Damage" in z.read(name).decode()
    for category, count in (("elements", 9), ("optimization", 4)):
        with ZipFile(ROOT/category/"evidence.zip") as z:
            assert z.testzip() is None
            audit = json.loads(z.read("audit.json"))
            assert audit["status"] == "pass" and len(audit["results"]) == count
            assert all(r["status"] == "pass" for r in audit["results"])
            if category == "elements":
                assert z.read("04-fire24-check.xml") == (witch/"04-fire.xml").read_bytes()
    def series(key):
        return json.JSONDecoder().raw_decode(guide.split("const "+key+"=", 1)[1])[0]
    gear = rows("gear/gear.csv")
    assert len(gear) == 60 and all(float(r["netMain"]) > 0 for r in gear)
    assert series("gear06") == {
        r["slug"]: [round(float(r[k])) for k in ("direct", "spin", "es")]
        for r in gear if r["tree"] != "lightning" and r["stage"] != "18"
    }
    sets = rows("elements/swords.csv")
    assert len(sets) == 27
    data = series("elementComparison")
    for i, hero in enumerate(("01", "03", "04")):
        for j, mode in enumerate(("orig", "fire", "cold")):
            matches = [r for r in sets if r["build"] == hero and r["supports"] == "five" and r["mode"].startswith(mode)]
            assert len(matches) == 1 and float(matches[0]["net"]) > 20
            for key in ("avgPhase", "dps", "spin"):
                assert data[key][i][j] == round(float(matches[0][key]))
    assert data["avgPhase"] == [[9880, 7663, 6900], [9127, 8391, 6729], [9604, 10069, 7858]]
    print("Release 1.11 verified, 6 plans, 100 levels, 13 reimports, 60 gear and 27 elemental cases")
    return order
