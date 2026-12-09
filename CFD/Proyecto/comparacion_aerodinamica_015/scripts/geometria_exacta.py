#!/usr/bin/env python3
"""Geometría estática con las fórmulas de Foundation14; no cambia la malla."""
from pathlib import Path
import sys,re,json
import numpy as np
import argparse
BASE=Path(__file__).resolve().parents[1];PROJECT=BASE.parent
args=argparse.ArgumentParser();args.add_argument('design',choices=list('OABC'));NAME=args.parse_args().design;CASE=BASE/'casos'/NAME;ROOT=BASE/'resultados'/NAME;ROOT.mkdir(exist_ok=True)
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from medir_pared import Reader

def main():
 m=CASE/'constant/polyMesh';r=Reader(m/'points');pts=r.array(r.scalar,3);r=Reader(m/'faces');off=r.array(r.label);ind=r.array(r.label);r=Reader(m/'owner');owner=r.array(r.label);r=Reader(m/'neighbour');nei=r.array(r.label)
 nf=len(owner);nc=int(max(owner.max(),nei.max())+1);count=np.diff(off);fi=np.repeat(np.arange(nf),count);p=pts[ind];avg=np.add.reduceat(p,off[:-1],axis=0)/count[:,None]
 nxt=np.arange(len(ind))+1;nxt[off[1:]-1]=off[:-1];pn=p[nxt];a=np.cross(pn-p,avg[fi]-p);fa=np.add.reduceat(a,off[:-1],axis=0)/2;nhat=fa/np.linalg.norm(fa,axis=1)[:,None]
 w=np.einsum('ij,ij->i',a,nhat[fi]);fc=np.add.reduceat(w[:,None]*(p+pn+avg[fi]),off[:-1],axis=0)/np.add.reduceat(w,off[:-1])[:,None]/3
 nface=np.bincount(owner,minlength=nc)+np.bincount(nei,minlength=nc)
 ce=np.column_stack([(np.bincount(owner,weights=fc[:,i],minlength=nc)+np.bincount(nei,weights=fc[:len(nei),i],minlength=nc))/nface for i in range(3)])
 vo=np.einsum('ij,ij->i',fa,fc-ce[owner]);vn=np.einsum('ij,ij->i',fa[:len(nei)],ce[nei]-fc[:len(nei)]);v3=np.bincount(owner,weights=vo,minlength=nc)+np.bincount(nei,weights=vn,minlength=nc)
 centers=np.column_stack([(np.bincount(owner,weights=vo*(.75*fc[:,i]+.25*ce[owner,i]),minlength=nc)+np.bincount(nei,weights=vn*(.75*fc[:len(nei),i]+.25*ce[nei,i]),minlength=nc))/v3 for i in range(3)]);vol=v3/3
 d=np.empty_like(fc);d[:len(nei)]=centers[nei]-centers[owner[:len(nei)]];cpf=fc-centers[owner];normal=nhat[len(nei):];d[len(nei):]=normal*np.einsum('ij,ij->i',normal,cpf[len(nei):])[:,None]
 sv=cpf-(np.einsum('ij,ij->i',fa,cpf)/np.einsum('ij,ij->i',fa,d))[:,None]*d;mag=np.linalg.norm(sv,axis=1);svhat=sv/np.maximum(mag[:,None],1e-150)
 edgeproj=abs(np.einsum('ij,ij->i',p-fc[fi],svhat[fi]));maxproj=np.maximum.reduceat(edgeproj,off[:-1]);factor=np.full(nf,.2);factor[len(nei):]=.4;fd=np.maximum(factor*np.linalg.norm(d,axis=1),maxproj);skew=mag/np.maximum(fd,1e-150)
 i=int(np.argmax(skew));adj=[int(owner[i])]+([int(nei[i])] if i<len(nei) else []);patch='internal'
 b=(m/'boundary').read_text()
 for name,part in re.findall(r'(?m)^\s*(\w+)\s*\{([^}]+)\}',b):
  if 'startFace' not in part:continue
  start=int(re.search(r'startFace\s+(\d+)',part)[1]);n=int(re.search(r'nFaces\s+(\d+)',part)[1])
  if start<=i<start+n:patch=name
 region=np.zeros(nc,bool);region[adj]=True
 for _ in range(2):
  touch=region[owner[:len(nei)]]|region[nei];region[owner[:len(nei)][touch]]=True;region[nei[touch]]=True
 theta=np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i',d[:len(nei)],fa[:len(nei)])/(np.linalg.norm(d[:len(nei)],axis=1)*np.linalg.norm(fa[:len(nei)],axis=1)),-1,1)))
 source=((PROJECT/'validacion_malla_B/ensayo_02/caso_B/logs/checkMesh.log' if NAME=='B' else PROJECT/f'exploracion_geometrias/casos/{NAME}/logs/checkMesh.log')).read_text();recorded=float(re.search(r'Max skewness = ([\d.eE+-]+)',source)[1]);assert abs(skew[i]-recorded)<1e-7,(skew[i],recorded)
 np.savez_compressed(ROOT/'geometria_estatica.npz',points=pts,offsets=off,indices=ind,owner=owner,neighbour=nei,face_centers=fc,face_area=fa,cell_centers=centers,volumes=vol,skewness=skew,skew_region_ids=np.flatnonzero(region))
 report=dict(internal_skewness_max=float(skew[:len(nei)].max()),boundary_skewness_max=float(skew[len(nei):].max()),max_skewness=float(skew[i]),face_id=i,patch=patch,face_center_m=fc[i].tolist(),adjacent_cell_ids=adj,adjacent_centers_m=centers[adj].tolist(),region_two_face_neighbour_rings_count=int(region.sum()),region_bounds_m=[centers[region].min(axis=0).tolist(),centers[region].max(axis=0).tolist()],min_volume_m3=float(vol.min()),nonorth_max_deg=float(theta.max()),agreement_with_existing_checkMesh=abs(skew[i]-recorded),method='Mismos centros de cara con pesos de área proyectada, centros de celda por pirámides y normalización de skewness de Foundation14. No se ejecutó checkMesh ni se cambió geometría.')
 (ROOT/'localizacion_skewness.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
