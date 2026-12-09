#!/usr/bin/env python3
"""Crea sólo entradas iniciales en un destino NUEVO; no copia mallas ni ejecuta CFD."""
from pathlib import Path
import argparse,shutil,re,json
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('design',choices=list('OABC'));p.add_argument('--dest',type=Path,required=True);a=p.parse_args()
 dest=a.dest.resolve();assert not dest.exists(),'El destino debe ser nuevo'
 src=ROOT/'casos'/a.design;dest.mkdir(parents=True);(dest/'0').mkdir();(dest/'constant/geometry').mkdir(parents=True)
 for f in ['U','p','k','omega','nut']:shutil.copy2(src/'0'/f,dest/'0'/f)
 for f in ['physicalProperties','momentumTransport']:shutil.copy2(src/'constant'/f,dest/'constant'/f)
 shutil.copytree(src/'system',dest/'system');shutil.copy2(ROOT/f'geometrias/{a.design}.stl',dest/'constant/geometry/espejo.stl')
 control=(dest/'system/controlDict').read_text()
 for key,value in [('startFrom','startTime'),('startTime','0'),('stopAt','endTime'),('endTime','.002'),('deltaT','2e-7'),('writeInterval','.002')]:
  control,n=re.subn(r'(?m)^'+key+r'\s+[^;]+;',f'{key} {value};',control);assert n==1
 (dest/'system/controlDict').write_text(control)
 (dest/'procedencia.json').write_text(json.dumps(dict(design=a.design,initial_inputs_only=True,mesh_validated=False,CFD_executed=False),indent=2))
 print(dest)
if __name__=='__main__':main()
