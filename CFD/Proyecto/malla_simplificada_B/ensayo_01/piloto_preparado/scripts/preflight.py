from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
def check_case(name,policy):
 assert name=='B' and policy['start_s']==0 and policy['target_s']==.002
 c=ROOT/'casos/B';d=json.loads((ROOT/'auditoria/copias_sha256.json').read_text())['B']
 for r,h in d.items():
  if r.startswith(('constant/','0/','system/')) and r!='system/controlDict':assert hashlib.sha256((c/r).read_bytes()).hexdigest()==h,r
 assert policy['mpi_ranks']==4 and policy['max_aggregate_RSS_GiB']==4
 t=(c/'system/controlDict').read_text()
 for k,v in [('startFrom','latestTime'),('stopAt','endTime'),('maxCo','0.5')]:assert re.search(r'(?m)^'+k+r'\s+([^;]+)',t)[1].strip()==v
 assert float(re.search(r'(?m)^endTime\s+([^;]+)',t)[1])==.002
 assert subprocess.run(['pgrep','-x','foamRun|snappyHexMesh|blockMesh'],capture_output=True).returncode==1
 return True
