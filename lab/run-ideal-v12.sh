#!/usr/bin/env bash
# Pinned, isolated native calculations. All build inputs and outputs stay in OUT.
set -euo pipefail
LAB=$(cd "$(dirname "$0")/.." && pwd)
POB=$(cd "${1:?PoB checkout required}" && pwd)
OUT=$(cd "${2:?existing output directory required}" && pwd)
TASK=${3:?task name required}
case "$TASK" in
  ideal-swords-v12|ideal-swords-v12-skills|ideal-swords-v12-level100|ideal-swords-v12-joint|ideal-swords-v12-runes|ideal-swords-v12-finalize|ideal-daggers-v12|ideal-daggers-v12-premium|ideal-daggers-v12-final|prepare-final-v12|finalize-v12|progression-v12|reimport-audit-v11) ;;
  *) echo 'Unknown v1.2 task' >&2; exit 2 ;;
esac
EXPECTED=3d6df1a6600976d50131baa5698e606f31e51db5
IMG=ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf
test "$(git -c safe.directory="$POB" -C "$POB" rev-parse HEAD)" = "$EXPECTED"
test -z "$(git -c safe.directory="$POB" -C "$POB" status --porcelain --untracked-files=no)"
test -s "$OUT/audit-inputs.json"
args=()
for key in LAB_VARIANTS LAB_AUDIT_INPUTS LAB_AUDIT_OUTPUT LAB_IDEAL_PHASE LAB_SWORD_JOINT_LEVEL LAB_SWORD_JOINT_CASES; do
  if [ -n "${!key:-}" ]; then args+=(-e "$key=${!key}"); fi
done
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus 1 \
  -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' "${args[@]}" \
  -v "$POB:/workdir:ro" -v "$LAB:/lab:ro" -v "$OUT:/out" -w /workdir/src \
  "$IMG" luajit "/lab/lab/$TASK.lua"
