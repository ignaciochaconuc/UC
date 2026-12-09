from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
def check_B_mesh_authorization():
 from common import mesh_digest
 c=ROOT/'casos/B';mesh=json.loads((ROOT/'resultados/B/malla.json').read_text())
 actual=mesh_digest(c)
 assert mesh['distance']['mesh_digest']==actual,'Diagnóstico de otra malla'
 if not mesh['acceptable_for_exploratory_pilot']:
  auth=json.loads((ROOT/'informes/AUTORIZACION_B_actual.json').read_text())
  assert auth['authorized'] and auth['mesh_digest']==actual and auth['cells']==69566
  assert auth['STL_sha256']==hashlib.sha256((ROOT/'geometrias/B.stl').read_bytes()).hexdigest()
  assert auth['max_physical_time_s']==.15 and auth['max_solver_wall_s']==2700 and auth['max_RSS_GiB']==4
 return True
def check_case(name,policy):
 c=ROOT/'casos'/name
 if name=='B':
  check_B_mesh_authorization()
 else:
  auth=ROOT/f'informes/AUTORIZACION_{name}.json';assert auth.is_file() and json.loads(auth.read_text()).get('authorized') is True,'La autorización actual no permite ejecutar O/A/C'
 expected=json.loads((ROOT/f'resultados/{name}/entradas_sha256.json').read_text())
 for r,h in expected.items():assert hashlib.sha256((c/r).read_bytes()).hexdigest()==h,r
 control=(c/'system/controlDict').read_text()
 for key,value in [('startFrom','latestTime'),('stopAt','endTime'),('maxCo','0.5')]:assert re.search(r'(?m)^'+key+r'\s+([^;]+)',control)[1].strip()==value,key
 assert float(re.search(r'(?m)^endTime\s+([^;]+)',control)[1])==policy['target_s']
 assert policy['mpi_ranks']==4 and policy['max_aggregate_RSS_GiB']==4
 if policy['start_s']>0:
  for i in range(4):
   for f in ['U','p','k','omega','nut','phi','U_0','k_0','omega_0','phi_0','uniform/time']:assert (c/f'processor{i}/{policy["start_s"]:g}'/f).is_file()
 assert subprocess.run(['pgrep','-x','foamRun|snappyHexMesh|blockMesh'],capture_output=True).returncode==1
 return True
