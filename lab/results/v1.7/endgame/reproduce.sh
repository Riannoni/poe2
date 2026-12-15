#!/bin/bash
set -euo pipefail
export R=$(realpath "${R:?repository root}")
export P=$(realpath "${P:?Path of Building src}")
here=$(cd "$(dirname "$0")" && pwd)
scratch=$(mktemp -d)
cp "$here"/{*.py,run.sh,native.lua,fixtures.json.gz} "$scratch/"
cd "$scratch"
echo "Scratch directory $scratch"
mkdir rows
python3 add.py
python3 extend.py
python3 stock.py
bash run.sh /out/native.lua
bash run.sh /out/extra.lua
bash run.sh /out/endpoints.lua
for set in inputs:audit adjustments:audit-jack endpoints:audit-stock; do
    src=${set%:*}; audit=${set#*:}
    python3 restore.py "$src"
    sed "s@/out/inputs.json@/out/$src.json@;s@/out/audit.json@/out/$audit.json@" run.sh > audit.sh
    bash audit.sh /lab/lab/reimport-audit-v11.lua
done
python3 gear.py
python3 bundle.py
