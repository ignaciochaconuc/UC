#!/usr/bin/env python3
"""Figuras científicas desde datos reales extraídos por extraer_campos.py.
Sin solver ni campos sintéticos; las salidas existentes se protegen por defecto.
"""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT=Path(__file__).resolve().parent
ROI=(-.20,1.20,-.25,.25)
SPEED_LIMITS=(0,60)
CP_LIMITS=(-1,1)
def sliced(data):
    points=data['points'][:,[0,2]];mean=data['UMean'];vertices,first,inv=np.unique(points,axis=0,return_index=True,return_inverse=True)
    lo=np.full((len(vertices),3),np.inf);hi=np.full_like(lo,-np.inf);np.minimum.at(lo,inv,mean);np.maximum.at(hi,inv,mean)
    assert np.max(hi-lo)<1e-7,'Puntos coincidentes con valores distintos: revisar corte'
    tri=inv[data['triangles']].copy();area=np.cross(vertices[tri[:,1]]-vertices[tri[:,0]],vertices[tri[:,2]]-vertices[tri[:,0]])
    tri=tri[abs(area)>1e-16];negative=area[abs(area)>1e-16]<0;tri[negative]=tri[negative][:,[0,2,1]]
    return mtri.Triangulation(vertices[:,0],vertices[:,1],tri),mean[first],vertices
def cut_axes(ax,name,data,legend=False):
    tri,mean,points=sliced(data);speed=np.linalg.norm(mean,axis=1);norm=Normalize(*SPEED_LIMITS)
    fill=ax.tricontourf(tri,speed,levels=np.linspace(*SPEED_LIMITS,61),cmap='viridis',norm=norm)
    ax.tricontour(tri,speed,levels=[.5*41.67],colors=['#e0e0e0'],linewidths=.85,linestyles=':')
    ax.tricontour(tri,mean[:,0],levels=[0],colors=['black'],linewidths=.85,linestyles='--')
    # Exact closed intersection of CFD wall faces with Y=0, not an idealized STL outline.
    body=data['body'][:,[0,2]];ax.add_patch(Polygon(body,closed=True,facecolor='#707070',edgecolor='#161616',linewidth=.65,zorder=5))
    ax.set(xlim=ROI[:2],ylim=ROI[2:],xlabel='$x$ [m]',ylabel='$z$ [m]');ax.set_aspect('equal');ax.set_xticks(np.arange(-.2,1.21,.2));ax.set_yticks([-.2,-.1,0,.1,.2]);ax.tick_params(labelsize=9,direction='out',length=3)
    ax.annotate('',xy=(.10,.190),xytext=(-.16,.190),arrowprops=dict(arrowstyle='-|>',color='black',lw=1))
    ax.text(-.03,.215,'$+x$, $U_\\infty=41.67$ m/s',ha='center',va='bottom',fontsize=9)
    ax.set_title(name,loc='left',fontsize=11,pad=8)
    if legend:
        handles=[Line2D([0],[0],color='black',ls='--',lw=.85,label='$\\overline{U}_x=0$'),Line2D([0],[0],color='#808080',ls=':',lw=.85,label='$|\\overline{\\mathbf{U}}|=0.5U_\\infty$')]
        ax.legend(handles=handles,loc='upper right',fontsize=8.5,frameon=True,framealpha=.94,facecolor='white',edgecolor='#cccccc',borderpad=.4,handlelength=2)
    return fill
def pressure_axes(fig,rect,data,camera,zoom):
    ax=fig.add_axes(rect,projection='3d',proj_type='ortho');xyz=data['points'];indices=data['indices'];off=data['offsets'];cp=data['Cp'];faces=[xyz[indices[off[i]:off[i+1]]] for i in range(len(off)-1)]
    norm=Normalize(*CP_LIMITS);ax.add_collection3d(Poly3DCollection(faces,facecolors=plt.get_cmap('coolwarm')(norm(cp)),edgecolors='none',linewidths=0,antialiased=False,rasterized=False,zsort='average'))
    ax.set(xlim=(-.165,.065),ylim=(-.115,.115),zlim=(-.115,.115));ax.set_box_aspect((1,1,1),zoom=zoom);ax.view_init(elev=camera[0],azim=camera[1],roll=0);ax.set_axis_off();ax.set_facecolor('white')
    return ax
def save(fig,path,overwrite=False):
    targets=[path.with_suffix('.pdf'),path.with_suffix('.png')]
    if not overwrite:
        for p in targets:assert not p.exists(),f'No sobrescribir: {p}'
    fig.savefig(targets[0],facecolor='white',transparent=False,metadata={'Title':path.name,'Subject':'Campos medios reales de casos definitivos O_969200 y B_969274; OpenFOAM v2412','Creator':'ParaView 5.11.2 / Matplotlib'})
    fig.savefig(targets[1],dpi=400,facecolor='white',transparent=False)
    plt.close(fig)
    assert b'/Subtype /Image' not in targets[0].read_bytes(),'PDF contiene imagen raster: revisar exportación'
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--sobrescribir-salidas',action='store_true',help='Sólo regeneración explícita de estas seis figuras derivadas');args=parser.parse_args()
    plt.rcParams.update({'font.family':'STIXGeneral','mathtext.fontset':'stix','font.size':10,'axes.labelsize':10,'axes.linewidth':.65,'pdf.fonttype':42,'pdf.compression':9,'savefig.facecolor':'white','figure.facecolor':'white'})
    data={n:dict(np.load(ROOT/f'datos_visualizacion/{n}_corte.npz')) for n in 'OB'}
    wall={n:dict(np.load(ROOT/f'datos_visualizacion/{n}_pared.npz')) for n in 'OB'}
    meta=json.loads((ROOT/'datos_visualizacion/metadatos.json').read_text())
    # Figure 1: one full-width longitudinal panel and an absolute velocity scale.
    fig=plt.figure(figsize=(7.10,3.80));ax=fig.add_axes([.085,.32,.88,.58]);fill=cut_axes(ax,'Diseño O · $Y=0$',data['O'],legend=True)
    cb=fig.colorbar(fill,cax=fig.add_axes([.255,.15,.52,.03]),orientation='horizontal',ticks=np.arange(0,61,10));cb.solids.set_rasterized(False);cb.set_label('$|\\overline{\\mathbf{U}}|$ [m/s]',fontsize=10);cb.ax.tick_params(labelsize=9,length=3)
    save(fig,ROOT/'velocidad_original',args.sobrescribir_salidas)
    # Figure 2: two main panels, with identical auxiliary posterior views.
    fig=plt.figure(figsize=(7.10,3.55))
    for j,n in enumerate('OB'):
        left=.01+j*.5
        pressure_axes(fig,[left,.20,.355,.70],wall[n],(25,-140),1.35)
        pressure_axes(fig,[left+.342,.37,.14,.31],wall[n],(0,0),1.20)
        fig.text(left+.028,.945,f'({chr(97+j)}) {n}',ha='left',va='top',fontsize=12)
        fig.text(left+.412,.685,'Posterior',ha='center',va='bottom',fontsize=9)
    cb=fig.colorbar(ScalarMappable(norm=Normalize(*CP_LIMITS),cmap='coolwarm'),cax=fig.add_axes([.27,.16,.46,.035]),orientation='horizontal',ticks=[-1,-.5,0,.5,1]);cb.solids.set_rasterized(False);cb.set_label('$C_p=(\\overline{p}_{kin}-p_{kin,ref})/(U_\\infty^2/2)$',fontsize=10);cb.ax.tick_params(labelsize=9,length=3)
    save(fig,ROOT/'presion_O_B',args.sobrescribir_salidas)
    # Figure 3: exactly the same world-coordinate ROI, pixel scale and colour scale.
    fig=plt.figure(figsize=(7.10,5.62));a=fig.add_axes([.085,.555,.79,.35]);b=fig.add_axes([.085,.12,.79,.35])
    fill=cut_axes(a,'(a) O · $Y=0$',data['O'],legend=True);cut_axes(b,'(b) B · $Y=0$',data['B'],legend=True);a.set_xlabel('');a.tick_params(labelbottom=False)
    cb=fig.colorbar(fill,cax=fig.add_axes([.90,.215,.018,.62]),ticks=np.arange(0,61,10));cb.solids.set_rasterized(False);cb.set_label('$|\\overline{\\mathbf{U}}|$ [m/s]',fontsize=10);cb.ax.tick_params(labelsize=9,length=3)
    save(fig,ROOT/'estelas_O_B',args.sobrescribir_salidas)
    print('Exportadas tres figuras PDF vectoriales y PNG400dpi.')
if __name__=='__main__':main()
