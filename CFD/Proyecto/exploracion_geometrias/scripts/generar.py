#!/usr/bin/env python3
"""Superficies axisimétricas paramétricas A/B/C; O conserva exactamente su STL."""
from pathlib import Path
import argparse,json,shutil,struct
import numpy as np
from scipy.spatial import ConvexHull,Delaunay
from stl_utils import read_stl,metrics

ROOT=Path(__file__).resolve().parents[1]

def export(path,tri):
    tri=np.asarray(tri,dtype=np.float32)
    with path.open('xb') as f:
        f.write(b'ICM3920 geometry screening, metres'.ljust(80,b' '));f.write(struct.pack('<I',len(tri)))
        for v in tri:
            n=np.cross(v[1]-v[0],v[2]-v[0]);n=n/np.linalg.norm(n)
            f.write(struct.pack('<12fH',*n,*v.ravel(),0))

def surface(profile,R,angles,h=.003,stitch=False):
    x,r=profile;ds=np.hypot(np.diff(x),np.diff(r));s=np.r_[0,np.cumsum(ds)]
    target=np.linspace(0,s[-1],int(np.ceil(s[-1]/h))+1)
    # Incluir el máximo radio exactamente, sin anillos casi coincidentes.
    peak=s[np.argmax(r)];target=target[abs(target-peak)>.45*h];target=np.sort(np.unique(np.r_[target,peak,s[-1],0]))
    xx=np.interp(target,s,x);rr=np.interp(target,s,r)
    pts=[(float(xx[0]),0.,0.)];rings=[]
    for j,(a,b) in enumerate(zip(xx[1:],rr[1:])):
        n=128 if abs(b-R)<1e-10 or j==len(xx)-2 else max(8,int(round(128*b/R/4))*4)
        phi=angles if n==128 else np.linspace(angles[0],angles[0]+2*np.pi,n,endpoint=False)
        rings.append(np.arange(len(pts),len(pts)+n))
        pts.extend((float(a),float(b*np.cos(t)),float(b*np.sin(t))) for t in phi)
    pts=np.array(pts);faces=[]
    if stitch:
        first=rings[0]
        faces.extend([[0,int(first[i]),int(first[(i+1)%len(first)])] for i in range(len(first))])
        for left,right in zip(rings,rings[1:]):
            i=j=0;n,m=len(left),len(right)
            while i<n or j<m:
                if (i+1)/n<(j+1)/m:
                    faces.append([left[i%n],left[(i+1)%n],right[j%m]]);i+=1
                else:
                    faces.append([left[i%n],right[(j+1)%m],right[j%m]]);j+=1
        for ids in faces:
            tri=pts[ids];radial=tri.mean(axis=0);radial[0]=0
            if np.dot(np.cross(tri[1]-tri[0],tri[2]-tri[0]),radial)<0:ids[1],ids[2]=ids[2],ids[1]
    else:
        hull=ConvexHull(pts)
        for ids,equation in zip(hull.simplices,hull.equations):
            if np.max(abs(pts[ids,0]))<1e-12:continue
            if np.dot(np.cross(pts[ids[1]]-pts[ids[0]],pts[ids[2]]-pts[ids[0]]),equation[:3])<0:ids=ids[[0,2,1]]
            faces.append(list(ids))
    boundary=np.flatnonzero(abs(pts[:,0])<1e-12);cap_r=rr[-1]
    interior=[];step=.004
    for y in np.arange(-cap_r,cap_r+step,step):
        for z in np.arange(-cap_r,cap_r+step,step):
            if y*y+z*z<(cap_r-.7*step)**2:interior.append((0.,y,z))
    start=len(pts);pts=np.vstack([pts,np.asarray(interior)])
    ids=np.r_[boundary,np.arange(start,len(pts))];delaunay=Delaunay(pts[ids,1:])
    for f in ids[delaunay.simplices]:
        if np.cross(pts[f[1]]-pts[f[0]],pts[f[2]]-pts[f[0]])[0]<0:f=f[[0,2,1]]
        faces.append(list(f))
    return pts[np.asarray(faces)]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--alpha',type=float,default=1.4);parser.add_argument('--rim-radius',type=float,default=.010)
    parser.add_argument('--cone-rounding',type=float,default=.10);args=parser.parse_args()
    assert not list((ROOT/'geometrias').glob('*.stl')),'No sobrescribir geometrías: crear una réplica limpia'
    assert 1<=args.alpha<2 and 0<args.rim_radius<.025 and args.cone_rounding>0
    old=read_stl(ROOT/'entradas/original.stl');H=-old[:,:,0].min();R=.1
    cap=old[np.max(abs(old[:,:,0]),axis=1)<1e-10]
    v=np.unique(cap.reshape(-1,3),axis=0);angles=np.sort(np.arctan2(v[:,2],v[:,1]));assert len(angles)==128
    theta=np.linspace(0,np.pi/2,4001);t=np.sin(theta)**2;rb=args.rim_radius
    profiles={
        'A':(-H*np.cos(theta)**args.alpha,R*np.sin(theta)),
        'B':(np.r_[-rb-(H-rb)*np.cos(theta),-rb+rb*np.sin(theta[1:])],
             np.r_[R*np.sin(theta),R-rb+rb*np.cos(theta[1:])]),
        'C':(-H+H*t,R*np.sqrt(t*(t+2*args.cone_rounding)/(1+2*args.cone_rounding))) }
    profiles={k:(np.where(abs(x)<1e-14,0,x),r) for k,(x,r) in profiles.items()}
    shutil.copy2(ROOT/'entradas/original.stl',ROOT/'geometrias/O.stl')
    result={'O':metrics(old)}
    for name,profile in profiles.items():
        export(ROOT/f'geometrias/{name}.stl',surface(profile,R,angles,stitch=name=='C'))
        result[name]=metrics(read_stl(ROOT/f'geometrias/{name}.stl'))
        np.savetxt(ROOT/f'geometrias/perfil_{name}.csv',np.c_[*profile],delimiter=',',header='x_m,r_m')
    for name,m in result.items():
        assert m['closed'] and m['oriented_consistently'] and m['connected_parts']==1 and not m['degenerate_count']
        assert m['signed_volume_m3']>0 and abs(m['projected_area_x_m2']-.03140331153)<2e-9
    params=dict(H_m=float(H),R_m=R,alpha_A=args.alpha,rim_radius_B_m=rb,
        rear_disk_radius_B_m=R-rb,cone_rounding_C=args.cone_rounding,
        nose_radius_C_m=args.cone_rounding*R*R/(H*(1+2*args.cone_rounding)),
        note='B conserva proyección máxima; el disco posterior plano mide180mm de diámetro. A retessela la familia alfa1.4 con polos regulares; no es copia binaria del STL previo.')
    (ROOT/'geometrias/parametros.json').write_text(json.dumps(params,indent=2)+'\n')
    (ROOT/'resultados/geometria.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({n:{'faces':m['triangles'],'Aproj':m['projected_area_x_m2'],'volume':m['signed_volume_m3'],'min_quality':m['quality_equilateral_min']} for n,m in result.items()},indent=2))

if __name__=='__main__':main()
