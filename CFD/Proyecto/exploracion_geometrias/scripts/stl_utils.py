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
