#!/bin/bash
set -euo pipefail
R=$(realpath "${R:?repository root}")
P=$(realpath "${P:?Path of Building src}")
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus 1 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' -e LAB_AUDIT_INPUTS=/out/inputs.json -e LAB_AUDIT_OUTPUT=/out/audit.json -v "$P/..:/workdir:ro" -v "$R:/lab:ro" -v "$PWD:/out" -w /workdir/src ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf luajit "$@"
