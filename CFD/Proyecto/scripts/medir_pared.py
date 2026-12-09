#!/usr/bin/env python3
"""Mide geométricamente celdas de pared leyendo polyMesh, sin ejecutar OpenFOAM.

Soporta ASCII y faceCompactList binario. Sin arch en el encabezado, declarar
la ABI al usar un build distinto de DP/Int32 little-endian (valores por defecto).
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import numpy as np
from common import mesh_digest
from wall_stats import summarize

def skip(b,pos):
    while True:
        while pos<len(b) and b[pos:pos+1].isspace():pos+=1
        if b[pos:pos+2]==b'//':pos=b.index(b'\n',pos)+1
        elif b[pos:pos+2]==b'/*':pos=b.index(b'*/',pos)+2
        else:return pos

class Reader:
    def __init__(self,path,label_bits=32,scalar_bits=64,endian='little'):
        self.b=Path(path).read_bytes();m=re.search(rb'FoamFile\s*\{(.*?)\}',self.b,re.S)
        if not m:raise ValueError('Falta FoamFile: '+str(path))
        header=m[1];self.binary=bool(re.search(rb'format\s+binary',header));self.pos=skip(self.b,m.end())
        arch=re.search(rb'arch\s+"(LSB|MSB);label=(32|64);scalar=(32|64)"',header)
        if arch:endian='little' if arch[1]==b'LSB' else 'big';label_bits=int(arch[2]);scalar_bits=int(arch[3])
        self.endian=endian
        prefix='<' if endian=='little' else '>'
        self.label=np.dtype(prefix+'i'+str(label_bits//8));self.scalar=np.dtype(prefix+'f'+str(scalar_bits//8))
        self.compact=b'faceCompactList' in header
    def integer(self):
        self.pos=skip(self.b,self.pos);m=re.match(rb'\d+',self.b[self.pos:])
        if not m:raise ValueError('Se esperaba tamaño de lista')
        self.pos+=len(m[0]);return int(m[0])
    def array(self,dtype,components=1):
        n=self.integer();self.pos=skip(self.b,self.pos)
        if self.b[self.pos:self.pos+1]!=b'(':raise ValueError('Lista sin paréntesis')
        self.pos+=1
        if self.binary:
            count=n*components;value=np.frombuffer(self.b,dtype=dtype,count=count,offset=self.pos)
            self.pos+=count*dtype.itemsize
        else:
            end=self.b.index(b')',self.pos) if components==1 else None
            if components==1:
                value=np.fromstring(self.b[self.pos:end].decode(),sep=' ',dtype=dtype);self.pos=end
            else:
                values=[]
                for i in range(n):
                    self.pos=skip(self.b,self.pos);assert self.b[self.pos:self.pos+1]==b'('
                    end=self.b.index(b')',self.pos);values.extend(map(float,self.b[self.pos+1:end].split()));self.pos=end+1
                value=np.asarray(values,dtype=dtype)
            if len(value)!=n*components:raise ValueError('Tamaño ASCII incorrecto')
        self.pos=skip(self.b,self.pos)
        if self.b[self.pos:self.pos+1]!=b')':raise ValueError('Tamaño/ABI incorrecta en lista binaria')
        self.pos+=1
        return value.reshape(n,components) if components>1 else value

def measure(case,label_bits=32,scalar_bits=64,endian='little'):
    case=Path(case);root=case/'constant/polyMesh'
    def reader(name):return Reader(root/name,label_bits,scalar_bits,endian)
    rp=reader('points');points=rp.array(rp.scalar,3)
    rf=reader('faces')
    if rf.compact:
        offsets=rf.array(rf.label);indices=rf.array(rf.label)
        assert offsets[0]==0 and offsets[-1]==len(indices) and np.all(np.diff(offsets)>=3),'Offsets de caras inválidos'
        faces=lambda i:indices[offsets[i]:offsets[i+1]]
        nfaces=len(offsets)-1
    else:
        if rf.binary:raise ValueError('faceList binario no compacto no soportado; exportar ASCII en copia respaldada')
        nfaces=rf.integer();rf.pos=skip(rf.b,rf.pos);assert rf.b[rf.pos:rf.pos+1]==b'(';rf.pos+=1
        fl=[rf.array(rf.label) for i in range(nfaces)];faces=lambda i:fl[i]
    ro=reader('owner');owner=ro.array(ro.label)
    rn=reader('neighbour');neighbour=rn.array(rn.label)
    assert len(owner)==nfaces and 0<=len(neighbour)<nfaces
    assert owner.min()>=0 and (not len(neighbour) or neighbour.min()>=0)
    assert np.all(owner[:len(neighbour)]!=neighbour),'Cara interna con owner=neighbour'
    assert (indices.min() if rf.compact else min(min(f) for f in fl))>=0
    assert int(indices.max() if rf.compact else max(max(f) for f in fl))<len(points)
    boundary=(root/'boundary').read_text();wall_faces=[]
    for name,block in re.findall(r'(?m)^\s*(espejo\w*)\s*\{([^}]+)\}',boundary):
        assert re.search(r'type\s+wall\s*;',block)
        first=int(re.search(r'startFace\s+(\d+)',block)[1]);n=int(re.search(r'nFaces\s+(\d+)',block)[1])
        wall_faces.extend(range(first,first+n))
    assert wall_faces,'No hay pared del espejo'
    target=np.unique(owner[wall_faces]);cell_faces=defaultdict(list)
    for i in np.flatnonzero(np.isin(owner,target)):cell_faces[int(owner[i])].append((int(i),1))
    for i in np.flatnonzero(np.isin(neighbour,target)):cell_faces[int(neighbour[i])].append((int(i),-1))
    cache={}
    def face(i):
        if i not in cache:
            pts=points[faces(i)];avg=pts.mean(axis=0);nxt=np.roll(pts,-1,axis=0)
            vectors=np.cross(pts-avg,nxt-avg)/2;weights=np.linalg.norm(vectors,axis=1)
            area_vec=vectors.sum(axis=0);area=np.linalg.norm(area_vec)
            fc=np.average((pts+nxt+avg)/3,axis=0,weights=weights)
            assert area>0 and np.isfinite(fc).all()
            cache[i]=(pts,fc,area_vec/area,area)
        return cache[i]
    centers={};cell_points={}
    for c in target:
        entries=cell_faces[int(c)];ids=np.unique(np.concatenate([faces(i) for i,sign in entries]));pts=points[ids]
        ref=pts.mean(axis=0);volume=0.;moment=np.zeros(3)
        for i,sign in entries:
            fp,fc,normal,area=face(i);nxt=np.roll(fp,-1,axis=0)
            v=sign*np.einsum('j,ij->i',fc-ref,np.cross(fp-ref,nxt-ref))/6
            volume+=v.sum();moment+=(v[:,None]*(ref+fc+fp+nxt)/4).sum(axis=0)
        assert volume>0,'Volumen no positivo en celda de pared'
        centers[int(c)]=moment/volume;cell_points[int(c)]=pts
    rows=[]
    for i in wall_faces:
        fp,fc,normal,area=face(i);c=int(owner[i]);distance=-float(np.dot(centers[c]-fc,normal))
        projection=-(cell_points[c]-fc)@normal;span=float(projection.max()-projection.min())
        assert distance>0,'Centro de celda al lado incorrecto de la pared'
        rows.append([i,c,*fc,area,distance,span])
    rows=np.asarray(rows);result=dict(mesh_digest=mesh_digest(case),label_bits=rf.label.itemsize*8,scalar_bits=rp.scalar.itemsize*8,endian=rp.endian,
        note='Distancia centro-pared proyectada sobre normal; span es extensión geométrica, no espesor de una columna ideal. No se ejecutó CFD.',regions={})
    for name,mask in [('all',np.ones(len(rows),dtype=bool)),('curved',rows[:,2]<-1e-7),('flat',rows[:,2]>=-1e-7)]:
        if mask.any():result['regions'][name]=dict(center_distance_m=summarize(rows[mask,6],rows[mask,5]),
            normal_span_m=summarize(rows[mask,7],rows[mask,5]))
    return result,rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--label-bits',type=int,choices=[32,64],default=32);p.add_argument('--scalar-bits',type=int,choices=[32,64],default=64)
    p.add_argument('--endian',choices=['little','big'],default='little');args=p.parse_args()
    data,rows=measure(args.case,args.label_bits,args.scalar_bits,args.endian)
    with args.out.open('x') as f:json.dump(data,f,indent=2);f.write('\n')
    np.savetxt(args.out.with_suffix('.csv'),rows,delimiter=',',header='face_id,owner_id,x_m,y_m,z_m,area_m2,center_distance_m,normal_span_m')
    print(json.dumps(data,indent=2))
