#!/bin/bash
set -eo pipefail
root=$PWD
python3 B_UC/preparar_B.py "casos/$1" "$2"
cd "$2"
run() {
    local name=$1
    shift
    echo "Mallado $name"
    "$@" >"logs/$name.log" 2>&1 || { tail -40 "logs/$name.log"; return 1; }
}
run superficie surfaceCheck constant/triSurface/espejo.stl
grep -q 'Surface is closed' logs/superficie.log
run fondo blockMesh
run aristas surfaceFeatureExtract
run ajuste snappyHexMesh -overwrite
run capas snappyHexMesh -overwrite -dict system/snappyCapas
bash "$root/acabado.sh" region
sed -i 's/^writeCompression off;/writeCompression on;/' system/controlDict
python3 - <<'PY'
import json,re
from pathlib import Path as P
p=P('caso.json')
v=json.loads(p.read_text())
v['celdas_con_capas']=int(re.search(r'Celdas iniciales (\d+)',P('logs/seleccion.log').read_text())[1])
v['celdas_finales']=int(re.search(r'(?m)^\s*cells:\s*(\d+)',P('logs/estandar.log').read_text())[1])
p.write_text(json.dumps(v,indent=2)+'\n')
print(v)
PY
