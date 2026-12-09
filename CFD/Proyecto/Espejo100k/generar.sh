#!/bin/bash
# Ejecutar con el entorno de OpenCFD v2412 activo. Siempre en un destino nuevo.
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
tag=${1:?Indicar O, D, G, F o A}
dest=${2:?Indicar una carpeta nueva}
python3 "$root/preparar.py" "$tag" "$dest"
cd "$dest"
run() {
    local name=$1;shift
    echo "Mallado $name"
    "$@" >"logs/$name.log" 2>&1 || { tail -40 "logs/$name.log"; return 1; }
}
run superficie surfaceCheck constant/triSurface/espejo.stl
grep -q 'Surface is closed' logs/superficie.log
run fondo blockMesh
run aristas surfaceFeatureExtract
run ajuste snappyHexMesh -overwrite
run capas snappyHexMesh -overwrite -dict system/snappyCapas
target=region
if [[ $tag == O ]]; then target=100000; fi
bash "$root/acabado.sh" "$target"
sed -i 's/^writeCompression off;/writeCompression on;/' system/controlDict
python3 - <<'PY'
import json,re
from pathlib import Path as P
f=P('caso.json');v=json.loads(f.read_text())
v['celdas_con_capas']=int(re.search(r'Celdas iniciales (\d+)',P('logs/seleccion.log').read_text())[1])
v['celdas_finales']=int(re.search(r'(?m)^\s*cells:\s+(\d+)',P('logs/estandar.log').read_text())[1])
f.write_text(json.dumps(v,indent=2)+'\n')
print(v)
if v['caso']=='O' and v['celdas_finales']!=100000:raise SystemExit('Revisar la regeneración. Usar la malla suministrada.')
PY
