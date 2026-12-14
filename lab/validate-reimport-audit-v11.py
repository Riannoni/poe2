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
EXTENDED_CHECKS = {
    "all_enabled_auxiliary_skills_operational", "skill_gem_slot_limit",
    "support_socket_limit", "support_family_exclusivity", "lineage_support_limits",
    "custom_modifier_lines_parse",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--ids", help="Comma-separated exact expected subset; defaults to the five active builds")
    parser.add_argument("--allow-legacy-audit", action="store_true", help="Validate an archived v1.1 report without the v1.2 skill/slot gates; never use for final v1.2 exports")
    args = parser.parse_args()
    wanted = set(args.ids.split(",")) if args.ids else IDS
    report = json.loads(args.report.read_text())
    problems = []
    if report.get("schemaVersion") != 1 or report.get("audit") != "fresh-native-reimport-v11":
        problems.append("unexpected audit schema")
    if report.get("engineCommit") != "3d6df1a6600976d50131baa5698e606f31e51db5":
        problems.append("unexpected engine pin")
    extended = report.get("auditRulesVersion", 1) >= 2
    if not extended and not args.allow_legacy_audit:
        problems.append("legacy audit lacks auxiliary/skill-slot/support gates; rerun native audit or explicitly use --allow-legacy-audit for archival validation")
    required_checks = REQUIRED_CHECKS | (EXTENDED_CHECKS if extended else set())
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
        if not required_checks <= names:
            problems.append(f"{build_id}: missing checks {sorted(required_checks - names)}")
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
        if extended:
            config = row.get("config", {})
            actual_custom = config.get("customMods", [])
            allowed_custom = config.get("allowedCustomMods", [])
            if config.get("customModPolicy") != "exact-block-whitelist":
                problems.append(f"{build_id}: missing exact custom-modifier whitelist policy")
            signatures = []
            for kind, blocks in (("actual", actual_custom), ("allowed", allowed_custom)):
                if not isinstance(blocks, list):
                    problems.append(f"{build_id}: {kind} custom modifiers are not an array")
                    signatures.append(None)
                    continue
                pairs = []
                for block in blocks:
                    if not isinstance(block, dict) or not isinstance(block.get("title"), str) or not isinstance(block.get("text"), str) or not block["text"].strip():
                        problems.append(f"{build_id}: invalid {kind} custom modifier block")
                        continue
                    pairs.append((block["title"], block["text"]))
                if len(pairs) != len(set(pairs)):
                    problems.append(f"{build_id}: duplicate {kind} custom modifier block")
                signatures.append(sorted(pairs))
            if signatures[0] != signatures[1]:
                problems.append(f"{build_id}: actual custom modifiers differ from the exact approved block list")
            if config.get("customModifierLineParser") != "pinned-native-modLib.parseMod":
                problems.append(f"{build_id}: custom-modifier native parser provenance missing")
            parsed_lines = config.get("customModifierLines")
            expected_line_count = sum(len([line for line in block["text"].splitlines() if line.strip()]) for block in actual_custom if isinstance(block, dict) and isinstance(block.get("text"), str)) if isinstance(actual_custom, list) else -1
            if not isinstance(parsed_lines, list) or len(parsed_lines) != expected_line_count:
                problems.append(f"{build_id}: incomplete custom-modifier line parse report")
            else:
                for line in parsed_lines:
                    count = line.get("modCount")
                    if line.get("parsed") is not True or isinstance(count, bool) or not isinstance(count, int) or count < 1 or line.get("extra") not in (None, False) or line.get("error"):
                        problems.append(f"{build_id}: unparsed or partially parsed custom modifier: {line}")
            slots = row.get("skillSlots", {})
            used, limit = slots.get("used"), slots.get("limit")
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in (used, limit)) or used > limit:
                problems.append(f"{build_id}: invalid equipped skill-gem slot count {slots}")
            for group in row.get("skills", []):
                if group.get("enabled") is not True:
                    continue
                if group.get("operational") is not True:
                    problems.append(f"{build_id}: enabled group {group.get('index')} is not operational")
                support_slots = group.get("supportSlots", {})
                support_count = support_slots.get("used")
                if isinstance(support_count, bool) or not isinstance(support_count, int) or not 0 <= support_count <= 5 or support_slots.get("limit") != 5:
                    problems.append(f"{build_id}: invalid support sockets in group {group.get('index')}: {support_slots}")
                seen_families = set()
                seen_supports = set()
                for gem in group.get("gems", []):
                    if gem.get("enabled") is not True or gem.get("support") is not True:
                        continue
                    support_id = gem.get("id") or gem.get("name")
                    if support_id in seen_supports:
                        problems.append(f"{build_id}: duplicate support in group {group.get('index')}: {support_id}")
                    seen_supports.add(support_id)
                    for family in gem.get("families") or []:
                        if family in seen_families:
                            problems.append(f"{build_id}: support family collision in group {group.get('index')}: {family}")
                        seen_families.add(family)
    if problems:
        for problem in problems:
            print(f"FAIL {problem}")
        raise SystemExit(1)
    label = "fresh reimport with auxiliary/slot/family gates" if extended else "archived legacy reimport (new skill/slot gates unavailable)"
    print(f"PASS {label}: {len(rows)} builds, saved stats, supports, tree, requirements, baseline configuration, and second save/reload")
    print("Scope: native calculation audit; market budget, complete rotation and in-game behavior remain separate checks.")


if __name__ == "__main__":
    main()
