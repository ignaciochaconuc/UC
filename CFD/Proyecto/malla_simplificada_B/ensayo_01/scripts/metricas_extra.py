from pathlib import Path
import sys,json,re
import numpy as np
import vtk
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parents[1]
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'));from medir_pared import Reader
from wall_stats import summarize
oldroot=PROJECT/'validacion_malla_B/ensayo_02/caso_B'
reader=vtk.vtkSTLReader();reader.SetFileName(str(oldroot/'constant/geometry/espejo_regiones.stl'));reader.Update();loc=vtk.vtkStaticCellLocator();loc.SetDataSet(reader.GetOutput());loc.BuildLocator()
result={}
for label,case,cache in [('anterior',oldroot,PROJECT/'comparacion_aerodinamica_015/resultados/B/geometria_estatica.npz'),('simplificada',ROOT/'caso_B',ROOT/'resultados/geometria_estatica.npz')]:
 g=np.load(cache);o=g['owner'];ne=g['neighbour'];vol=g['volumes'];xyz=g['cell_centers'];pts=g['points'];off=g['offsets'];ind=g['indices'];area=np.linalg.norm(g['face_area'],axis=1);r=Reader(case/'constant/polyMesh/cellLevel');lev=r.array(r.label)
 sa=np.bincount(o,weights=area,minlength=len(vol))+np.bincount(ne,weights=area[:len(ne)],minlength=len(vol));L=2*vol/sa
 x=xyz[:,0];rad=np.hypot(xyz[:,1],xyz[:,2]);body=(x>-.14)&(x<.04)&(rad<.14);near=(x>=.04)&(x<.65)&(rad<.14);far=(x>=.65)&(x<1.3)&(rad<.20)
 regions={}
 for name,m in [('cuerpo_y_borde',body),('estela_cercana',near),('estela_lejana',far),('resto',~(body|near|far))]:
  regions[name]=dict(cells=int(m.sum()),levels={str(i):int((lev[m]==i).sum()) for i in np.unique(lev[m])},volume_equivalent_h_m={str(q):float(np.quantile(vol[m]**(1/3),q)) for q in [.05,.5,.95]})
 patches={}
 for name,block in re.findall(r'(?m)^\s*(espejo\w*)\s*\{([^}]+)\}',(case/'constant/polyMesh/boundary').read_text()):
  first=int(re.search(r'startFace\s+(\d+)',block)[1]);n=int(re.search(r'nFaces\s+(\d+)',block)[1]);ids=np.unique(ind[off[first]:off[first+n]]);dist=[];cp=[0.,0.,0.];cid=vtk.reference(0);sid=vtk.reference(0);d2=vtk.reference(0.)
  for point in pts[ids]:loc.FindClosestPoint(point,cp,cid,sid,d2);dist.append(np.sqrt(float(d2)))
  h=np.sqrt(area[first:first+n]);patches[name]=dict(faces=n,area_m2=float(area[first:first+n].sum()),sqrt_face_area_m={str(q):float(np.quantile(h,q)) for q in [0,.5,.95,1]},max_vertex_STL_distance_m=float(max(dist)),p95_vertex_STL_distance_m=float(np.quantile(dist,.95)))
 result[label]=dict(cells=len(vol),regions=regions,patches=patches,CFL_length_2V_over_sum_area_m={str(q):float(np.quantile(L,q)) for q in [0,.001,.01,.05,.5]},min_volume_m3=float(vol.min()),note='Longitud CFL geométrica conservadora; no estima velocidades ni Δt real. h volumétrico no es separación axial exacta.')
(ROOT/'resultados/distribucion_y_resolucion.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
