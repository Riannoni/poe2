#!/usr/bin/env python3
"""Merge per-profile reports and export compact CSV/PoB codes.
Usage: python3 lab/collect.py /path/to/results
"""
import sys,json,csv,base64,zlib,pathlib
out=pathlib.Path(sys.argv[1])
rows=[]; skillrows=[]; codes={}
for profile in ("P1","P2","P3","P4"):
    base=json.loads((out/f"report-{profile}.json").read_text())
    retryfile=out/f"report-{profile}-retry.json"
    retry=json.loads(retryfile.read_text()) if retryfile.exists() else {"results":[],"errors":[]}
    allr={r["variant"]:r for r in base["results"]+retry["results"]}
    assert len(allr)==9 and all(r["requirements"]["valid"] for r in allr.values()), (profile,len(allr))
    for variant,r in sorted(allr.items()):
        o=r["baseline"]; req=r["requirements"]
        skill="Blade of Night" if r["weapon"]=="dagger" else "Charged Slash"
        alt=r["skills"][skill].get("alternate",{})
        row={k:r[k] for k in ("profile","variant","level","points","ascendancyPoints","weapon")}
        for k,v in {"dps":o.get("TotalDPS"),"alt_dps":alt.get("TotalDPS"),"low_mana_dps":r.get("lowMana",{}).get("TotalDPS"),"sands30_dps":r.get("assumedSands30",{}).get("TotalDPS"),"shock15_dps":r.get("assumedShock15",{}).get("TotalDPS")}.items(): row[k]=v
        for dst,src in zip("life es mana mana_regen_net mana_cost_s mana_leech_s life_cost_s hit_pct crit_pct ehp max_phys max_fire max_chaos fire_res cold_res light_res chaos_res".split(),"Life EnergyShield Mana ManaRegenRecovery ManaPerSecondCost ManaLeechRateTotal LifePerSecondCost HitChance CritChance TotalEHP PhysicalMaximumHitTaken FireMaximumHitTaken ChaosMaximumHitTaken FireResist ColdResist LightningResist ChaosResist".split()):row[dst]=o.get(src)
        for dst,src in zip("req_valid str dex int req_str req_dex req_int".split(),"valid str dex int reqStr reqDex reqInt".split()):row[dst]=req[src]
        rows.append(row)
        xml=(out/f"{profile}-{variant}.xml").read_bytes()
        assert b"<PathOfBuilding2" in xml
        code=base64.urlsafe_b64encode(zlib.compress(xml,9)).decode()
        assert zlib.decompress(base64.urlsafe_b64decode(code))==xml
        codes[f"{profile}-{variant}"]=code
        for name,s in r["skills"].items():
            for mode,m in s.items():
                if isinstance(m,dict):
                    skillrows.append([profile,variant,name,mode,m.get("active"),*[m.get(k) for k in ("TotalDPS","AverageDamage","Speed","ManaCost","ManaPerSecondCost","LifeCost","ManaLeechRateTotal","HitChance","CritChance")]])
assert len(rows)==36 and len(codes)==36
with (out/"native-summary.csv").open("w") as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
with (out/"native-skill-results.csv").open("w") as f:
    w=csv.writer(f);w.writerow(["profile","variant","skill","mode","active_effect","pob_total_dps","average_damage","speed","mana_cost","mana_per_second","life_cost","mana_leech_s","hit_pct","crit_pct"]);w.writerows(skillrows)
(out/"pob-codes.json").write_text(json.dumps({"format":"zlib+base64url of native XML; roundtrip checked, GUI import not checked","engine":"PoB v0.26.0","codes":codes},indent=2))
print(f"{len(rows)} fixtures, {len(skillrows)} skill rows, {len(codes)} import codes")
