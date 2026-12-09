#!/bin/bash
#SBATCH --job-name=espejo-capas
#SBATCH --partition=512x1024
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=malla-%j.log

# Desde ~/Espejo_UC, enviar con sbatch piloto03.slurm
# Prueba de terminación de capas sobre la malla previa de piloto02.
# No ejecuta flujo. Para repetir, indicar un nombre nuevo como único argumento.
cd "${SLURM_SUBMIT_DIR:?Enviar desde Espejo_UC}" || exit 1
of=/usr/lib/openfoam/openfoam2412/etc/bashrc
[[ -r "$of" ]] || { echo "No se encuentra $of en $(hostname)"; exit 1; }
source "$of"
set -eo pipefail
[[ "${WM_PROJECT_VERSION#v}" == 2412 ]] || { echo 'Se necesita OpenCFD v2412.'; exit 1; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
id=${SLURM_JOB_ID:?}
nombre=${1:-piloto03}
[[ $# -le 1 && "$nombre" =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]] || { echo 'Usar un nombre simple de caso nuevo.'; exit 2; }
c="$PWD/casos/$nombre"
base="$PWD/casos/piloto02"
res="$PWD/resumen-$id.txt"
[[ -f crear.py && -f ejecutar_2412.sh && -d "$base/antes_capas/polyMesh" ]] || { echo 'Se requiere Espejo_UC con crear.py, ejecutar_2412.sh y casos/piloto02/antes_capas/polyMesh.'; exit 2; }
[[ ! -e "$c" && ! -L "$c" ]] || { echo "Ya existe $c. Se conservó intacto. Para repetir, usa otro nombre."; exit 2; }
trap 'rc=$?; echo "Prueba interrumpida (código $rc). Revisar las últimas líneas de malla-$id.log."; exit "$rc"' ERR
echo "Caso $nombre, trabajo $id en $(hostname), $(date)"
echo '1/3 Copia independiente de la malla de piloto02 antes de agregar capas'
python3 - "$base" "$c" "$id" <<'PY'
from pathlib import Path
import hashlib,json,re,shutil,sys
from crear import signature
base,c=map(Path,sys.argv[1:3])
idjob=sys.argv[3]
orig=signature(base)
if (base/'snap.ok').read_text().strip()!=orig or (base/'capas.ok').read_text().strip()!=orig:
    raise SystemExit('Las entradas de piloto02 cambiaron desde su mallado. Se detuvo la comparación.')
meta=json.loads((base/'caso.json').read_text())
if meta.get('firma_entradas_malla')!=orig:
    raise SystemExit('La firma de caso.json de piloto02 no coincide con los diccionarios.')
src=base/'antes_capas'
for p in ['0/U','0/k','0/omega','0/nut','0/p','polyMesh/points','polyMesh/faces',
          'polyMesh/owner','polyMesh/neighbour','polyMesh/boundary']:
    if not (src/p).is_file():raise SystemExit('Falta la entrada '+str(src/p))
# Copiar con archivos independientes. No se copia la malla final ni sus indicadores.
c.mkdir()
shutil.copytree(base/'system',c/'system')
shutil.copytree(base/'constant',c/'constant',ignore=shutil.ignore_patterns('polyMesh'))
shutil.copytree(src/'polyMesh',c/'constant/polyMesh',ignore=shutil.ignore_patterns('sets'))
shutil.copytree(src/'0',c/'0')
shutil.copy2(base/'medir_capas.py',c/'medir_capas.py')
(c/'espejo.foam').touch()
if signature(c)!=orig:raise SystemExit('La copia de las entradas difiere del original.')
u=(c/'0/U').read_text()
for key in ('lateralProximo','"espejo.*"'):
    if not re.search(re.escape(key)+r'\s*\{\s*type\s+noSlip\s*;',u):
        raise SystemExit('Revisar noSlip en '+key)
# El ajuste ya se hizo con snappyHexMeshDict. La etapa capas usa solo snappyCapas.
f=c/'system/snappyCapas'
old=f.read_text()
new,n=re.subn(r'(?m)^(\s*nBufferCellsNoExtrude\s+)0(\s*;)',r'\g<1>-1\2',old)
if n!=1:raise SystemExit('Se esperaba una única entrada nBufferCellsNoExtrude con valor 0.')
f.write_text(new)
sig=signature(c)
meta.update(nombre=c.name,openfoam='OpenCFD v2412',malla_de=None,
    base_antes_capas='piloto02/antes_capas',trabajo=idjob,firma_piloto02=orig,
    firma_entradas_malla=sig,estado_inicial='Sin resultados de flujo',
    variante='Prueba 03. Se reutiliza el ajuste de piloto02. Solo cambia la terminación en system/snappyCapas.',
    cambio_solo_snappyCapas={'nBufferCellsNoExtrude':[0,-1]})
meta['sha256_malla_previa']={f:hashlib.sha256((src/'polyMesh'/f).read_bytes()).hexdigest()
    for f in ('points','faces','owner','neighbour','boundary')}
(c/'caso.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
print(meta['variante'])
PY
pre="$c/logs/$id-base"
mkdir -p "$pre"
(
    cd "$c"
    foamDictionary system/snappyCapas > "$pre/diccionario.txt"
    grep -Eq 'nBufferCellsNoExtrude[[:space:]]+-1[[:space:]]*;' "$pre/diccionario.txt" || { echo 'Revisar el diccionario de capas'; exit 3; }
    checkMesh -constant > "$pre/estandar.log" 2>&1 || { tail -50 "$pre/estandar.log"; exit 3; }
    checkMesh -constant -meshQuality > "$pre/calidad.log" 2>&1 || { tail -50 "$pre/calidad.log"; exit 3; }
    for f in "$pre/estandar.log" "$pre/calidad.log"; do
        grep -q 'Mesh OK' "$f" || { tail -50 "$f"; exit 3; }
    done
    grep -E '^[[:space:]]*cells:|Mesh OK' "$pre/estandar.log"
)
# Registrar la malla ajustada reutilizada solo tras verificar los dos controles.
# ejecutar_2412.sh coteja esta firma completa antes de aplicar snappyCapas.
python3 - "$c" <<'PY'
import json,sys
from pathlib import Path
from crear import signature
c=Path(sys.argv[1])
s=signature(c)
if s!=json.loads((c/'caso.json').read_text())['firma_entradas_malla']:
    raise SystemExit('Cambiaron las entradas durante el control.')
with (c/'snap.ok').open('x') as f:f.write(s+'\n')
PY
echo '2/3 Aplicación de capas y controles estándar, de calidad y ampliado'
bash ejecutar_2412.sh capas "$nombre"
d="$c/logs/$id-capas"
echo '3/3 Cálculo por área y comparación con piloto02'
python3 "$c/medir_capas.py" "$c" > "$d/medicion.txt"
python3 - "$nombre" "$id" "$d" <<'PY' | tee "$res"
import re,sys
from pathlib import Path
name,job=sys.argv[1:3]
d=Path(sys.argv[3])
check=(d/'ampliada.log').read_text()
log=(d/'capas.log').read_text()
med=(d/'medicion.txt').read_text()
if not re.search(r'Mesh OK|Failed \d+ mesh checks?',check):raise SystemExit('Control ampliado incompleto.')
print('Caso',name,'| Trabajo',job,'| OpenCFD v2412 | Solo malla')
print('Misma malla inicial de piloto02. nBufferCellsNoExtrude pasa de 0 a -1.')
print('Controles estándar y de meshQualityDict aprobados. Resultado del control ampliado')
for s in check.splitlines():
    if re.search(r'^\s*cells:|Max aspect ratio|Mesh non-orthogonality Max|Max skewness|Cell determinant \(|\*\*\*|faces with concave angles between|Mesh OK|Failed .*mesh checks?',s):
        print(s)
print('Evolución de la extrusión')
attempts=[s for s in log.splitlines() if s.startswith('Extruding ')]
if attempts:
    print('Primera iteración',attempts[0])
    print('Última iteración',attempts[-1])
    if 'Removed extrusion at 0 faces' not in attempts[-1]:
        print('ATENCIÓN. Revisar el fin de las iteraciones de capas.')
for s in log.splitlines():
    if re.match(r'^(espejo|lateralProximo)\s+\d+\s+\d+\s+[\d.eE+-]+\s+[\d.eE+-]+\s+[\d.eE+-]+\s*$',s):
        print('Parche, caras, capas solicitadas, promedio, espesor (m), porcentaje',s)
print(med.strip())
curve=next(s.split() for s in med.splitlines() if s.startswith('curva '))
side=next(s.split() for s in med.splitlines() if s.startswith('lateral ') and not s.startswith('lateral local'))
print('\nComparación por área                         piloto02       '+name)
for label,old,new in [
    ('Curva con alguna capa','83.03%',curve[3]),('Curva con 12 capas o más','0.32%',curve[4]),
    ('Curva con d <= 12 micrómetros','0.57%',curve[7]),('Mediana de d en la curva (micrómetros)','130.08',curve[5]),
    ('Percentil 95 de d en la curva (micrómetros)','346.72',curve[6]),
    ('Pared lateral con alguna capa','100.00%',side[3])]:
    print('%-43s %10s %13s'%(label,old,new))
print('En piloto02 había 144520 celdas con determinante bajo y 54814 cóncavas tras añadir capas.')
if 'Mesh OK' not in check:print('ATENCIÓN. Persisten fallos en el control ampliado. Revisar antes de simular.')
print('FIN DEL DIAGNÓSTICO. No se lanzó el solver. Las distancias son geométricas y el y+ sigue pendiente.')
PY
echo "Resumen guardado en $res"
