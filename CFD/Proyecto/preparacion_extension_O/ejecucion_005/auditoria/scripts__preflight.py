#!/usr/bin/env python3
"""Comprobación estática de la copia de reanudación; no inicia solver ni malla."""
from pathlib import Path
import json,hashlib,re
ROOT=Path(__file__).resolve().parents[1];CASE=ROOT/'caso_O_extension'
def check():
 expected=json.loads((ROOT/'auditoria/copia_O_sha256.json').read_text());bad=[]
 for name,digest in expected.items():
  p=CASE/name
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:bad.append(name)
 if bad:raise RuntimeError('Copia preparada alterada: '+str(bad[:10]))
 text=(CASE/'system/controlDict').read_text()
 for key,value in [('startFrom','latestTime'),('stopAt','endTime'),('startTime','0.002'),('endTime','0.05'),('maxCo','0.5'),('maxDeltaT','5e-05'),('writeInterval','0.005')]:
  m=re.search(r'(?m)^'+key+r'\s+([^;]+);',text);assert m and m[1].strip()==value,(key,m[1] if m else None)
 return dict(status='PASS',copied_files_verified=len(expected),restart_s=.002,endTime_s=.05,CFD_executed=False)
if __name__=='__main__':
 result=check();(ROOT/'auditoria/preflight.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
