"""Verify the standalone 06 release including both passive routes and the 46 public imports."""
import csv
import jewel_routes
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent / "results/v1.12"


def rows(name):
    with (ROOT/name).open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def verify(folder, plans, old):
    route = plans["chaos"]
    normal = json.loads((ROOT/"path/normal.json").read_text())
    late = json.loads((ROOT/"path/delayed.json").read_text())
    tail = json.loads((ROOT/"tree/extension.json").read_text())["safe"]
    assert normal["ordinary"][:64] == old["ordinary"][:64]
    assert set(normal["ordinary"][:81]) == set(old["ordinary"][:81])
    assert normal["ordinary"][81:] == old["ordinary"][81:]
    assert set(normal["ordinary"]) == set(late["ordinary"])
    assert old["attributes"] == normal["attributes"] == late["attributes"]
    assert route["steps"][:27] == route["late"][:27]
    assert route["steps"][27] != route["late"][27]
    for key, order in (("steps", normal), ("late", late)):
        order["ordinary"].extend(s["id"] for s in tail)
        assert [x["id"] for x in route[key]] == jewel_routes.updated(order["ordinary"],late=key=="late")
        assert len(set(order["ordinary"])) == 123
        assert all(0 <= x["from"] < i == x["n"] for i, x in enumerate(route[key], 1))
    assert len(rows("path/comparison.csv")) == 133
    assert len(rows("attacks/screen.csv")) == 204
    assert len(rows("tree/comparison.csv")) == 64
    assert len(rows("gear/screen.csv")) == 654
    assert len(rows("gear/ignite.csv")) == 10
    published = folder/"witch/112"
    profiles = {f.stem: f.read_bytes() for f in published.glob("*.xml")}
    assert len(profiles) == 46
    with ZipFile(folder/"witch/chaos-112.zip") as archive:
        assert {k+".xml" for k in profiles} == set(archive.namelist())
        for key, xml in profiles.items():
            assert archive.read(key+".xml") == xml
            a = ET.fromstring(xml).find("Build")
            assert a.get("className") == "Witch" and a.get("ascendClassName") == "Lich"
    audited = set()
    for path in ROOT.glob("*/evidence.zip"):
        with ZipFile(path) as archive:
            assert archive.testzip() is None
            for name in archive.namelist():
                if not name.endswith("audit.json") or "raw" in name:
                    continue
                batch = json.loads(archive.read(name))
                assert batch["status"] == "pass"
                for record in batch["results"]:
                    assert record["status"] == "pass"
                    audited.add(record["id"])
    assert set(profiles) <= audited, set(profiles) - audited
    markup = (folder/"guide/index.html").read_text()
    assert markup.count('id="growth"') == 1
    def series(key):
        return json.JSONDecoder().raw_decode(markup.split("const "+key+"=", 1)[1])[0]
    kits = rows("gear/kits.csv")
    assert len(kits) == 24
    cards = series("kits112")
    kits.extend(rows("cap/kits.csv"))
    assert len(cards) == 22
    for r in kits:
        if not r["sha256"]:
            continue
        xml = profiles["06-MODEL-"+r["name"]]
        assert hashlib.sha256(xml).hexdigest() == r["sha256"]
        assert float(r["after"]) > float(r["limit"]) and float(r["netStress"]) > 20
        assert cards[r["name"]] == [round(float(r[k])) for k in (
            "TotalDPS", "spin", "EnergyShield", "Life", "PhysicalMaximumHitTaken", "netStress")]
        assert 'option value="'+r["name"]+'"' in markup
        if int(r["ordinary"]) > 110 and r["name"] != "100-risk":
            nodes = set(map(int, ET.fromstring(xml).find("Tree/Spec").get("nodes").split(",")))
            assert set(normal["ordinary"][:int(r["ordinary"])]) <= nodes
    for r in rows("attacks/rotation.csv"):
        if r["branch"] == "full" and r["taps"] in ("0", "2"):
            assert series("delays112")[r["delay"]][int(r["taps"])//2] == round(float(r["dps"]))
    mana = rows("mana/mana.csv")
    assert len(mana) == 90
    modes = series("plus112")
    assert len(modes) == 5
    for r in mana:
        if r["tag"] == "cheap":
            assert r["valid"] == "True" and int(r["cost"]) == 127
        if r["window"] == "4" and (r["mode"] == "A" or r["mode"] == "A2S" and r["tag"] == "cheap"):
            idx = 0 if r["mode"] == "A" else 1 + (r["delay"] != "0")
            assert modes[r["profile"]][idx] == round(float(r["sustainedDPS"]))
            xml = ET.fromstring(profiles["06-MODEL-"+r["profile"]+"-Skewer"])
            g = xml.find('.//Skill/Gem[@nameSpec="Skewer"]/..')
            assert g.get("enabled") == "true" and g.findall("Gem")[-1].get("nameSpec") == "Efficiency II"
    combos = series("best112")
    for d,entry in combos.items():
        best = max((x for x in rows("attacks/rotation.csv") if x["branch"]=="full" and x["delay"]==d),key=lambda x:float(x["dps"]))
        assert entry == [int(best["taps"]),round(float(best["dps"]))]
    print("Release 1.12 verified: 123 steps, 2 timings, 46 imports, 22 gear cards and 4 delay scenarios.")
    return normal
