#!/usr/bin/env bash
# Usage: bash lab/run.sh /path/to/PoB checkout-results [profile]
# Run from a clone of this repository, with Docker permissions.
set -euo pipefail
LAB=$(cd "$(dirname "$0")/.." && pwd)
POB=$(cd "${1:?pass PoB v0.26.0 checkout}" && pwd)
OUT=$(mkdir -p "${2:?pass results directory}" && cd "$2" && pwd)
PROFILE=${3:-}
IMG=ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf
EXPECTED=3d6df1a6600976d50131baa5698e606f31e51db5
test "$(git -C "$POB" rev-parse HEAD)" = "$EXPECTED" || { echo "Wrong PoB checkout"; exit 1; }
args=()
if [ -n "$PROFILE" ]; then args+=(-e "LAB_PROFILE=$PROFILE"); fi
if [ -n "${LAB_VARIANTS:-}" ]; then args+=(-e "LAB_VARIANTS=$LAB_VARIANTS"); fi
if [ -n "${LAB_GEAR_TIER:-}" ]; then args+=(-e "LAB_GEAR_TIER=$LAB_GEAR_TIER"); fi
run() {
 docker run --rm --network none --security-opt no-new-privileges --memory 3g --cpus 2 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' "${args[@]}" -v "$POB:/workdir:ro" -v "$LAB:/lab:ro" -v "$OUT:/out" -w /workdir/src "$IMG" luajit "/lab/lab/$1.lua"
}
# Full matrix can be split by profile; reruns use LAB_VARIANTS=comma,separated list.
case "${LAB_TASK:-headless}" in
 headless) run headless;;
 supports) run support-sweep;;
 passives) run passive-sweep;;
 resources) run resource-sweep;;
 tuned) run save-tuned;;
 audit) run audit-v03;;
 gear-v03) run gear-sweep-v03;;
 compare-v04) run compare-v04;;
 support-v04) run support-v04;;
 offence-v04) run offence-sweep-v04;;
 attributes-v04) run attributes-v04;;
 phantom-passives-v04) run phantom-passives-v04;;
 spirit-v04) run spirit-v04;;
 audit-v04) run audit-v04;;
 witch-baseline-v05) run witch-baseline-v05;;
 witch-skills-v05) run witch-skills-v05;;
 witch-opt-v05) run witch-opt-v05;;
 witch-tree-v05) run witch-tree-v05;;
 witch-bases-v05) run witch-bases-v05;;
 witch-final-v05) run witch-final-v05;;
 probe-v06) run probe-v06;;
 audit-v06) run audit-v06;;
 sweep-v06) run sweep-v06;;
 special-v06) run special-v06;;
 progression-v07) run progression-v07;;
 meta-v08) run meta-v08;;
 melee-transfer-v09) run melee-transfer-v09;;
 melee-adapt-v09) run melee-adapt-v09;;
 melee-donors-v09) run melee-donors-v09;;
 melee-payoff-v09) run melee-payoff-v09;;
 integrate-v10) run integrate-v10;;
 final-v10) run final-v10;;
 recheck-v10) run recheck-v10;;
 repair-g2-v10) run repair-g2-v10;;
 verify-v10) run verify-v10;;
 *) echo "Unknown LAB_TASK"; exit 1;;
esac
