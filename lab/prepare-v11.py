#!/usr/bin/env python3
"""Prepare immutable native inputs and advance the bounded v1.1 experiment.

Usage: python3 lab/prepare-v11.py OUT baseline|augmented|passives|curses
The calculator sees OUT mounted at /out. Never infer an accepted result from DPS
alone: numerical sweeps must be error-free and final exports need the separate
reimport audit before publication.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

IDS = ["MM-07B", "MM-01B", "MM-03B", "MM-02A", "MM-06B"]
ROOT = Path(__file__).resolve().parents[1]
BASE_COMMIT = "23ea7db8166507ad59917367d5a615055835ab54"
HASHES = {
    "MM-01B": "4840b12d5f72f45634d6537d212b72a3dbafaa7b45a1e5b4711d3d705d4d99cd",
    "MM-02A": "5fabce293342347fb606adb27d022288737fa580167f72ddf2927832231f9ca7",
    "MM-03B": "e111f4303437eddf9ec7f8e6c43f9f936bc88efdbb152734fddbe6874c85b4a9",
    "MM-06B": "382de4df1b767468e821f3983e5e7c1a724aca3c40551f763eb58baf09dcca59",
    "MM-07B": "ace5aa4ec8fcfe61e85ec67a45656c6a16ccc90cae27eb8d6375b710aa01e712",
}


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def record(out, id_, filename, metrics=None):
    raw = (out / filename).read_bytes()
    result = {"id": id_, "path": "/out/" + filename,
              "sha256": hashlib.sha256(raw).hexdigest()}
    if metrics is not None:
        result["expected"] = {"metrics": {key: metrics[key] for key in (
            "TotalDPS", "EnergyShield", "ManaPerSecondCost", "ManaRegenRecovery",
            "PhysicalMaximumHitTaken", "SpiritUnreserved")}}
    return result


def report(out, name, count):
    result = json.loads((out / name).read_text())
    assert result.get("errors") == [], f"{name}: errors present"
    assert len(result["results"]) == count, f"{name}: incomplete sweep"
    assert set(result["picks"]) == set(IDS), f"{name}: incomplete build pool"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("phase", choices=["baseline", "augmented", "passives", "curses"])
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.phase == "baseline":
        (out / "input").mkdir(exist_ok=True)
        inputs = []
        with zipfile.ZipFile(ROOT / "lab/results/v1.0/verified-profiles.zip") as source:
            for id_ in IDS:
                name = f"V10-{id_}-boss.xml"
                raw = source.read(name)
                assert hashlib.sha256(raw).hexdigest() == HASHES[id_], f"Changed baseline: {name}"
                (out / "input" / name).write_bytes(raw)
                inputs.append(record(out, id_, "input/" + name))
        dump(out / "audit-inputs.json", inputs)
        dump(out / "provenance.json", {
            "revision": "1.1", "baselineRepoCommit": BASE_COMMIT,
            "baseline": "Published v1.0 boss profiles, full recovery/utility setup",
            "pobCommit": "3d6df1a6600976d50131baa5698e606f31e51db5",
            "image": "ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf",
            "scope": "Native model; no in-game, market-price or GUI assertion",
            "inputs": inputs,
        })
    elif args.phase == "augmented":
        data = report(out, "augment-v11.json", 110)
        picks = [max((r for r in data["picks"][id_].values() if r["valid"]),
                     key=lambda r: r["metrics"]["TotalDPS"]) for id_ in IDS]
        inputs = [record(out, r["id"], r["file"], r["metrics"]) for r in picks]
        dump(out / "augment-finish-inputs.json", inputs)
        dump(out / "finish-inputs.json", inputs)
    elif args.phase == "passives":
        data = report(out, "passive-finish-v11.json", 46)
        inputs = []
        for id_ in IDS:
            r = data["picks"][id_]
            assert r["valid"] and r["reimport"]["passed"], f"Invalid passive pick: {id_}"
            inputs.append(record(out, id_, r["file"], r["metrics"]))
        dump(out / "core-audit-inputs.json", inputs)
        dump(out / "finish-inputs.json", inputs)
    else:
        data = json.loads((out / "curse-v11.json").read_text())
        assert data.get("errors") == [] and set(data["picks"]) == set(IDS)
        assert len(data["results"]) == 43, "Incomplete curse sweep"
        for variant, field in [("maximum", "file"), ("keepRecovery", "recoveryFile"), ("manual", "file")]:
            inputs = []
            for id_ in IDS:
                r = data["picks"][id_].get(variant)
                if r:
                    assert r["valid"], f"Invalid curse pick: {id_} {variant}"
                    inputs.append(record(out, id_, r[field], r["metrics"]))
            dump(out / (variant + "-audit-inputs.json"), inputs)
    print(f"Prepared {args.phase} in {out}")


if __name__ == "__main__":
    main()
