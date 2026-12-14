#!/usr/bin/env bash
# Usage: bash lab/run-audit-v11.sh /pinned/pob /isolated/results augment-v11
set -euo pipefail
LAB=$(cd "$(dirname "$0")/.." && pwd)
POB=$(cd "${1:?PoB checkout required}" && pwd)
OUT=$(cd "${2:?existing directory with audit-inputs.json required}" && pwd)
TASK=${3:?task name required}
case "$TASK" in augment-v11|reimport-audit-v11|curse-v11|passive-finish-v11) ;; *) echo 'Unknown audit task' >&2; exit 2;; esac
EXPECTED=3d6df1a6600976d50131baa5698e606f31e51db5
IMG=ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf
# Scope Git trust to the explicitly supplied, verified checkout for this command.
test "$(git -c safe.directory="$POB" -C "$POB" rev-parse HEAD)" = "$EXPECTED"
test -z "$(git -c safe.directory="$POB" -C "$POB" status --porcelain --untracked-files=no)"
test -s "$OUT/audit-inputs.json"
args=()
if [ -n "${LAB_VARIANTS:-}" ]; then args+=(-e "LAB_VARIANTS=$LAB_VARIANTS"); fi
if [ -n "${LAB_AUDIT_INPUTS:-}" ]; then args+=(-e "LAB_AUDIT_INPUTS=$LAB_AUDIT_INPUTS"); fi
if [ -n "${LAB_AUDIT_OUTPUT:-}" ]; then args+=(-e "LAB_AUDIT_OUTPUT=$LAB_AUDIT_OUTPUT"); fi
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus 1 \
 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' "${args[@]}" \
 -v "$POB:/workdir:ro" -v "$LAB:/lab:ro" -v "$OUT:/out" -w /workdir/src \
 "$IMG" luajit "/lab/lab/$TASK.lua"
