#!/bin/bash
#SBATCH --job-name=espejo-B
#SBATCH --partition=512x1024
#SBATCH --nodes=1
#SBATCH --ntasks=8
#SBATCH --cpus-per-task=1
#SBATCH --mem=12G
#SBATCH --time=09:00:00
#SBATCH --output=uc-%j.log

cd "${SLURM_SUBMIT_DIR:?Enviar con sbatch desde Espejo100k}" || exit 1
root=$PWD
id=${SLURM_JOB_ID:?}
n=${SLURM_NTASKS:?}
of=${FOAM_UC:-/usr/lib/openfoam/openfoam2412/etc/bashrc}
[[ -r "$of" ]] || { echo "No se encuentra $of en $(hostname)"; exit 1; }
source "$of"
set -eo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
[[ "${WM_PROJECT_VERSION#v}" == 2412 && $n == 8 ]] || { echo 'Usar OpenCFD v2412 y ocho tareas.'; exit 2; }
if ! command -v mpirun >/dev/null && [[ -x /usr/lib64/openmpi/bin/mpirun ]]; then export PATH="/usr/lib64/openmpi/bin:$PATH"; fi
stage=preparacion
trap 'rc=$?; echo "INCOMPLETO en $stage (salida $rc). Carpeta $PWD. Revisar uc-$id.log y logs/."; exit "$rc"' ERR
echo "Trabajo $id en $(hostname) con $n CPU. $(date). Destino $root"
df -h .
for f in python3 mpirun checkMesh decomposePar pimpleFoam reconstructPar foamDictionary; do command -v "$f"; done
mkdir -p casos
tag=${1:?Indicar la referencia, por ejemplo O_969200}
runlog() {
    stage=$1; shift
    echo "$(date +%T) $stage"
    "$@" >"logs/$stage.log" 2>&1 || { tail -60 "logs/$stage.log"; return 1; }
}
if [[ $tag == retomar ]]; then
    [[ $2 =~ ^B_[0-9]+$ ]] || exit 2
    cd "casos/$2"
    exec 9>>.lock
    flock -n 9
    python3 "$root/reinicio.py" "$n" "${3:-0.30}" "$id"
    start=reinicio
else
    [[ $tag =~ ^[ODGFT]_[0-9]+$ ]] || { echo 'Se requiere la referencia original, por ejemplo O_969200.'; exit 2; }
    c="casos/B_$id"
    [[ ! -e "$c" ]] || { echo 'Ya existe el caso.'; exit 2; }
    stage=mallado
    bash B_UC/mallar.sh "$tag" "$c"
    cd "$c"
    exec 9>>.lock
    flock -n 9
    cp "$0" trabajo.slurm
    mkdir -p logs
    runlog dividir decomposePar -time 0
    start=nuevo
fi
echo "$id $start $(date)" >> ejecuciones.txt
cp system/controlDict "logs/controlDict-$id"
stage=flujo
echo "Inicio pimpleFoam en $PWD. $(date)"
python3 "$root/correr.py" "$n" "$id"
stage=resultado
python3 "$root/tabla.py" --caso "$PWD" --exigir-fin
runlog "reconstruir-$id" reconstructPar -latestTime
stage=pared
python3 "$root/pared.py" > "logs/pared-$id.txt"
cat "logs/pared-$id.txt"
stage=comparacion
python3 "$root/B_UC/comparar.py" "$PWD"
echo "FIN $PWD $(date). Revisar malla, balance, y+, fuerzas y evolución temporal."
