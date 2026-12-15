#!/usr/bin/env bash
set -euo pipefail
pob="$(realpath "$1")"
out="$(realpath "$2")"
base="$(realpath "$(dirname "$0")/../../../..")"
file=/lab/lab/results/v1.6/impale
img=ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf
[[ $(git -c safe.directory="$pob" -C "$pob" rev-parse HEAD) == 3d6df1a6600976d50131baa5698e606f31e51db5 ]]
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus 1 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' -v "$pob:/workdir:ro" -v "$base:/lab:ro" -v "$out:/out" -w /workdir/src "$img" luajit "$file/probe.lua" >"$out/probe.log" 2>&1
