#!/bin/bash
# Se ejecuta desde un caso de regeneración nuevo.
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
mkdir intermedio
cp constant/polyMesh/{boundary,faces} intermedio/
postProcess -func writeCellCentres -time 0 >logs/centros.log 2>&1
python3 "$root/refinar.py" "$@" | tee logs/seleccion.log
refineMesh -overwrite >logs/refinar.log 2>&1
python3 "$root/mapa.py"
checkMesh -constant >logs/estandar.log
checkMesh -constant -meshQuality >logs/calidad.log
checkMesh -constant -allGeometry -allTopology >logs/ampliada.log
grep 'Mesh OK' logs/estandar.log
grep 'Mesh OK' logs/calidad.log
grep -E 'cells:|Max skewness|non-orthogonality Max|Cell determinant|\*\*\*|Failed .*mesh checks?' logs/ampliada.log
python3 "$root/control.py"
