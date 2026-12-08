#!/bin/bash
#SBATCH --job-name=espejo-inicio
#SBATCH --partition=512x1024
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=flujo-%j.log

# Desde ~/Espejo_UC, enviar con sbatch arranque02.slurm
# Diagnóstico de arranque. No usar este transitorio para informar Cd ni validar la malla.
cd "${SLURM_SUBMIT_DIR:?Enviar con sbatch desde Espejo_UC}" || exit 1
of=/usr/lib/openfoam/openfoam2412/etc/bashrc
[[ -r "$of" ]] || { echo "No se encontró $of en $(hostname)"; exit 1; }
source "$of"
set -eo pipefail
[[ "${WM_PROJECT_VERSION#v}" == 2412 ]] || { echo 'Se requiere OpenCFD v2412.'; exit 1; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
id=${SLURM_JOB_ID:?}
root=$PWD
caseDir="$root/casos/arranque02_$id"
res="$root/resumen-flujo-$id.txt"
[[ ! -e "$caseDir" && ! -L "$caseDir" && ! -e "$res" ]] || { echo 'Ya existe el destino. Se conserva intacto.'; exit 2; }
: > "$res"
fallo() {
    rc=$?
    trap - ERR
    { echo "DIAGNÓSTICO INCOMPLETO (código $rc). Revisar flujo-$id.log."
      if [[ -s "$caseDir/solver.log" ]]; then
          grep -A12 -m1 'FOAM FATAL' "$caseDir/solver.log" || true
          tail -18 "$caseDir/solver.log"
      fi
    } | tee -a "$res"
    exit "$rc"
}
trap fallo ERR
command -v pimpleFoam
command -v checkMesh
echo "Trabajo $id en $(hostname). Inicio $(date). Caso $caseDir" | tee -a "$res"
python3 - "$caseDir" <<'PY'
from pathlib import Path
import sys,json,re,shutil
from crear import signature
c=Path(sys.argv[1])
src=c.parent/'piloto02'
if not (src/'capas.ok').is_file() or (src/'capas.ok').read_text().strip()!=signature(src):
    raise SystemExit('Revisar el caso piloto02 y su firma. Se requiere la malla original con capas.')
c.mkdir()
shutil.copytree(src/'system',c/'system')
shutil.copytree(src/'constant',c/'constant')
(c/'0').mkdir()
for f in ('U','p','k','omega','nut','nSurfaceLayers'):
    shutil.copy2(src/'0'/f,c/'0'/f)
(c/'espejo.foam').touch()
u=(c/'0/U').read_text()
for k in ('lateralProximo','"espejo.*"'):
    if not re.search(re.escape(k)+r'\s*\{\s*type\s+noSlip\s*;',u):
        raise SystemExit('Revisar noSlip en '+k)
# Con nextWrite, OpenFOAM se detiene en la primera escritura programada.
# La velocidad es la del caso original. Co y el paso de tiempo son adaptativos.
f=c/'system/controlDict'
s=f.read_text()
changes={'startFrom':'startTime','startTime':'0','stopAt':'nextWrite',
    'writeControl':'timeStep','writeInterval':'60','adjustTimeStep':'yes',
    'maxCo':'0.5','deltaT':'2e-7','maxDeltaT':'2e-5','writeFormat':'ascii',
    'writeCompression':'off','runTimeModifiable':'false'}
for k,v in changes.items():
    s,n=re.subn(r'(?m)^'+k+r'\s+[^;]+;',k+' '+v+';',s)
    if n!=1:raise SystemExit('Clave de control inesperada '+k)
if 'monitores' not in s:raise SystemExit('Falta la inclusión de los monitores.')
f.write_text(s)
mon=(c/'system/monitores').read_text()
if not re.search(r'\btype\s+yPlus\s*;',mon) or not re.search(r'useWallFunction\s+false\s*;',mon):
    raise SystemExit('Revisar el monitor yPlus de piloto02.')
(c/'diagnostico.json').write_text(json.dumps(dict(origen='piloto02',firma=signature(src),
  finalidad='Prueba de arranque sobre malla con observaciones. Resultados transitorios.',
  control=changes),indent=2,ensure_ascii=False)+'\n')
PY
cd "$caseDir"
for tipo in estandar calidad ampliada; do
    args=(-constant)
    case "$tipo" in
        calidad) args+=(-meshQuality);;
        ampliada) args+=(-allGeometry -allTopology);;
    esac
    checkMesh "${args[@]}" > "$tipo.log" 2>&1 || { tail -40 "$tipo.log" | tee -a "$res"; false; }
    echo "Control $tipo" | tee -a "$res"
    grep -E '^[[:space:]]*cells:|Mesh OK|Failed .*mesh checks?|\*\*\*' "$tipo.log" | tee -a "$res"
    if [[ "$tipo" != ampliada ]]; then
        grep -q 'Mesh OK' "$tipo.log" || { echo 'Control básico fallido.' | tee -a "$res"; false; }
    fi
done
# Aceptar solo para esta prueba los dos avisos ampliados ya localizados en piloto02.
python3 - <<'PY'
from pathlib import Path
import re
s=Path('ampliada.log').read_text()
if 'Mesh OK' not in s:
    errors=[x for x in s.splitlines() if '***' in x]
    if not ('Failed 2 mesh checks' in s and len(errors)==2 and
            all(any(k in x for x in errors) for k in ('Cells with small determinant','Concave cells'))):
        raise SystemExit('Aparecieron fallos distintos de los estudiados. Revisar ampliada.log.')
vol=re.search(r'Min volume\s*=\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)',s)
if not vol or float(vol[1])<=0:
    raise SystemExit('Revisar el volumen mínimo antes de ejecutar.')
PY
echo 'Solo diagnóstico de 60 pasos. Persisten observaciones de malla. El flujo se encuentra en el arranque.' | tee -a "$res"
pimpleFoam 2>&1 | tee solver.log
cat > evaluar.py <<'PY'
"""Mediciones de arranque en el espejo original. Solo Python estándar, OpenFOAM ASCII."""
from pathlib import Path
import math,re,sys,collections
from array import array
s=Path('solver.log').read_text(errors='replace')
num=r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?'
def found(rx):return re.findall(rx,s,re.M)
ts=found(r'^Time = ('+num+r')\s*$')
co=list(map(float,found(r'Courant Number mean:\s*\S+\s+max:\s*('+num+r')')))
dt=list(map(float,found(r'^deltaT\s*=\s*('+num+r')')))
print('Pasos registrados',len(ts),'| último tiempo (s)',ts[-1] if ts else 'sin datos')
if len(ts)!=60 or not found(r'^End\s*$'):raise SystemExit('El solver no completó los 60 pasos previstos. Revisar solver.log.')
if co:print('Courant máximo registrado %.5g | último máximo %.5g | objetivo adaptativo 0.5'%(max(co),co[-1]))
if dt:print('Último paso temporal %.5g s | mínimo %.5g s'%(dt[-1],min(dt)))
print('Avisos de acotación de campos (bounding)',len(found(r'^\s*bounding\s+')))
for name in ('Ux','Uy','Uz','p','k','omega'):
    x=found(r'Solving for '+name+r', Initial residual = (\S+), Final residual = (\S+), No Iterations (\d+)')
    if x:
        a,b,n=x[-1]
        if not all(math.isfinite(float(v)) for v in (a,b)):raise SystemExit('Residuo no finito en '+name)
        print('Última resolución de %-5s | residuo inicial %.3g | final %.3g | iteraciones %s'%(name,float(a),float(b),n))
for pat in (r'^time step continuity errors[^\n]*',r'^ExecutionTime = [^\n]*'):
    x=found(pat)
    if x:print(x[-1])
warn=found(r'^.*(?:FOAM Warning|FOAM WARNING|cannot find|Cannot find|Unknown function type).*$')
if warn:print('Revisar avisos en solver.log',len(warn),warn[-1][:160])
t=max((p for p in Path('.').iterdir() if p.is_dir() and re.fullmatch(num,p.name) and float(p.name)>0),key=lambda p:float(p.name),default=None)
if t is None or not math.isclose(float(t.name),float(ts[-1]),rel_tol=1e-6):raise SystemExit('Falta la escritura del último tiempo.')
print('Tiempo guardado',t.name,'s | U*t/D = %.4g para D = 0.20 m'%(41.67*float(t.name)/.2))
def dat(folder):
    files=sorted(Path('postProcessing',folder).glob('*/*.dat'))
    for f in files:
        lines=f.read_text(errors='replace').splitlines()
        values=[x for x in lines if x.strip() and not x.lstrip().startswith('#')]
        if values:yield lines,values[-1].split()
for lines,row in dat('arrastre'):
    heads=[x.lstrip('# ').split() for x in lines if re.match(r'^#\s*Time\s+',x)]
    if heads and 'Cd' in heads[-1] and len(row)>heads[-1].index('Cd'):
        print('Monitor de arrastre activo. Último Cd instantáneo de arranque',row[heads[-1].index('Cd')],'(no usar en resultados).')
        break
else:print('Aviso. No se identificó la columna Cd. Revisar postProcessing/arrastre.')
qi=next(dat('Qentrada'),None);qo=next(dat('Qsalida'),None)
if qi and qo and float(qi[1][0])==float(qo[1][0]):
    a,b=float(qi[1][-1]),float(qo[1][-1])
    print('Caudales con signo en t=%s s | entrada %.6g | salida %.6g m3/s'%(qi[1][0],a,b))
    if a:print('Desbalance relativo instantáneo %.5g %%'%(100*abs(a+b)/abs(a)))
else:print('Aviso. Revisar los monitores Qentrada y Qsalida.')
fields=[p for p in t.iterdir() if p.is_file() and p.name.split(':')[-1]=='yPlus']
if len(fields)!=1:raise SystemExit('Falta un campo yPlus identificable en '+str(t)+'. Revisar monitores y solver.log.')
pm=Path('constant/polyMesh')
def scalar(s,name,n):
    m=re.search(r'(?m)^\s*"?'+re.escape(name)+r'"?\s*\{([^{}]*)\}',s)
    if not m:raise ValueError('Falta el parche '+name)
    u=re.search(r'\bvalue\s+uniform\s+([^;]+);',m[1])
    if u:v=[float(u[1])]*n
    else:
        z=re.search(r'\bvalue\s+nonuniform\s+(?:List<scalar>\s+)?(\d+)\s*\((.*?)\)\s*;',m[1],re.S)
        if not z or int(z[1])!=n:raise ValueError('Campo no reconocido en '+name)
        v=list(map(float,z[2].split()))
    if len(v)!=n or any(x<0 or not math.isfinite(x) for x in v):raise ValueError('Valores de pared inválidos en '+name)
    return v
def boundary(f):return f.read_text().split('boundaryField',1)[1]
y=boundary(fields[0]);layers=boundary(Path('0/nSurfaceLayers'))
targets={}
for name,body in re.findall(r'(?m)^\s*(espejo|lateralProximo)\s*\{([^{}]*)\}',(pm/'boundary').read_text()):
    n=int(re.search(r'nFaces\s+(\d+)',body)[1]);i=int(re.search(r'startFace\s+(\d+)',body)[1])
    for j,(v,l) in enumerate(zip(scalar(y,name,n),scalar(layers,name,n))):
        targets[i+j]=(name,v,int(l))
def raw(f):
    b=(pm/f).read_bytes()
    if not re.search(rb'format\s+ascii;',b[:1800]):raise ValueError('Se requiere malla ASCII')
    m=re.search(rb'\n\s*(\d+)\s*\(',b)
    return int(m[1]),b[m.end():b.rindex(b')')]
np,b=raw('points')
p=array('d',map(float,b.replace(b'(',b' ').replace(b')',b' ').split()))
if len(p)!=3*np:raise ValueError('Número de puntos')
nf,b=raw('faces')
g=collections.defaultdict(list)
for i,m in enumerate(re.finditer(rb'(\d+)\s*\(([^()]*)\)',b)):
    if i not in targets:continue
    name,v,l=targets.pop(i)
    q=[p[3*k:3*k+3] for k in map(int,m[2].split())]
    if len(q)!=int(m[1]):raise ValueError('Cara incompleta')
    x=sum(a[0] for a in q)/len(q)
    ax=ay=az=0.
    for a,h in zip(q,q[1:]+q[:1]):
        ax+=a[1]*h[2]-a[2]*h[1];ay+=a[2]*h[0]-a[0]*h[2];az+=a[0]*h[1]-a[1]*h[0]
    mag=math.sqrt(ax*ax+ay*ay+az*az);area=mag/2
    if area<=0:raise ValueError('Área nula')
    g[name].append((v,area))
    if name=='espejo':
        zone='plana' if abs(x)<1e-4 and ax/mag<-.8 else 'curva'
        g[zone].append((v,area))
        if zone=='curva':g['curva '+('sin capas' if not l else '1 a 11 capas' if l<12 else '12 o más capas')].append((v,area))
if targets or not {'espejo','curva','plana','lateralProximo'}<=g.keys():raise ValueError('Faltan caras o zonas de pared')
print('y+ de arranque ponderado por área. Los porcentajes se calculan dentro de cada fila.')
print('Zona                   área m2     mediana       p95      máximo     <=2     >30')
for key in ['espejo','curva','plana','lateralProximo','curva sin capas','curva 1 a 11 capas','curva 12 o más capas']:
    if key not in g:continue
    rr=sorted(g[key]);total=sum(a for _,a in rr)
    def quant(f):
        c=0
        for v,a in rr:
            c+=a
            if c>=f*total:return v
    print('%-22s %8.5f %10.3g %10.3g %10.3g %6.2f%% %6.2f%%'%(key,total,quant(.5),quant(.95),rr[-1][0],
          100*sum(a for v,a in rr if v<=2)/total,100*sum(a for v,a in rr if v>30)/total))
if max(v for v,a in g['espejo'])==0:raise SystemExit('El campo yPlus es nulo en todo el espejo. Revisar su cálculo.')
print('FIN DEL ARRANQUE. La calidad ampliada, la resolución de pared y la convergencia física siguen pendientes.')
PY
python3 evaluar.py | tee -a "$res"
echo "Resumen guardado en $res"
