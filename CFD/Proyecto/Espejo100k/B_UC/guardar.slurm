#!/bin/bash
#SBATCH --partition=512x1024
#SBATCH --job-name=guardar
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --mem=6G
#SBATCH --time=01:00:00
#SBATCH --output=guardar-%j.log
cd "${SLURM_SUBMIT_DIR:?}" || exit 1
root=$PWD
source "${FOAM_UC:-/usr/lib/openfoam/openfoam2412/etc/bashrc}" || exit 1
set -eo pipefail
export PYTHONDONTWRITEBYTECODE=1
id=${SLURM_JOB_ID:?}
modo=${1:-resumen}
if [[ $modo == reconstruir ]]; then
    [[ $2 =~ ^[ODGFTAB]_[0-9]+$ && $3 =~ ^0\.[0-9]+$ ]] || exit 2
    cd "casos/$2"
    exec 9>>.lock
    flock -n 9
    [[ ! -e "$3/U" && ! -e "$3/U.gz" ]] || { echo 'Ya hay campos reconstruidos. Revisarlos.'; exit 2; }
    reconstructPar -time "$3"
    exit
fi
if [[ $modo == resumen ]]; then
    python3 tabla.py "${@:2}"
    shopt -s nullglob
    files=(B_UC/LEEME.md README.md uc-*.log comparacion_*.csv casos/*/caso.json casos/*/analisis casos/*/logs/{ampliada,calidad,estandar,capas}.log casos/*/logs/pared-*.txt)
elif [[ $modo == entrega ]]; then
    shift
    (( $#>0 )) || { echo 'Indicar las carpetas de casos terminados.'; exit 2; }
    shopt -s nullglob
    files=(B_UC README.md *.py *.slurm *.sh geo base validacion malla.png comparacion_*.csv uc-*.log)
    for c in "$@"; do
        [[ $c =~ ^[ODGFTAB]_[0-9]+$ ]] || exit 2
        d=casos/$c
        exec {fd}>>"$d/.lock"
        flock -n "$fd" || { echo "Caso ocupado $c"; exit 2; }
        instantes=()
        for t in "$d"/0.*; do
            if [[ -s "$t/U" || -s "$t/U.gz" ]]; then instantes+=("$t"); fi
        done
        (( ${#instantes[@]}>0 )) || { echo "Falta reconstruir un instante en $c"; exit 2; }
        if [[ -d "$d/analisis" ]]; then files+=("$d/analisis"); fi
        files+=("$d"/{0,system,constant,caso.json,espejo.foam,trabajo.slurm,logs,postProcessing} "${instantes[@]}")
    done
else
    echo 'Usar resumen, reconstruir o entrega'; exit 2
fi
out=$modo-$id.tar.gz
[[ ! -e $out ]] || exit 2
tar -czf "$out" "${files[@]}"
gzip -t "$out"
sha256sum "$out"
ls -lh "$out"
