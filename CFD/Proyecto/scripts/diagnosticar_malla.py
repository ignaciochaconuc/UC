from pathlib import Path
import sys,re,json,argparse
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from scipy.spatial import ConvexHull
from diagnostico_estatico import readset
from medir_pared import Reader,measure
from wall_stats import analyze,summarize
from resumir_mallas import boundary
ROOT=Path(__file__).resolve().parents[1]
def main(name):
 c=ROOT/'casos'/name;out=ROOT/'resultados'/name;out.mkdir(exist_ok=True);text=(c/'logs/checkExtended.log').read_text()
 def get(pattern):m=re.search(pattern,text);return float(m[1]) if m else None
 num=r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)';q=dict(cells=int(get(r'cells:\s*'+num)),nonorth_max=get('non-orthogonality Max: '+num),skew_max=get('Max skewness = '+num),min_volume=get('Min volume = '+num),aspect_max=get('Max aspect ratio = '+num),concave_cells=int(get(r'Concave cells .*?number of cells: '+num) or 0),face_tets='Face tets OK.' in text,pyramids='Face pyramids OK.' in text,volumes='Cell volumes OK.' in text,standard='Mesh OK.' in (c/'logs/checkMesh.log').read_text(),configured='Mesh OK.' in (c/'logs/checkQuality.log').read_text(),extended_flags=[v.strip() for v in text.splitlines() if '***' in v])
 distance,distrows=measure(c);xyz=distrows[:,2:5];area=distrows[:,5];layers=boundary(c/'0/nSurfaceLayers');thickness=boundary(c/'0/thickness');rear=xyz[:,0]>=-1e-5
 regions={}
 for label,m in [('total',np.ones(len(area),bool)),('curva',~rear),('posterior_aprox_x0',rear)]:
  regions[label]=dict(area_m2=float(area[m].sum()),coverage=float(area[m&(layers>=1)].sum()/area[m].sum()),three_layers=float(area[m&(layers==3)].sum()/area[m].sum()),layer_histogram_area={str(i):float(area[m&(layers==i)].sum()/area[m].sum()) for i in range(4)},thickness_reported_m=summarize(thickness[m],area[m]))
 np.savetxt(out/'distancia_pared.csv',distrows,delimiter=',',header='face,owner,x,y,z,area,center_wall_distance,normal_span')
 r=Reader(c/'constant/polyMesh/cellLevel');level=r.array(r.label);g=np.load(out/'geometria_estatica.npz');owner=g['owner'];nei=g['neighbour'];off=g['offsets'];ind=g['indices'];pts=g['points']
 flagged=readset(c/'constant/polyMesh/sets/concaveCells') if (c/'constant/polyMesh/sets/concaveCells').exists() else np.array([],int)
 cellfaces={int(i):[] for i in flagged}
 for f in np.flatnonzero(np.isin(owner,flagged)):cellfaces[int(owner[f])].append(f)
 for f in np.flatnonzero(np.isin(nei,flagged)):cellfaces[int(nei[f])].append(f)
 rows=[]
 for cell in flagged:
  faces=[ind[off[f]:off[f+1]] for f in cellfaces[int(cell)]];vertices=np.unique(np.concatenate(faces));v=pts[vertices];h=ConvexHull(v);L=np.linalg.norm(np.ptp(v,axis=0));tol=max(1e-10,1e-6*L)
  edges=np.unique(np.sort(np.concatenate([np.c_[f,np.roll(f,-1)] for f in faces]),axis=1),axis=0);mid=pts[edges].mean(axis=1)
  depth=-np.max(mid@h.equations[:,:3].T+h.equations[:,3],axis=1);vd=-np.max(v@h.equations[:,:3].T+h.equations[:,3],axis=1)
  rows.append(dict(cell_id=int(cell),level=int(level[cell]),topology_nonconvex=bool((depth>tol).any() or (vd>tol).any()),max_edge_depth_m=float(max(0,depth.max()))))
 import csv
 if rows:
  with (out/'concavidad.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 q['confirmed_nonconvex']=sum(v['topology_nonconvex'] for v in rows)
 accepted=q['standard'] and q['configured'] and q['face_tets'] and q['pyramids'] and q['volumes'] and all('Concave cells' in v for v in q['extended_flags']) and regions['total']['coverage']>=.95 and regions['posterior_aprox_x0']['coverage']>=.90
 result=dict(quality=q,layers=regions,distance=distance,levels={str(i):int((level==i).sum()) for i in np.unique(level)},acceptable_for_exploratory_pilot=accepted,precision_validated=False,CFD_executed=False,region_method='posterior aproximada por centro de cara x>=-10 micras; área vectorial y campos nativos; no separa exactamente caras del borde',yPlus=None)
 (out/'malla.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('design',choices=list('OABC'));main(p.parse_args().design)
