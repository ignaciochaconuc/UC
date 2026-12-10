"""Crea B desde las entradas del caso de referencia. No copia sus campos calculados."""
import hashlib,json,re,shutil,sys
from pathlib import Path as P
ref,out=map(P,sys.argv[1:3])
src=P(__file__).resolve().with_name('B.stl')
if hashlib.sha256(src.read_bytes()).hexdigest()!='ad388de94439b11b44976d3267bb8fa9c77d08791d2e095516aa2c355bc21d60':
    raise SystemExit('El STL difiere del B seleccionado.')
m=json.loads((ref/'caso.json').read_text())
if m['geometria']!='O' or m['procesos']!=8 or not re.fullmatch(r'[ODGFT]_\d+',ref.name):
    raise SystemExit('Indicar un caso original, por ejemplo O_969200')
u=(ref/'0/U').read_text()
if not re.search(r'lateralProximo\s*\{\s*type\s+noSlip\s*;',u):
    raise SystemExit('Revisar pared lateral')
f=(ref/'system/controlDict').read_text()
for key,target in [('startTime',0.),('endTime',.30),('maxCo',m['maxCo']),('writeInterval',.01)]:
    if float(re.search(r'(?m)^'+key+r'\s+([^;]+);',f)[1])!=target:raise SystemExit('Revisar '+key)
mon=(ref/'system/monitores').read_text()
if not re.search(r'Aref\s+0\.03140331153\s*;',mon) or not re.search(r'timeStart\s+0\.20\s*;',mon):
    raise SystemExit('Revisar área de referencia o inicio del promedio')
out.mkdir(parents=True,exist_ok=False)
for p in ['logs','0','constant/triSurface']:(out/p).mkdir(parents=True)
for name in ('U','p','k','omega','nut'):shutil.copy2(ref/'0'/name,out/'0'/name)
for name in ('transportProperties','turbulenceProperties'):shutil.copy2(ref/'constant'/name,out/'constant'/name)
shutil.copytree(ref/'system',out/'system')
(out/'system/controlDict').write_text(f.replace('writeCompression on;','writeCompression off;'))
(out/'espejo.foam').touch()
# Unificar el nombre de la única región del STL sin cambiar vértices ni normales.
s=src.read_text()
s=re.sub(r'(?m)^(solid|endsolid)[^\n]*',r'\1 espejo',s)
(out/'constant/triSurface/espejo.stl').write_text(s)
for k in ['celdas_con_capas','celdas_finales']:m.pop(k,None)
m.update(caso='B',geometria='B',referencia=ref.name,area_comun_m2=.03140331153,area_propia_m2=.01884198691797706,stl_git='87ef9a6c5eba3d7d0db31bb821844aa09fb116d1')
(out/'caso.json').write_text(json.dumps(m,indent=2)+'\n')
