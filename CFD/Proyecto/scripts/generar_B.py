#!/usr/bin/env python3
"""B nuevo: afín Z=Zmedio+0.6(Z-Zmedio); X/Y se conservan exactamente."""
from pathlib import Path
import struct,json,hashlib,argparse
import numpy as np
from stl_utils import read_stl,metrics
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();source=ROOT/'geometrias/O.stl';dest=ROOT/'geometrias/B.stl'
 o=read_stl(source);center=float((o[:,:,2].min()+o[:,:,2].max())/2);b=o.copy();b[:,:,2]=center+.6*(b[:,:,2]-center)
 if not a.check:
  with dest.open('x') as f:
   f.write('solid B_semielipsoide_Z06_metres\n')
   for v in b:
    normal=np.cross(v[1]-v[0],v[2]-v[0]);normal=normal/np.linalg.norm(normal)
    f.write('facet normal '+' '.join(format(x,'.17g') for x in normal)+'\nouter loop\n')
    for point in v:f.write('vertex '+' '.join(format(x,'.17g') for x in point)+'\n')
    f.write('endloop\nendfacet\n')
   f.write('endsolid B_semielipsoide_Z06_metres\n')
 n=read_stl(dest);assert np.array_equal(n[:,:,:2],o[:,:,:2]);assert np.max(abs(n[:,:,2]-b[:,:,2]))<5e-9
 om=metrics(o);bm=metrics(n)
 for m in [om,bm]:assert m['closed'] and m['oriented_consistently'] and m['connected_parts']==1 and m['degenerate_count']==0 and m['signed_volume_m3']>0
 dims=np.ptp(n.reshape(-1,3),axis=0);original_dims=np.ptp(o.reshape(-1,3),axis=0);assert np.allclose(dims,original_dims*[1,1,.6],atol=1e-12,rtol=0);assert np.allclose(dims,[.1,.2,.12],atol=7e-5,rtol=0)
 assert abs(bm['signed_volume_m3']/om['signed_volume_m3']-.6)<1e-7
 data={name:metrics(read_stl(ROOT/f'geometrias/{name}.stl')) for name in 'OABC'}
 # Stored normals must agree with cross products of the transformed triangles.
 raw=dest.read_bytes()
 import re
 stored=np.array([list(map(float,v.split())) for v in re.findall(r'facet normal ([^\n]+)',raw.decode())])
 nn=np.cross(n[:,1]-n[:,0],n[:,2]-n[:,0]);nn/=np.linalg.norm(nn,axis=1)[:,None];agreement=np.einsum('ij,ij->i',nn,stored)
 assert agreement.min()>.99999
 result=dict(designs=data,transformation=dict(z_factor=.6,z_mid_m=center,X_identical=True,Y_identical=True,max_z_rounding_m=float(abs(n[:,:,2]-b[:,:,2]).max())),O_dimensions_XYZ_m=original_dims.tolist(),B_dimensions_XYZ_m=dims.tolist(),dimension_note='Nominal 100x200x120 mm; extremos discretizados heredados de O sin reescalar X/Y.',volume_ratio=bm['signed_volume_m3']/om['signed_volume_m3'],frontal_area_ratio=bm['projected_area_x_m2']/om['projected_area_x_m2'],B_analytic_volume_m3=2*np.pi*.1*.1*.06/3,B_analytic_frontal_area_m2=np.pi*.1*.06,normal_dot_min=float(agreement.min()),common_reference_area_m2=.03140331153,source_O_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),B_sha256=hashlib.sha256(raw).hexdigest())
 (ROOT/'resultados/geometria.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='designs'},indent=2))
 if not a.check:figures(o,n)
def figures(o,b):
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from mpl_toolkits.mplot3d.art3d import Poly3DCollection
 out=ROOT/'resultados/figuras';out.mkdir(exist_ok=True)
 fig=plt.figure(figsize=(13,4),constrained_layout=True);ax1=fig.add_subplot(131);ax2=fig.add_subplot(132);ax3=fig.add_subplot(133,projection='3d')
 for name,tri,color in [('O',o,'tab:blue'),('B achatado',b,'tab:orange')]:
  cap=tri[np.max(abs(tri[:,:,0]),axis=1)<1e-10].reshape(-1,3);ang=np.arctan2(cap[:,2]/(.1 if name=='O' else .06),cap[:,1]/.1);from scipy.spatial import ConvexHull; hull=ConvexHull(cap[:,1:]);v=cap[hull.vertices];v=np.vstack([v,v[0]]);ax1.plot(v[:,1]*1000,v[:,2]*1000,c=color,label=name)
  points=np.unique(tri.reshape(-1,3),axis=0);hull=ConvexHull(points[:,[0,2]]);v=points[hull.vertices];v=np.vstack([v,v[0]]);ax2.plot(v[:,0]*1000,v[:,2]*1000,color=color,label=name)
  ax3.add_collection3d(Poly3DCollection(tri*1000,facecolor=color,edgecolor='none',alpha=.25))
 ax1.set(title='Frontal · flujo +x',xlabel='Y [mm]',ylabel='Z [mm]');ax2.set(title='Lateral · profundidad conservada',xlabel='X [mm]',ylabel='Z [mm]')
 for ax in [ax1,ax2]:ax.set_aspect('equal');ax.grid(alpha=.2);ax.legend()
 ax3.set(xlim=(-110,5),ylim=(-110,110),zlim=(-110,110),xlabel='X [mm]',ylabel='Y [mm]',zlabel='Z [mm]',title='Isométrica');ax3.set_box_aspect((.115,.22,.22));ax3.view_init(22,-45)
 for ext in ['png','pdf']:fig.savefig(out/f'geometria_O_B.{ext}',dpi=170,bbox_inches='tight')
 plt.close(fig)
if __name__=='__main__':main()
