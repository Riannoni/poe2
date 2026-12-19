#!/bin/bash
set -euo pipefail
export R=$(realpath "$R") P=$(realpath "$P")
cd "$(dirname "$0")"
workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT
cp prepare.py probe.lua "$workdir/"
(
    cd "$workdir"
    python3 -B prepare.py
    docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus 1 \
        -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' \
        -v "$P/..:/workdir:ro" -v "$R:/lab:ro" -v "$PWD:/out" -w /workdir/src \
        ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf \
        luajit /out/probe.lua
)
if test -f blade.csv; then
    diff -u blade.csv "$workdir/blade.csv"
else
    cp "$workdir/blade.csv" blade.csv
fi
