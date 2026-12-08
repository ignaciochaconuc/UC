#!/usr/bin/env python3
"""Copia independiente de O y su historia temporal/MPI; nunca ejecuta CFD."""
from pathlib import Path
import json,re,shutil,hashlib,csv,os
import numpy as np
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent;SOURCE=PROJECT/'exploracion_geometrias/casos/O'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 review=json.loads((ROOT/'resultados/revision_mallas.json').read_text());q=review['O']['quality']
 assert q['standard_pass'] and q['configured_pass'] and q['volumes_pass'] and q['face_tets_pass'] and q['pyramids_pass']
 assert all(v['finite'] for v in review['O']['field_stats'].values())
 c=ROOT/'caso_O_extension';c.mkdir(exist_ok=False)
 for name in ['0','0.002','constant','system','postProcessing']:shutil.copytree(SOURCE/name,c/name)
 for i in range(4):
  source=SOURCE/f'processor{i}';dest=c/f'processor{i}';dest.mkdir()
  for name in ['0','0.002','constant']:shutil.copytree(source/name,dest/name)
 shutil.copy2(SOURCE/'espejo.foam',c/'espejo.foam')
 snapshot=(SOURCE/'0.002/uniform/time').read_text();dt=float(re.search(r'(?m)^deltaT\s+([^;]+)',snapshot)[1]);last=float(re.search(r'(?m)^value\s+([^;]+)',snapshot)[1]);assert abs(last-.002)<1e-14
 before=(c/'system/controlDict').read_text();after=before
 for key,value in [('startTime','0.002'),('endTime','0.05'),('deltaT',format(dt,'.12g')),('writeInterval','0.005')]:
  after,count=re.subn(r'(?m)^'+key+r'\s+[^;]+;',key+' '+value+';',after);assert count==1,key
 (c/'system/controlDict').write_text(after)
 import difflib
 (ROOT/'auditoria/controlDict_extension.diff').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='O_fuente/controlDict',tofile='O_extension/controlDict')))
 hashes={}
 for folder in ['0','0.002','constant',*[f'processor{i}' for i in range(4)],'postProcessing']:
  for p in (SOURCE/folder).rglob('*'):
   if p.is_file():
    rel=p.relative_to(SOURCE);target=c/rel;assert p.read_bytes()==target.read_bytes(),str(rel);hashes[str(rel)]=sha(target)
 for f in ['U','k','omega','phi']:
  for prefix in [Path(''),*[Path(f'processor{i}') for i in range(4)]]:
   for name in [f,f+'_0']:assert (c/prefix/'0.002'/name).is_file(),str(prefix/name)
 for i in range(4):
  text=(c/f'processor{i}/0.002/uniform/time').read_text();assert abs(float(re.search(r'(?m)^value\s+([^;]+)',text)[1])-last)<1e-14
 for file in (SOURCE/'system').iterdir():
  if file.is_file() and file.name!='controlDict':assert file.read_bytes()==(c/'system'/file.name).read_bytes()
 (ROOT/'auditoria/copia_O_sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
 ex=list(csv.DictReader((PROJECT/'exploracion_geometrias/resultados/O/execution.csv').open()));t=np.array([float(v['time_s']) for v in ex]);wall=np.array([float(v['clock_s']) for v in ex]);cpu=np.array([float(v['CPU_s']) for v in ex]);smoke=review['O']['smoke']
 slopes={str(n):float(np.polyfit(t[-n:],wall[-n:],1)[0]) for n in [20,40,80,120]};late=float(np.median(list(slopes.values())));full=smoke['wall_seconds']/last;additional=.05-last
 ranges=dict(late_seconds=late*additional,full_average_seconds=full*additional,planning_upper_seconds=1.5*max(late,full)*additional)
 checkpoint_bytes=sum(p.stat().st_size for root in [c/'0.002',*[c/f'processor{i}/0.002' for i in range(4)]] for p in root.rglob('*') if p.is_file())
 mem={k:int(v) for k,v in re.findall(r'^(MemTotal|MemAvailable):\s+(\d+)',Path('/proc/meminfo').read_text(),re.M)}
 policy=dict(start_s=.002,target_s=.05,mpi_ranks=4,max_wall_seconds=2100,request_stop_at_wall_seconds=2070,max_aggregate_RSS_GiB=4,request_stop_RSS_GiB=3.8,min_available_RAM_GiB=3,min_disk_free_GiB=.5,preflight_disk_free_GiB=1,
  target_maxCo=.5,hard_Co=1.,persistent_Co=.7,persistent_Co_steps=5,min_deltaT_s=1e-7,min_deltaT_steps=20,
  last_p_final_limit=1e-5,last_other_final_limit=1e-6,residual_bad_steps=10,continuity_global_limit=1e-4,continuity_bad_steps=10,bounding_bad_steps=20,
  Cd_absolute_limit=10.,Cd_jump_limit=5.,Cd_bad_samples=5,force_coefficient_consistency_limit=1e-3,force_consistency_bad_samples=5,
  force_data_grace_wall_s=60,force_data_max_physical_gap_s=.001,review_times_s=[.01,.02,.035,.05],checkpoint_interval_s=.005,
  note='Umbrales de supervisión exploratoria propuestos; no son criterios de validación física ni de convergencia estadística. No cambiar automáticamente maxCo ni tolerancias.')
 (ROOT/'resultados/politica_parada.json').write_text(json.dumps(policy,indent=2)+'\n')
 costs=dict(source_case=str(SOURCE.resolve()),start_s=last,target_s=.05,additional_s=additional,mesh_cells=q['cells'],last_deltaT_s=dt,additional_steps_if_dt_constant=additional/dt,
  late_slopes_wall_per_physical_second=slopes,range_seconds=ranges,observed_RSS_MiB=smoke['peak_RSS_MiB'],RAM_kB=mem,logical_CPUs=os.cpu_count(),disk_free_GiB=shutil.disk_usage(ROOT).free/1024**3,
  one_checkpoint_serial_and_MPI_MiB=checkpoint_bytes/1024**2,ten_new_checkpoints_MiB=10*checkpoint_bytes/1024**2,
  estimated_postprocessing_seconds=120,hard_solver_budget_minutes=35,full_run_budget_including_postprocessing_minutes=37,CFD_executed=False,
  limitation='Mismo piloto de 0.002 s: no hay datos nuevos de rendimiento. Extrapolación revisada, no medición de una extensión ni promesa de alcanzar el objetivo.')
 (ROOT/'resultados/coste_actualizado.json').write_text(json.dumps(costs,indent=2)+'\n')
 state=dict(status='PREPARADA_PENDIENTE_AUTORIZACION_CFD',source_case=str(SOURCE.resolve()),restart_from_s=last,endTime_s=.05,mesh_unchanged=True,physics_unchanged=True,numerical_schemes_unchanged=True,history_U_k_omega_phi_preserved=True,MPI_partitions_preserved=4,original_data_preserved=True,CFD_executed=False)
 (c/'ESTADO.json').write_text(json.dumps(state,indent=2)+'\n');print(json.dumps(state,indent=2));print(json.dumps(costs,indent=2))
if __name__=='__main__':main()
