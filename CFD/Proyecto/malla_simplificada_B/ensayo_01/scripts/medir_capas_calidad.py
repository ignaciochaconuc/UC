#!/usr/bin/env python3
"""Lee capas y calidad del ensayo 02, sin CFD ni remallado."""
from pathlib import Path
import importlib.util,json,csv,re,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1];CASE=ROOT/'caso_B'
spec=importlib.util.spec_from_file_location('herramientas_capas',PROJECT/'validacion_malla_B/ensayo_01/scripts/comparar.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);mod.ROOT=ROOT
from medir_pared import measure,Reader
from wall_stats import summarize
q=mod.parse(CASE);m=re.search('non-orthogonality Max: '+mod.NUM+' average: '+mod.NUM,(CASE/'logs/checkExtended.log').read_text());q['non_orth_mean_deg']=float(m[2])
layers,xyz,arrays=mod.layer_data(CASE)
distance,rows=measure(CASE)
np.savetxt(ROOT/'resultados/distancias_nuevas.csv',rows,delimiter=',',header='face_id,owner_id,x_m,y_m,z_m,area_m2,center_distance_m,normal_span_m')
(ROOT/'resultados/distancias_nuevas.json').write_text(json.dumps(distance,indent=2)+'\n')
b=(CASE/'constant/polyMesh/boundary').read_text();part=re.search(r'espejo_posterior\s*\{([^}]+)\}',b)[1];first=int(re.search(r'startFace\s+(\d+)',part)[1]);nf=int(re.search(r'nFaces\s+(\d+)',part)[1]);rear=(rows[:,0]>=first)&(rows[:,0]<first+nf)
regions={}
for name,mask in [('total',np.ones(len(rows),bool)),('superficie_frontal_curva',~rear),('frente_x_menor_menos20mm',rows[:,2]<-.02),('banda_posterior',(rows[:,2]>=-.02)&~rear),('cara_posterior',rear)]:
 regions[name]=dict(center_distance_m=summarize(rows[mask,6],rows[mask,5]),normal_span_m=summarize(rows[mask,7],rows[mask,5]))
r=Reader(CASE/'constant/polyMesh/points');points=r.array(r.scalar,3);r=Reader(CASE/'constant/polyMesh/faces');off=r.array(r.label);ind=r.array(r.label);rp=np.unique(ind[off[first]:off[first+nf]])
result=dict(quality=q,layers=layers,distance_regions=regions,rear_fidelity=dict(max_deviation_x0_m=float(abs(points[rp,0]).max()),area_m2=layers['regions']['cara_posterior']['area_m2']),new_yPlus=None,CFD_executed=False)
(ROOT/'resultados/malla_y_capas.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(cells=q['cells'],layers={k:{n:v[n] for n in ['coverage','three_layers']} for k,v in layers['regions'].items()},quality=q),indent=2))
