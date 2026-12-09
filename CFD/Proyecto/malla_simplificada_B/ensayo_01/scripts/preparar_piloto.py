from pathlib import Path
import json,shutil,re,hashlib
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 q=json.loads((ROOT/'resultados/malla_y_capas.json').read_text())['quality']
 assert all(q[k] for k in ['standard_pass','configured_pass','face_tets_pass','volumes_pass','pyramids_pass'])
 assert all('Concave cells' in s for s in q['extended_flags'])
 p=ROOT/'piloto_preparado';p.mkdir(exist_ok=False)
 for n in ['casos','scripts','resultados','auditoria']:(p/n).mkdir()
 c=p/'casos/B';c.mkdir();(c/'0').mkdir()
 for n in ['constant','system']:shutil.copytree(ROOT/'caso_B'/n,c/n)
 for n in ['U','p','k','omega','nut']:shutil.copy2(ROOT/'caso_B/0'/n,c/'0'/n)
 t=(c/'system/controlDict').read_text()
 for k,v in [('startTime','0'),('startFrom','latestTime'),('endTime','0.002'),('deltaT','2e-07'),('writeInterval','0.002'),('stopAt','endTime')]:t,count=re.subn(r'(?m)^'+k+r'\s+[^;]+;',f'{k} {v};',t);assert count==1
 (c/'system/controlDict').write_text(t);(c/'espejo.foam').touch()
 source=PROJECT/'comparacion_aerodinamica_015'
 for n in ['ejecutar.py','supervision.py']:shutil.copy2(source/'scripts'/n,p/'scripts'/n)
 runner=(p/'scripts/ejecutar.py').read_text();needle=" assert os.environ.get('WM_PROJECT_VERSION')=='14','Requiere Foundation 14 local'"
 gate=" a=ROOT/'auditoria/AUTORIZACION_CFD.json'\n assert a.is_file() and json.loads(a.read_text()).get('CFD_authorized') is True,'CFD NO AUTORIZADO: requiere autorización posterior del usuario y registro explícito.'\n"
 assert needle in runner;runner=runner.replace(needle,gate+needle);(p/'scripts/ejecutar.py').write_text(runner)
 shutil.copy2(source/'scripts/posprocesar.py',p/'scripts/particionar.py')
 policy=json.loads((source/'auditoria/politica_B_piloto.json').read_text());policy.update(start_s=0,target_s=.002,max_wall_seconds=600,request_stop_at_wall_seconds=570,review_times_s=[.001,.002]);policy['authorization_status']='PROPUESTA_PENDIENTE_NO_EJECUTAR';(p/'resultados/politica_B.json').write_text(json.dumps(policy,indent=2))
 digest={str(f.relative_to(c)):sha(f) for f in c.rglob('*') if f.is_file()};(p/'auditoria/copias_sha256.json').write_text(json.dumps(dict(B=digest),indent=2))
 (p/'auditoria/AUTORIZACION_CFD_PENDIENTE.json').write_text(json.dumps(dict(CFD_authorized=False,target_s=.002,mpi_ranks=4,proposed_max_wall_s=600,proposed_max_RSS_GiB=4,note='Esta plantilla NO autoriza CFD ni debe renombrarse sin nueva autorización del usuario.'),indent=2))
 pre='''from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
def check_case(name,policy):
 assert name=='B' and policy['start_s']==0 and policy['target_s']==.002
 c=ROOT/'casos/B';d=json.loads((ROOT/'auditoria/copias_sha256.json').read_text())['B']
 for r,h in d.items():
  if r.startswith(('constant/','0/','system/')) and r!='system/controlDict':assert hashlib.sha256((c/r).read_bytes()).hexdigest()==h,r
 assert policy['mpi_ranks']==4 and policy['max_aggregate_RSS_GiB']==4
 t=(c/'system/controlDict').read_text()
 for k,v in [('startFrom','latestTime'),('stopAt','endTime'),('maxCo','0.5')]:assert re.search(r'(?m)^'+k+r'\\s+([^;]+)',t)[1].strip()==v
 assert float(re.search(r'(?m)^endTime\\s+([^;]+)',t)[1])==.002
 assert subprocess.run(['pgrep','-x','foamRun|snappyHexMesh|blockMesh'],capture_output=True).returncode==1
 return True
'''
 (p/'scripts/preflight.py').write_text(pre)
 (p/'Allrun_pendiente').write_text('''#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source /opt/openfoam14/etc/bashrc
if [[ "${1:-}" != "--ejecutar" ]]; then
 python3 scripts/ejecutar.py B --stage piloto
 exit 0
fi
python3 -c 'import json,pathlib; p=pathlib.Path("auditoria/AUTORIZACION_CFD.json"); assert p.is_file() and json.loads(p.read_text()).get("CFD_authorized") is True, "CFD NO AUTORIZADO"'
python3 scripts/particionar.py B --decompose --stage piloto
python3 scripts/ejecutar.py B --stage piloto --ejecutar
''');(p/'Allrun_pendiente').chmod(0o755)
 files=['0/U','0/p','0/k','0/omega','0/nut','constant/physicalProperties','constant/momentumTransport','system/fvSchemes','system/fvSolution','system/functions','system/decomposeParDict']
 assert all((c/f).read_bytes()==(PROJECT/'validacion_malla_B/ensayo_02/caso_B'/f).read_bytes() for f in files)
 (ROOT/'auditoria/piloto_preparado.json').write_text(json.dumps(dict(CFD_executed=False,CFD_authorized=False,mesh_cells=q['cells'],proposed_target_s=.002,proposed_ranks=4,proposed_solver_budget_s=600,inputs_identical=files,initialization='Campos uniformes originales; no trasladar sin validación los campos de B_162744 a la malla nueva.'),indent=2))
 print('Piloto preparado; CFD bloqueado y NO ejecutado.')
if __name__=='__main__':main()
