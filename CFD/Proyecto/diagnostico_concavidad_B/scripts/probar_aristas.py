#!/usr/bin/env python3
"""Prueba de soporte independiente de triangulación: vértices/aristas frente al hull."""
from pathlib import Path
import sys,csv,json,shutil
import numpy as np
from scipy.spatial import ConvexHull
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent;M=PROJECT/'validacion_malla_B/ensayo_01/caso_B/constant/polyMesh'
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from medir_pared import Reader
r=Reader(M/'points');pts=r.array(r.scalar,3);r=Reader(M/'faces');off=r.array(r.label);ind=r.array(r.label)
r=Reader(M/'owner');owner=r.array(r.label);r=Reader(M/'neighbour');neigh=r.array(r.label)
p=ROOT/'resultados/celdas_localizadas.csv';rows=list(csv.DictReader(p.open()));ids=np.array([int(v['cell_id']) for v in rows]);cf={int(i):[] for i in ids}
for f in np.flatnonzero(np.isin(owner,ids)):cf[int(owner[f])].append(int(f))
for f in np.flatnonzero(np.isin(neigh,ids)):cf[int(neigh[f])].append(int(f))
for row in rows:
    fs=[ind[off[f]:off[f+1]] for f in cf[int(row['cell_id'])]];vertices=np.unique(np.concatenate(fs));v=pts[vertices];h=ConvexHull(v)
    edges=np.unique(np.sort(np.concatenate([np.column_stack([f,np.roll(f,-1)]) for f in fs]),axis=1),axis=0);mid=pts[edges].mean(axis=1)
    tol=max(1e-10,1e-6*float(row['cell_size_m']))
    edge_depth=-np.max(mid@h.equations[:,:3].T+h.equations[:,3],axis=1);vertex_depth=-np.max(v@h.equations[:,:3].T+h.equations[:,3],axis=1)
    row.update(interior_edge_count=int((edge_depth>tol).sum()),interior_vertex_count=int((vertex_depth>tol).sum()),max_edge_depth_m=float(max(edge_depth.max(),0)),topology_nonconvex=bool((edge_depth>tol).any() or (vertex_depth>tol).any()))
audit=ROOT/'auditoria/soporte_casi_plano_inicial';shutil.copy2(p,audit/'celdas_antes_prueba_aristas.csv')
with p.open('w',newline='') as out:
    w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
N=len(rows);count=sum(v['topology_nonconvex'] for v in rows);result=dict(cells_with_boundary_edge_or_vertex_inside_hull=count,percent_of_flagged=100*count/N,cells_with_interior_edge=sum(v['interior_edge_count']>0 for v in rows),cells_with_interior_vertex=sum(v['interior_vertex_count']>0 for v in rows),max_edge_depth_m=max(v['max_edge_depth_m'] for v in rows),tolerance='max(1e-10 m,1e-6 L)',interpretation='Una arista de contorno recta o vértice dentro del hull impide que la celda sea convexa con esa conectividad, sin elegir diagonales de caras no planas.')
s=json.loads((ROOT/'resultados/diagnostico.json').read_text());s['geometry']['topological_convexity']=result;(ROOT/'resultados/diagnostico.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(result,indent=2))
