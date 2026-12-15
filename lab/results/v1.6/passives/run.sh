#!/usr/bin/env bash
# Run from repository root with PoB checkout and empty directory.
set -euo pipefail
p=$(realpath "$1/src")
w=$(realpath "$2")
d=lab/results/v1.6/passives
test -d "$w" && test -z "$(ls -A "$w")" || exit 1
cp "$d"/{fit.lua,save.lua,swap.py,audit.py,extras.lua,extras.py} "$w"
python3 "$d/fit.py" . "$w"
set -eu
test "$(git -C "$p/.." rev-parse HEAD)" = 3d6df1a6600976d50131baa5698e606f31e51db5
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus .8 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' -v "$(realpath "$p/.."):/workdir:ro" -v "$PWD:/lab:ro" -v "$w:/out" -w /workdir/src ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf nice -n 10 luajit /out/fit.lua > "$w/fit.log" 2>&1
tail -8 "$w/fit.log"
set -eu
test "$(git -C "$p/.." rev-parse HEAD)" = 3d6df1a6600976d50131baa5698e606f31e51db5
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus .8 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' -v "$(realpath "$p/.."):/workdir:ro" -v "$PWD:/lab:ro" -v "$w:/out" -w /workdir/src ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf nice -n 10 luajit /out/save.lua > "$w/save.log" 2>&1
tail -8 "$w/save.log"
python3 "$w/audit.py" "$w" 
set -eu
test "$(git -C "$p/.." rev-parse HEAD)" = 3d6df1a6600976d50131baa5698e606f31e51db5
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus .8 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' -v "$(realpath "$p/.."):/workdir:ro" -v "$PWD:/lab:ro" -v "$w:/out" -w /workdir/src ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf nice -n 10 luajit /lab/lab/reimport-audit-v11.lua > "$w/audit.log" 2>&1
tail -8 "$w/audit.log"
python3 -B lab/validate-reimport-audit-v11.py "$w/reimport-audit-v11.json" --ids MM-01B,MM-07B
set -eu
python3 "$w/swap.py" "$w"
sed -e 's/cases.json/swaps.json/g;s/trials.json/swapped.json/g;s/local m=snap()/assert(build.spec:CountAllocNodes()==110);local m=snap()/' "$w/fit.lua" > "$w/swap.lua"
set -eu
test "$(git -C "$p/.." rev-parse HEAD)" = 3d6df1a6600976d50131baa5698e606f31e51db5
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus .8 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' -v "$(realpath "$p/.."):/workdir:ro" -v "$PWD:/lab:ro" -v "$w:/out" -w /workdir/src ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf nice -n 10 luajit /out/swap.lua > "$w/swap.log" 2>&1
tail -8 "$w/swap.log"

guard=lab/results/v1.6/control/MM-07B-guard-rage.xml
set -eu
python3 -B - "$w" "$guard" <<'PY'
import sys
sys.path.insert(0,sys.argv[1])
w,p=sys.argv[1:];sys.argv=['fit.py','.',w]
from fit import *
t=ET.parse(p)
jewel(t,'MM-07B','quick')
t.write(out/'MM-07B-guard.xml',encoding='utf-8')
PY
set -eu
test "$(git -C "$p/.." rev-parse HEAD)" = 3d6df1a6600976d50131baa5698e606f31e51db5
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus .8 -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' -v "$(realpath "$p/.."):/workdir:ro" -v "$PWD:/lab:ro" -v "$w:/out" -w /workdir/src ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf nice -n 10 luajit /out/extras.lua > "$w/extras.log" 2>&1
tail -8 "$w/extras.log"
python3 "$w/extras.py" "$w"
set -eu
test "$(git -C "$p/.." rev-parse HEAD)" = 3d6df1a6600976d50131baa5698e606f31e51db5
docker run --rm --network none --security-opt no-new-privileges --memory 2g --cpus .8 -e LAB_AUDIT_INPUTS=/out/extra-inputs.json -e LAB_AUDIT_OUTPUT=/out/extra-audit.json -e HOME=/tmp -e 'LUA_PATH=../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' -v "$(realpath "$p/.."):/workdir:ro" -v "$PWD:/lab:ro" -v "$w:/out" -w /workdir/src ghcr.io/pathofbuildingcommunity/pathofbuilding-tests@sha256:171dc3da232b8c874882e4ae3b3aa4a6e130a6c9450a31904b312435a6bf5daf nice -n 10 luajit /lab/lab/reimport-audit-v11.lua > "$w/extra.log" 2>&1
tail -8 "$w/extra.log"
python3 -B lab/validate-reimport-audit-v11.py "$w/extra-audit.json" --ids MM-07B-quick-jewel,MM-07B-guard-jewel
