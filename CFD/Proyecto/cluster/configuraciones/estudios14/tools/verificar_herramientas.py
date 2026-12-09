#!/usr/bin/env python3
"""Comprueba referencias conservadas y lanzadores en seco. Nunca ejecuta CFD."""
from pathlib import Path
import argparse,json,subprocess,sys,ast
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path);a=p.parse_args()
 checks=[]
 for f in (ROOT/'tools').glob('*.py'):ast.parse(f.read_text(),filename=str(f))
 manifest=json.loads((ROOT/'casos/manifest.json').read_text())
 for m in manifest:
  case=ROOT/'casos'/m['name']
  assert not (case/'constant/polyMesh').exists()
  for fn in ['Allmesh','Alllayers','Allrun','Allresume']:
   r=subprocess.run([sys.executable,str(case/fn)],capture_output=True,text=True,check=True)
   assert json.loads(r.stdout)['execute'] is False
  assert not (case/'artifacts').exists()
 checks.append(str(4*len(manifest))+' lanzadores en seco; ninguna malla, artefacto ni solver creado')
 result=dict(checks=checks,cases=len(manifest),runtime_validated=False,distribution='Referencias Foundation14; adaptación v2412 pendiente')
 if a.out:a.out.write_text(json.dumps(result,indent=2))
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
