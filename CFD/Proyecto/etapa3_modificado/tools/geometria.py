#!/usr/bin/env python3
"""Auditoría geométrica y figuras a partir de STL existentes; no crea mallas CFD."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.distance import pdist

ROOT=Path(__file__).resolve().parents[1]

def read_stl(path):
    b=Path(path).read_bytes()
    if len(b)>=84 and 84+50*struct.unpack_from('<I',b,80)[0]==len(b):
        data=np.frombuffer(b,offset=84,dtype=np.dtype([('normal','<f4',(3,)),('v','<f4',(3,3)),('attr','<u2')]))
        return data['v'].astype(float)
    return np.array([list(map(float,m.split())) for m in re.findall(r'\bvertex\s+([^\n]+)',b.decode())]).reshape(-1,3,3)

def metrics(tri):
    v,indices=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True);faces=indices.reshape(-1,3)
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])/2;area=np.linalg.norm(n,axis=1)
    edges=Counter();oriented=Counter();adj=[set() for i in range(len(v))]
    for f in faces:
        for a,b in zip(f,np.roll(f,-1)):
            edges[tuple(sorted((int(a),int(b))))]+=1;oriented[(int(a),int(b))]+=1
            adj[a].add(b);adj[b].add(a)
    parts=0;seen=set()
    for i in range(len(v)):
        if i in seen:continue
        parts+=1;todo=[i];seen.add(i)
        while todo:
            for j in adj[todo.pop()]:
                if j not in seen:seen.add(j);todo.append(j)
    cap=np.max(np.abs(tri[:,:,0]),axis=1)<1e-10
    cap_vertices=np.unique(tri[cap].reshape(-1,3),axis=0)
    radii=np.linalg.norm(cap_vertices[:,1:],axis=1)
    length=np.linalg.norm(np.roll(tri,-1,axis=1)-tri,axis=2)
    return dict(triangles=len(tri),vertices=len(v),bounds_m=[v.min(axis=0).tolist(),v.max(axis=0).tolist()],
        closed=all(n==2 for n in edges.values()),oriented_consistently=all(oriented[(a,b)]==oriented[(b,a)] for a,b in oriented),
        connected_parts=parts,euler=len(v)-len(edges)+len(tri),degenerate_count=int((area<=1e-20).sum()),
        surface_area_m2=float(area.sum()),cap_area_m2=float(area[cap].sum()),cap_triangles=int(cap.sum()),
        cap_radius_min_m=float(radii.min()),cap_radius_max_m=float(radii.max()),
        cap_diameter_max_m=float(pdist(cap_vertices[:,1:]).max()),
        projected_area_x_m2=float(abs(n[:,0]).sum()/2),signed_volume_m3=float(np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6),
        edge_min_m=float(length.min()),edge_max_m=float(length.max()),
        quality_equilateral_min=float((4*np.sqrt(3)*area/(length**2).sum(axis=1)).min()))

def main():
    original=ROOT/'entradas/espejo_original_CFD_referencia.stl'
    modified=ROOT/'entradas/espejo_modificado_CFD.stl'
    source=ROOT/'entradas/espejo_original_mm_referencia.stl'
    old,new,mm=map(read_stl,[original,modified,source])
    a,b=metrics(old),metrics(new)
    for d in [a,b]:
        assert d['closed'] and d['oriented_consistently'] and d['connected_parts']==1
        assert d['degenerate_count']==0 and d['signed_volume_m3']>0
    # Contraste independiente del código adjunto, sin ejecutarlo ni requerir trimesh.
    expected=mm.copy();H=float(mm[:,:,0].max());expected[:,:,0]=-H*(np.clip(mm[:,:,0]/H,0,1)**1.4);expected*=.001
    ev=np.unique(expected.reshape(-1,3),axis=0);nv=np.unique(new.reshape(-1,3),axis=0)
    distances,mapping=cKDTree(nv).query(ev)
    assert len(ev)==len(nv) and len(np.unique(mapping))==len(nv)
    assert distances.max()<2e-8,'El STL no reproduce la transformación alfa1.4 con tolerancia float32'
    # No se presupone el mismo orden de vértices/faces tras trimesh.process.
    _,ei=np.unique(expected.reshape(-1,3),axis=0,return_inverse=True)
    _,ni=np.unique(new.reshape(-1,3),axis=0,return_inverse=True)
    expected_faces={tuple(sorted(f)) for f in mapping[ei].reshape(-1,3)}
    provided_faces={tuple(sorted(f)) for f in ni.reshape(-1,3)}
    assert expected_faces==provided_faces,'Conectividad distinta de la transformación proporcionada'
    cap_old=old[np.max(abs(old[:,:,0]),axis=1)<1e-10]
    cap_new=new[np.max(abs(new[:,:,0]),axis=1)<1e-10]
    # La preparación original rotaba también y; la reflexión lateral no altera el disco.
    ov=np.unique(cap_old.reshape(-1,3),axis=0);cv=np.unique(cap_new.reshape(-1,3),axis=0)
    cap_distance=float(cKDTree(cv).query(ov)[0].max())
    result=dict(original=a,modified=b,parameters=dict(exponent=1.4,source_height_mm=H,
        scale_m_per_mm=.001,formula='x_m=-0.001*H*(x_mm/H)^1.4; y_m=0.001*y_mm; z_m=0.001*z_mm'),
        reproduction_vertex_error_max_m=float(distances.max()),reproduction_faces_identical=True,
        generator_trimesh_executed=False,cap_vertex_distance_max_m=cap_distance,
        volume_change_percent=100*(b['signed_volume_m3']/a['signed_volume_m3']-1),
        area_change_percent=100*(b['surface_area_m2']/a['surface_area_m2']-1),
        projected_area_change_percent=100*(b['projected_area_x_m2']/a['projected_area_x_m2']-1),
        reference_area_both_m2=.03140331153,CFD_run=False)
    assert abs(a['projected_area_x_m2']-b['projected_area_x_m2'])<1e-9
    with (ROOT/'auditoria/geometria.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
