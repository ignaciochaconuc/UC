#!/usr/bin/env python3
"""Figuras de campos existentes, sin CFD."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
def save(fig,n):
    for ext in ['png','pdf']:fig.savefig(ROOT/f'figuras/{n}.{ext}',dpi=180,bbox_inches='tight')
    plt.close(fig)
def main():
    for n in 'OABC':
        a=np.genfromtxt(ROOT/f'resultados/{n}_concavidad.csv',delimiter=',',names=True,dtype=None,encoding='utf8');radius=np.hypot(a['y_m'],a['z_m']);positive=a['max_plane_cos']>1e-5
        fig,ax=plt.subplots(figsize=(8,3));ax.scatter(a['x_m'][~positive],radius[~positive],s=3,c='#888888',label='Casi coplanares');ax.scatter(a['x_m'][positive],radius[positive],s=3,c='#c23b2b',label='Concavidad positiva');ax.set(xlabel='x [m]',ylabel='Radio al eje x [m]',title=f'{n}: celdas del set concaveCells, malla anterior');ax.legend(markerscale=3);ax.grid(alpha=.2);save(fig,f'{n}_concavidad')
    b=np.genfromtxt(ROOT/'resultados/B_pared.csv',delimiter=',',names=True)
    fig,axes=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
    for ax,field,label in zip(axes,['layers','yPlus'],['Capas efectivas','y+ a t=0,002 s']):
        im=ax.scatter(b['x_m']*1000,np.hypot(b['y_m'],b['z_m'])*1000,c=b[field],s=7,cmap='viridis');ax.set(xlabel='x [mm]',ylabel='Radio [mm]',title='B anterior: '+label);fig.colorbar(im,ax=ax)
    save(fig,'B_pared_anterior')
    cost=json.loads((ROOT/'resultados/coste_O.json').read_text());rows=cost['targets'];x=np.array([r['end_s'] for r in rows]);low=np.array([r['late_model_minutes'] for r in rows]);high=np.array([r['full_run_model_minutes'] for r in rows]);upper=np.array([r['planning_upper_1p5_minutes'] for r in rows])
    fig,ax=plt.subplots(figsize=(7,4));ax.fill_between(x,low,high,alpha=.3,label='Extrapolación malla O actual');ax.plot(x,upper,'--',label='Cota de planificación: +50 %');ax.axvline(.05,color='#a52a2a',label='Propuesta: t final=0,05 s');ax.set(xlabel='Tiempo físico final [s]',ylabel='Minutos adicionales desde 0,002 s',title='Estimación, sin ejecutar CFD');ax.grid(alpha=.2);ax.legend();save(fig,'coste_O')
if __name__=='__main__':main()
