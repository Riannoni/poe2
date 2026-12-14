#!/usr/bin/env python3
"""Fail closed on incomplete or failed fresh-native-reimport-v11 reports."""
import argparse
import json
import math
from pathlib import Path

IDS = {"MM-01B", "MM-02A", "MM-03B", "MM-06B", "MM-07B"}
REQUIRED_CHECKS = {
    "required_output_fields", "saved_core_stats_present", "saved_stats_match_reimport",
    "passive_point_count", "passive_connectivity", "passive_unlock_constraints",
    "ascendancy_node_ownership", "saved_passives_preserved", "all_enabled_skills_resolve",
    "all_enabled_supports_apply", "actual_gem_and_item_requirements",
    "equipped_item_modifiers_parse", "aggregate_attribute_requirements",
    "main_skill_enabled", "main_skill_identity", "nonnegative_spirit",
    "can_pay_one_action", "main_spam_mana_margin", "capped_resistances",
    "hit_chance", "native_save_reload_stable", "no_unaccounted_custom_modifiers",
    "character:className", "character:ascendClassName", "character:level",
    "config:enemyIsBoss", "config:enemyLevel", "config:enemyDistance",
    "config:resistancePenalty", "config:conditionEnemyShocked",
    "config:conditionLowMana", "config:conditionKilledRecently", "config:multiplierRage",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--ids", help="Comma-separated exact expected subset; defaults to the five active builds")
    args = parser.parse_args()
    wanted = set(args.ids.split(",")) if args.ids else IDS
    report = json.loads(args.report.read_text())
    problems = []
    if report.get("schemaVersion") != 1 or report.get("audit") != "fresh-native-reimport-v11":
        problems.append("unexpected audit schema")
    if report.get("engineCommit") != "3d6df1a6600976d50131baa5698e606f31e51db5":
        problems.append("unexpected engine pin")
    if report.get("status") != "pass" or report.get("errors") != []:
        problems.append(f"report failed or errors present: {report.get('errors')}")
    rows = report.get("results", [])
    actual = [r.get("id") for r in rows]
    if len(actual) != len(set(actual)) or set(actual) != wanted:
        problems.append(f"build coverage mismatch: expected {sorted(wanted)}, got {actual}")
    for row in rows:
        build_id = row.get("id", "?")
        if row.get("status") != "pass" or row.get("failed") != 0:
            problems.append(f"{build_id}: failed audit")
        checks = row.get("checks", [])
        names = {c.get("name") for c in checks}
        if not REQUIRED_CHECKS <= names:
            problems.append(f"{build_id}: missing checks {sorted(REQUIRED_CHECKS - names)}")
        for check in checks:
            if check.get("status") not in {"pass", "warn"}:
                problems.append(f"{build_id}: {check.get('name')}: {check.get('detail')}")
        metrics = row.get("metrics", {})
        for key in ("TotalDPS", "ManaRegenRecovery", "ManaPerSecondCost", "EnergyShield", "PhysicalMaximumHitTaken", "netNoLeech"):
            value = metrics.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                problems.append(f"{build_id}: missing or nonfinite {key}")
        if row.get("requirements", {}).get("completeLevelData") is not True:
            problems.append(f"{build_id}: native level data incomplete")
    if problems:
        for problem in problems:
            print(f"FAIL {problem}")
        raise SystemExit(1)
    print(f"PASS fresh reimport: {len(rows)} builds, saved stats, supports, tree, requirements, baseline configuration, and second save/reload")
    print("Scope: native calculation audit; market budget, complete rotation and in-game behavior remain separate checks.")


if __name__ == "__main__":
    main()
