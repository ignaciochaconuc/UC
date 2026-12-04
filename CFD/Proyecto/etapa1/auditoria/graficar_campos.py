#!/usr/bin/env python3
from pathlib import Path
import sys,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.collections import LineCollection
case=Path(sys.argv[1]);out=case/'diagnostico'
for file in out.glob('corte_*.npz'):
 t=float(file.stem.split('_')[1]);d=np.load(file);xyz=d['xyz'];ids=d['tri'];tri=mtri.Triangulation(xyz[:,0],xyz[:,2],ids)
 # Hide far triangles so all plots retain useful scale near the mirror.
 centers=xyz[ids].mean(axis=1);keep=(centers[:,0]>-.35)&(centers[:,0]<.7)&(abs(centers[:,2])<.25)
 tri.set_mask(~keep)
 fig,ax=plt.subplots(figsize=(10,5));ax.triplot(tri,lw=.22,color='#334155');ax.set(xlim=(-.3,.65),ylim=(-.22,.22),aspect='equal',xlabel='x [m]',ylabel='z [m]',title='Corte y=0 (triangulado para graficar), malla del espejo');fig.tight_layout();fig.savefig(out/'malla_corte.png',dpi=200);plt.close(fig)
 if t>0:
  for field,values,label in [('U',np.linalg.norm(d['U'],axis=1),'Velocidad [m/s]'),('p',d['p'],'Presión cinemática [m²/s²]')]:
   fig,ax=plt.subplots(figsize=(10,5));im=ax.tripcolor(tri,values,shading='gouraud',cmap='viridis' if field=='U' else 'coolwarm');fig.colorbar(im,ax=ax,label=label);ax.set(xlim=(-.3,.65),ylim=(-.22,.22),aspect='equal',xlabel='x [m]',ylabel='z [m]',title=f'{field}, y=0, t={t:g} s (piloto)');fig.tight_layout();fig.savefig(out/(field+'_corte.png'),dpi=180);plt.close(fig)
for file in out.glob('pared_*.npz'):
 t=float(file.stem.split('_')[1]);d=np.load(file);xyz=d['xyz']
 for field in ['nSurfaceLayers','yPlus']:
  if field not in d:continue
  values=d[field];fig=plt.figure(figsize=(11,4.5));ax=fig.add_subplot(121,projection='3d');im=ax.scatter(*xyz.T,c=values,s=3,cmap='viridis',vmin=0);ax.set(xlabel='x [m]',ylabel='y [m]',zlabel='z [m]',title=f'{field}, t={t:g} s');ax.set_box_aspect((1,2,2));ax.view_init(elev=18,azim=-135);fig.colorbar(im,ax=ax,shrink=.7)
  ax2=fig.add_subplot(122);weights=d['Area']/d['Area'].sum()*100;ax2.hist(values,bins=np.arange(-.5,17.5) if field=='nSurfaceLayers' else 40,weights=weights,color='#176787');ax2.set(xlabel=field,ylabel='Fracción del área de pared [%]');ax2.grid(alpha=.2);fig.tight_layout();fig.savefig(out/(field+'_distribucion.png'),dpi=180);plt.close(fig)
