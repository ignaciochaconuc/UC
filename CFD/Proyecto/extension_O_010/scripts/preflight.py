from pathlib import Path
import json,hashlib,re
ROOT=Path(__file__).resolve().parents[1];CASE=ROOT/'caso_O_extension'
def check():
 expected=json.loads((ROOT/'auditoria/copia_sha256.json').read_text())
 for name,digest in expected.items():assert hashlib.sha256((CASE/name).read_bytes()).hexdigest()==digest,name
 t=(CASE/'system/controlDict').read_text()
 for key,value in [('startFrom','latestTime'),('stopAt','endTime'),('startTime','.05'),('endTime','.10'),('maxCo','0.5')]:assert re.search(r'(?m)^'+key+r'\s+([^;]+)',t)[1].strip()==value,key
 return dict(status='PASS',files=len(expected),restart_s=.05,target_s=.1)
if __name__=='__main__':print(json.dumps(check(),indent=2))
