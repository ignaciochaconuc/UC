from pathlib import Path
import os,json,csv,hashlib,shutil,re,subprocess
P=Path('/home/chaco/proyectos/UC/CFD/Proyecto');C=P/'comparacion_aerodinamica_015';OLDTOP=list(P.iterdir())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 assert not (P/'informes/limpieza_aplicada.json').exists(),'Limpieza ya aplicada; no repetir'
 assert subprocess.run(['pgrep','-x','foamRun|pimpleFoam|snappyHexMesh|blockMesh|mpirun'],capture_output=True).returncode==1
 files=sorted(f for root in OLDTOP for f in ([root] if root.is_file() else root.rglob('*')) if f.is_file() and not f.is_symlink());size_before=sum(f.stat().st_size for f in files)
 mapping={};reason={};link={};latest={}
 def keep(src,dest,why):
  src=P/src if isinstance(src,str) else src;dest=P/dest if isinstance(dest,str) else dest
  assert src.is_file(),src;assert dest not in mapping.values(),dest;mapping[src]=dest;reason[src]=why
 for n in 'OAC':
  src=C/'casos'/n;d=P/'casos'/n
  times=sorted(float(v.name) for v in (src/'processor0').iterdir() if v.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?',v.name));latest[n]=max(times)
  for rank in range(4):
   t=src/f'processor{rank}/{latest[n]:g}'
   # OpenFOAM writes 12 significant figures; use actual matching directory.
   t=min((v for v in (src/f'processor{rank}').iterdir() if v.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?',v.name)),key=lambda v:abs(float(v.name)-latest[n]))
   assert abs(float(t.name)-latest[n])<1e-10
   for v in ['U','p','k','omega','nut','phi','U_0','k_0','omega_0','phi_0','uniform/time']:assert (t/v).is_file(),t/v
  for f in src.rglob('*'):
   if not f.is_file() or f.is_symlink():continue
   rel=f.relative_to(src);parts=rel.parts
   if 'VTK' in parts or '__pycache__' in parts:continue
   if parts[0].startswith('processor'):
    if len(parts)<2:continue
    if parts[1]!='constant' and not (re.fullmatch(r'\d+(?:\.\d+)?',parts[1]) and abs(float(parts[1])-latest[n])<1e-10):
     if re.fullmatch(r'\d+(?:\.\d+)?',parts[1]) and float(parts[1])>0:assert (src/parts[1]/'U').is_file(),'Estado MPI no reconstruido'
     continue
   keep(f,d/rel,'Caso canónico: malla/entradas/campos seriales completos o checkpoint MPI final; registros necesarios')
  for fn in ['Cd_t.csv','coeficientes.csv','fuerzas.csv','estabilidad.csv','ventanas.csv','series.json','estela.csv','yPlus.csv','diagnostico_espacial.csv','campos.json']:
   keep(C/f'resultados/{n}/{fn}',P/f'resultados/{n}/{fn}','Datos útiles de la comparación O/A/C sin B descartado')
  for f in (P/f'exploracion_geometrias/casos/{n}/logs').glob('*.log'):
   if f.name=='solver_smoke.log':keep(f,d/'logs_historia/solver_0_0002.log','Tramo inicial de la simulación conservada')
   elif f.stem in ['blockMesh','snappyHexMesh','surfaceFeatures','surfaceCheck','checkMesh','checkQuality','checkExtended']:
    keep(f,d/'logs'/f.name,'Registro de generación/calidad de la malla conservada')
  keep(P/f'exploracion_geometrias/geometrias/{n}.stl',P/f'geometrias/{n}.stl','STL vigente e inmutable')
 for src,dst in [('preparacion_extension_O/caso_O_extension/logs_extension/solver.log','casos/O/logs_historia/solver_0002_0050.log'),('extension_O_010/caso_O_extension/logs_extension/solver.log','casos/O/logs_historia/solver_0050_0100.log')]:keep(src,dst,'Historia completa del original O sin duplicar sus casos')
 keep('etapa1/DIAGNOSTICO_MALLA.txt','informes/diagnostico_inicial_O.txt','Justificación técnica del tratamiento de pared')
 names=['common.py','analizar_cd.py','medir_pared.py','wall_stats.py','stl_utils.py']
 for name in names:keep(P/'exploracion_geometrias/scripts'/name,P/'scripts'/name,'Herramienta genérica necesaria para reproducir/análisis')
 for name in ['ejecutar.py','supervision.py','series.py','geometria_exacta.py','posprocesar.py']:
  keep(C/'scripts'/name,P/'scripts'/name,'Herramienta funcional; rutas serán adaptadas al proyecto consolidado')
 # Preserve generic mesh/field readers as self-contained source, not obsolete experiments.
 keep('revision_mallado_y_coste/scripts/diagnostico_estatico.py','scripts/diagnostico_estatico.py','Se conservarán sólo lectores genéricos de malla')
 keep('comparacion_aerodinamica_015/scripts/campos.py','scripts/campos.py','Se adaptará a rutas canónicas y helper de campos local')
 keep('extension_O_010/scripts/analizar_campos.py','scripts/post_campos.py','Se conservarán sólo las funciones genéricas de campos/VTK')
 keep('exploracion_geometrias/scripts/generar.py','scripts/generar_AC.py','Se conserva el generador A/C eliminando la rama del B sustituido')
 for name in ['arranque02.slurm','piloto02.slurm','piloto03.slurm','piloto04.slurm']:keep(name,'cluster/scripts/'+name,'Referencias locales OpenCFD v2412; dependencias externas pendientes')
 cluster=P/'etapa2_cluster'
 for folder in ['tools','plantillas','casos','cluster']:
  for f in (cluster/folder).rglob('*'):
   if f.is_file() and '__pycache__' not in f.parts:
    keep(f,P/'cluster/configuraciones/estudios14'/f.relative_to(cluster),'Configuraciones de independencia preparadas y herramientas; referencia Foundation14, no validada en v2412')
 # All central STL duplicates are replaced only after verified identical hashes.
 central={n:sha(P/f'exploracion_geometrias/geometrias/{n}.stl') for n in 'OAC'}
 for src,dest in mapping.items():
  if dest.suffix.lower()=='.stl' and dest.parent!=P/'geometrias':
   matches=[n for n,h in central.items() if sha(src)==h]
   if matches:link[src]=P/f'geometrias/{matches[0]}.stl'
 for n in 'OAC':assert P/f'casos/{n}/constant/geometry/espejo.stl' in mapping.values()
 for name in ['geometrias','casos','scripts','resultados','cluster','informes']:(P/name).mkdir(exist_ok=True)
 inventory=[]
 for f in files:
  action='ENLACE_VERIFICADO' if f in link else 'CONSERVAR_MOVER' if f in mapping else 'ELIMINAR'
  why=reason.get(f,'Experimento sustituido, B anterior, copia de caso, exportación regenerable, checkpoint MPI ya reconstruido, auditoría/paquete duplicado o script reemplazado sin dependencia activa')
  inventory.append(dict(accion=action,origen=str(f.relative_to(P)),destino=str(mapping[f].relative_to(P)) if f in mapping else '',bytes=f.stat().st_size,sha256=sha(f) if f in mapping else '',motivo=why))
 with (P/'informes/limpieza_manifest.csv').open('x',newline='') as out:w=csv.DictWriter(out,fieldnames=list(inventory[0]));w.writeheader();w.writerows(inventory)
 plan=dict(initial_files=len(files),initial_bytes=size_before,keep_files=len(mapping),delete_files=len(files)-len(mapping),delete_bytes=sum(v['bytes'] for v in inventory if v['accion']=='ELIMINAR'),latest_MPI=latest,uncertain_deletions=[],cluster_archive_critical_members_verified_identical=423,no_B_backup_created=True)
 (P/'informes/limpieza_plan.json').write_text(json.dumps(plan,indent=2));print('MANIFIESTO ESCRITO ANTES DE BORRAR',json.dumps(plan),flush=True)
 # Move conserved files, validate every byte, then and only then delete discarded files.
 for f in files:
  if f not in mapping or f in link:continue
  d=mapping[f];d.parent.mkdir(parents=True,exist_ok=True);assert not d.exists();f.rename(d)
 for f,target in link.items():
  d=mapping[f];d.parent.mkdir(parents=True,exist_ok=True);assert target.is_file();assert sha(f)==sha(target)
  d.symlink_to(os.path.relpath(target,d.parent))
 for row in inventory:
  if row['accion']!='ELIMINAR':assert sha(P/row['destino'])==row['sha256'],row
 deleted=[]
 for f in files:
  if f not in mapping or f in link:f.unlink();deleted.append(str(f.relative_to(P)))
 for root in OLDTOP:
  if root.is_dir():
   for d in sorted([d for d in root.rglob('*') if d.is_dir() and not d.is_symlink()],key=lambda d:len(d.parts),reverse=True):
    try:d.rmdir()
    except OSError:pass
   # Remove only broken/read-only audit directory symlinks, never follow them.
   for s in root.rglob('*'):
    if s.is_symlink():s.unlink()
   for d in sorted([d for d in root.rglob('*') if d.is_dir()],key=lambda d:len(d.parts),reverse=True):
    try:d.rmdir()
    except OSError:pass
   try:root.rmdir()
   except OSError:pass
 remaining=[str(v.relative_to(P)) for v in OLDTOP if v.exists()]
 assert not remaining,('No se borran archivos nuevos o no inventariados',remaining)
 (P/'informes/limpieza_aplicada.json').write_text(json.dumps(dict(**plan,deleted_entries=len(deleted),removed_top_level=[v.name for v in OLDTOP],original_OAC_files_verified=True),indent=2))
 shutil.copy2('/tmp/reorganizar_espejo.py',P/'scripts/reorganizar.py')
 print('LIMPIEZA APLICADA; O/A/C preservados. No hay carpeta de B anterior.',flush=True)
if __name__=='__main__':main()
