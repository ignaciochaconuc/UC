from pathlib import Path
import json,hashlib,ast,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,d):(ROOT/p).write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
def main():
 originals=json.loads((ROOT/'auditoria/originales_sha256.json').read_text());bad=[name for name,d in originals.items() if not Path(name).is_file() or sha(Path(name))!=d];assert not bad,bad
 inputs=json.loads((ROOT/'auditoria/entradas_copia_sha256.json').read_text());assert all(sha(ROOT/'caso_B'/name)==v for name,v in inputs.items())
 main=json.loads((ROOT/'auditoria/ejecucion.json').read_text());extra=json.loads((ROOT/'auditoria/extra_recursos.json').read_text());assert main['wall_seconds']<300 and extra[-1]['elapsed_since_mesh_start_s']<300
 records=main['commands']+extra;assert all(r.get('reason') is None and r['returncode']==0 for r in records);peak=max(r['peak_aggregate_RSS_MiB'] for r in records);assert peak<4096
 allowed={'foamDictionary','blockMesh','snappyHexMesh','checkMesh','foamToVTK','/usr/bin/python3'};assert all(r['command'][0] in allowed for r in main['commands'])
 assert sum(r['command'][0]=='snappyHexMesh' for r in main['commands'])==1
 pilot=ROOT/'piloto_preparado';case=pilot/'casos/B'
 expected=json.loads((pilot/'auditoria/copias_sha256.json').read_text())['B'];assert all(sha(case/name)==v for name,v in expected.items())
 for f in (ROOT/'caso_B/constant/polyMesh').rglob('*'):
  if f.is_file():assert sha(f)==sha(case/'constant/polyMesh'/f.relative_to(ROOT/'caso_B/constant/polyMesh'))
 assert not (pilot/'auditoria/AUTORIZACION_CFD.json').exists()
 assert json.loads((pilot/'auditoria/AUTORIZACION_CFD_PENDIENTE.json').read_text())['CFD_authorized'] is False
 assert not list(case.glob('processor*')) and not list(case.glob('logs_*'))
 assert not any(p.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?',p.name) and float(p.name)>0 for p in case.iterdir())
 assert subprocess.run(['pgrep','-x','foamRun|pimpleFoam|snappyHexMesh|blockMesh|checkMesh|foamToVTK'],capture_output=True).returncode==1
 for script in ROOT.rglob('*.py'):ast.parse(script.read_text(),str(script))
 result=json.loads((ROOT/'resultados/comparacion.json').read_text());state=dict(mesh_cells=result['new']['quality']['cells'],mesh_generation_trials=1,CFD_executed=False,CFD_authorized=False,cluster_used=False,physical_STL_unchanged=True,originals_intact=True,mesh_main_s=main['wall_seconds'],all_geometric_processes_finished_within_s=extra[-1]['elapsed_since_mesh_start_s'],peak_RSS_MiB=peak,mesh_status='CANDIDATA_A_PILOTO_EXPLORATORIO_CON_ADVERTENCIAS_NO_EQUIVALENCIA_CFD',pilot_status='PREPARADO_PENDIENTE_AUTORIZACION_NO_EJECUTADO',recommendation=result['recommendation'])
 save('resultados/ESTADO_FINAL.json',state);save('caso_B/ESTADO.json',state);save('piloto_preparado/casos/B/ESTADO.json',dict(status='PREPARADO_NO_EJECUTADO',CFD_authorized=False,physical_time_s=0,mesh_cells=state['mesh_cells']))
 audit=dict(original_files_checked=len(originals),original_changed=bad,protected_mesh_inputs_checked=len(inputs),pilot_input_files_checked=len(expected),pilot_mesh_identical_to_new=True,CFD_executed=False,pilot_authorization_absent=True,all_commands_returncode_zero=True,no_OpenFOAM_processes_remaining=True,mesh_trials=1,physical_STL_unchanged=True,mesh_validation_within_300s=True,aggregate_RSS_below_4GiB=True)
 save('auditoria/verificacion_final.json',audit)
 for doc in ROOT.rglob('*.md'):
  for target in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
   if not target.startswith(('https:','http:')):assert (doc.parent/target).exists(),(str(doc),target)
 print(json.dumps(audit,indent=2),flush=True)
 manifest=ROOT/'auditoria/manifest.sha256'
 with manifest.open('w') as out:
  for f in sorted(ROOT.rglob('*')):
   if f.is_file() and f!=manifest and '__pycache__' not in f.parts:out.write(f'{sha(f)}  {f.relative_to(ROOT)}\n')
if __name__=='__main__':main()
