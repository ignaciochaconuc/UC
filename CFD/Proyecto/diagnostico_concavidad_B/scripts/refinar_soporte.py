#!/usr/bin/env python3
"""Separa cara casi plana de cara plana a tolerancia absoluta; sin CFD/mallado."""
from pathlib import Path
import sys,csv,json,shutil
import numpy as np
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent;CASE=PROJECT/'validacion_malla_B/ensayo_01/caso_B'
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from medir_pared import Reader
sys.path.insert(0,str(PROJECT/'revision_mallado_y_coste/scripts'))
from diagnostico_estatico import meshdata
owner,neighbour,fc,normals=meshdata(CASE)
r=Reader(CASE/'constant/polyMesh/points');points=r.array(r.scalar,3)
r=Reader(CASE/'constant/polyMesh/faces');offset=r.array(r.label);indices=r.array(r.label)
p=ROOT/'resultados/celdas_localizadas.csv';rows=list(csv.DictReader(p.open()));ids=np.array([int(v['cell_id']) for v in rows]);faces={int(i):[] for i in ids}
for f in np.flatnonzero(np.isin(owner,ids)):faces[int(owner[f])].append((int(f),1))
for f in np.flatnonzero(np.isin(neighbour,ids)):faces[int(neighbour[f])].append((int(f),-1))
for row in rows:
    fs=faces[int(row['cell_id'])];vertexids=np.unique(np.concatenate([indices[offset[f]:offset[f+1]] for f,sign in fs]));vertices=points[vertexids];scale=float(row['cell_size_m']);strict=False;quasi=False
    for f,sign in fs:
        nn=normals[f]*sign;fp=points[indices[offset[f]:offset[f+1]]];warp=float(np.max(abs((fp-fc[f])@nn)));side=float(((vertices-fc[f])@nn).max())
        strict |= warp<=1e-12 and side>1e-10
        quasi |= warp<=max(1e-11,1e-6*scale) and side>warp+max(1e-10,1e-7*scale)
    row['near_planar_support_violation']=str(quasi);row['planar_support_violation']=str(strict)
audit=ROOT/'auditoria/soporte_casi_plano_inicial';audit.mkdir(exist_ok=False);shutil.copy2(p,audit/p.name);shutil.copy2(ROOT/'resultados/diagnostico.json',audit/'diagnostico.json')
with p.open('w',newline='') as out:
    w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
s=json.loads((ROOT/'resultados/diagnostico.json').read_text());g=s['geometry'];strict=sum(v['planar_support_violation']=='True' for v in rows);quasi=sum(v['near_planar_support_violation']=='True' for v in rows)
g['planar_support_violation']=dict(count=strict,percent_of_flagged=100*strict/len(rows),face_warp_max_m=1e-12,vertex_outside_min_m=1e-10)
g['near_planar_support_violation']=dict(count=quasi,percent_of_flagged=100*quasi/len(rows),note='Cara casi plana, con salida superior al alabeo más tolerancia; evidencia auxiliar, no prueba CAD exacta.')
(ROOT/'resultados/diagnostico.json').write_text(json.dumps(s,indent=2)+'\n');print('soporte estricto',strict,'casi plano protegido',quasi)
