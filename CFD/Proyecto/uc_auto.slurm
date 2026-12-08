#!/bin/bash
#SBATCH --job-name=espejo
#SBATCH --partition=512x1024
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=02:00:00
#SBATCH --mem=16G
#SBATCH --output=uc-%j.log

# Enviar desde ~/Espejo_UC. Compatible con los casos de Espejo_UC_v2506.
# Si la UC indica una ruta o un módulo específico, antes de sbatch se puede
# exportar FOAM_BASHRC=/ruta/etc/bashrc o FOAM_MODULE=nombre_del_modulo.
cd "${SLURM_SUBMIT_DIR:?Enviar desde Espejo_UC}" || exit 1
echo "Trabajo ${SLURM_JOB_ID:-local} | Nodo $(hostname) | Carpeta $PWD"
[[ -f ejecutar.sh ]] || { echo 'Falta ejecutar.sh. Enviar desde la carpeta Espejo_UC.'; exit 2; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
case "${1:-revisar}" in
    crear|resumen|pared) programa=$1; shift; exec python3 "$programa.py" "$@" ;;
esac

# Algunas instalaciones de OpenFOAM usan variables opcionales al cargar bashrc.
# Se comprueba el entorno antes de iniciar cualquier etapa del caso.
listo() {
    [[ ${WM_PROJECT_VERSION:-} =~ ^v?2506$ ]] &&
        command -v pimpleFoam >/dev/null && command -v foamDictionary >/dev/null &&
        command -v snappyHexMesh >/dev/null
}
if ! type module >/dev/null 2>&1; then
    for init in /etc/profile.d/modules.sh /etc/profile.d/lmod.sh /usr/share/Modules/init/bash /usr/share/lmod/lmod/init/bash; do
        [[ -r "$init" ]] || continue
        source "$init"
        type module >/dev/null 2>&1 && break
    done
fi
modulos=''
if type module >/dev/null 2>&1; then
    modulos=$(module -t avail 2>&1 | grep -i foam || :)
    echo 'Módulos con nombre relacionado con OpenFOAM'
    printf '%s\n' "${modulos:-Ninguno visible}"
else
    echo 'El comando module no está disponible en este nodo.'
fi

if [[ -n ${FOAM_BASHRC:-} && -n ${FOAM_MODULE:-} ]]; then
    echo 'Usar solo una de las variables FOAM_BASHRC y FOAM_MODULE.'; exit 2
fi
if [[ -n ${FOAM_BASHRC:-} ]]; then
    [[ -r "$FOAM_BASHRC" ]] || { echo "No se puede leer $FOAM_BASHRC"; exit 2; }
    echo "Cargando $FOAM_BASHRC"
    source "$FOAM_BASHRC"
elif [[ -n ${FOAM_MODULE:-} ]]; then
    echo "Cargando módulo $FOAM_MODULE"
    module load "$FOAM_MODULE" || exit 2
elif ! listo; then
    # Solo cargar automáticamente rutas de instalación conocidas o módulos
    # publicados por el clúster que indiquen explícitamente la versión 2506.
    shopt -s nullglob
    for rc in /usr/lib/openfoam/openfoam2506/etc/bashrc \
        /usr/lib/openfoam/*2506*/etc/bashrc /usr/local/lib/openfoam/*2506*/etc/bashrc \
        /opt/{openfoam,OpenFOAM,openFOAM,OPENFOAM}*2506*/etc/bashrc \
        /{opt,usr/local,apps,sw}/{openfoam,OpenFOAM}/*2506*/etc/bashrc \
        /usr/local/{openfoam,OpenFOAM}*2506*/etc/bashrc \
        "$HOME"/OpenFOAM/OpenFOAM-v2506/etc/bashrc; do
        [[ -f "$rc" && -r "$rc" ]] || continue
        echo "Comprobando $rc"
        if (source "$rc"; listo); then
            source "$rc"
            break
        fi
    done
    shopt -u nullglob
    if ! listo; then
        while IFS= read -r mod; do
            [[ -n "$mod" ]] || continue
            echo "Comprobando módulo $mod"
            if (module load "$mod" && listo); then
                module load "$mod" || exit 2
                break
            fi
        done < <(printf '%s\n' "$modulos" | sed -E 's/\(.*$//;s/^[[:space:]]+//;s/[[:space:]]+$//' |
                 grep -Ei '^[A-Za-z0-9_+./-]*foam[A-Za-z0-9_+./-]*2506([^0-9][A-Za-z0-9_+./-]*)?$' || :)
    fi
fi
echo "WM_PROJECT_VERSION=${WM_PROJECT_VERSION:-sin definir}"
echo "WM_PROJECT_DIR=${WM_PROJECT_DIR:-sin definir}"
for exe in pimpleFoam foamDictionary snappyHexMesh; do
    command -v "$exe" || echo "No se encontró $exe"
done
if ! listo; then
    echo 'No se pudo activar OpenCFD v2506. Diagnóstico del nodo de cálculo'
    ls -ld /usr/lib/openfoam /usr/lib/openfoam/* /usr/lib/openfoam/openfoam2506/etc/bashrc 2>&1
    echo 'Otros archivos de entorno visibles en rutas habituales'
    for raiz in /usr/lib/openfoam /opt /usr/local /apps /sw; do
        [[ -d "$raiz" ]] || continue
        find "$raiz" -maxdepth 6 -iname bashrc -ipath '*foam*/etc/bashrc' -print 2>/dev/null
    done
    echo 'Si están disponibles los módulos, consultar también module spider OpenFOAM.'
    if type module >/dev/null 2>&1; then module spider OpenFOAM 2>&1 | head -45; fi
    echo 'Se detuvo antes de ejecutar el caso. Guardar este log y el nombre del nodo.'
    exit 2
fi
cd "$SLURM_SUBMIT_DIR" || exit 2
if [[ ${1:-} == entorno ]]; then echo 'Entorno v2506 disponible.'; exit 0; fi
exec bash ejecutar.sh "$@"
