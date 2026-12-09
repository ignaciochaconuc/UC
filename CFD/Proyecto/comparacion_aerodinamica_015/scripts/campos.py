"""Estela, y+ y diagnóstico espacial sobre campos ya calculados."""
from pathlib import Path
import argparse,csv,importlib.util,json,sys,re
import numpy as np
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
sys.path.insert(0,str(PROJECT/'preparacion_extension_O/scripts'))
from revisar import internal
from wall_stats import analyze as wall_analyze
from series import write
spec=importlib.util.spec_from_file_location('oldfields',PROJECT/'extension_O_010/scripts/analizar_campos.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)

def main(n):
    case=ROOT/'casos'/n;out=ROOT/'resultados'/n
    g=np.load(out/'geometria_estatica.npz');xyz=g['cell_centers'];vol=g['volumes'];owner=g['owner'];nei=g['neighbour'];nc=len(vol)
    info=json.loads((out/'localizacion_skewness.json').read_text());hot=info['adjacent_cell_ids'];region=g['skew_region_ids']
    flagged=np.array([],dtype=int);confirmed=flagged
    if n=='B':
        rows=list(csv.DictReader((PROJECT/'validacion_malla_B/ensayo_02/resultados/celdas_localizadas.csv').open()))
        flagged=np.array([int(v['cell_id']) for v in rows]);confirmed=np.array([int(v['cell_id']) for v in rows if v['topology_nonconvex']=='True'])
    boundary=[]
    for name,part in re.findall(r'(?m)^\s*(\w+)\s*\{([^}]+)\}',(case/'constant/polyMesh/boundary').read_text()):
        if 'startFace' in part:boundary.append((name,int(re.search(r'startFace\s+(\d+)',part)[1]),int(re.search(r'nFaces\s+(\d+)',part)[1])))
    times=sorted((float(t.name),t) for t in case.iterdir() if t.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?',t.name) and float(t.name)>=.002 and (t/'U').exists())
    selected={min(times,key=lambda v:abs(v[0]-t))[0] for t in [.002,.05,.1,.125,.15]}
    roi=(xyz[:,0]>0)&(xyz[:,0]<1.3)&(abs(xyz[:,1])<.2)&(abs(xyz[:,2])<.2)
    rows=[];yp=[];localized=[]
    for time,t in times:
        arrays={f:internal(t/f) for f in ['U','p','k','omega','nut']}
        assert all(np.isfinite(a).all() for a in arrays.values()),str(t)
        assert all(len(a)==nc for a in arrays.values())
        dt=float(re.search(r'(?m)^deltaT\s+([^;]+)',(t/'uniform/time').read_text())[1])
        phi=helper.flux(t/'phi',len(owner),len(nei),boundary);assert np.isfinite(phi).all()
        co=.5*dt*(np.bincount(owner,weights=abs(phi),minlength=nc)+np.bincount(nei,weights=abs(phi[:len(nei)]),minlength=nc))/vol
        assert np.isfinite(co).all()
        maxid=int(np.argmax(co))
        rev=roi&(arrays['U'][:,0]<0);central=rev&(abs(xyz[:,1])<.02)&(abs(xyz[:,2])<.02)
        row=dict(time_s=time,reversed_volume_m3=float(vol[rev].sum()),reversed_fraction_ROI=float(vol[rev].sum()/vol[roi].sum()),
            central_reverse_xmax_m=float(xyz[central,0].max()) if central.any() else None,
            Co_max=float(co.max()),Co_max_cell_id=maxid,
            Co_max_cell_x_m=float(xyz[maxid,0]),Co_max_cell_y_m=float(xyz[maxid,1]),Co_max_cell_z_m=float(xyz[maxid,2]),
            Co_max_cell_is_flagged_concave=bool(maxid in flagged),
            deltaT_s=dt,Co_maxskew_neighbourhood=float(co[region].max()),
            U_speed_max=float(np.linalg.norm(arrays['U'],axis=1).max()),k_min=float(arrays['k'].min()),
            omega_min=float(arrays['omega'].min()),nut_min=float(arrays['nut'].min()),
            p_min_Pa=float(1.184*arrays['p'].min()),p_max_Pa=float(1.184*arrays['p'].max()))
        if (t/'Co').exists():row['postCo_max_difference']=float(abs(co-internal(t/'Co')).max())
        rows.append(row)
        for label,ids in [('maxskew',region),('concave_flagged',flagged),('nonconvex_confirmed',confirmed)]:
            if not len(ids):continue
            localized.append(dict(time_s=time,region=label,cells=len(ids),Co_max=float(co[ids].max()),
                U_speed_max=float(np.linalg.norm(arrays['U'][ids],axis=1).max()),
                p_min_Pa=float(1.184*arrays['p'][ids].min()),p_max_Pa=float(1.184*arrays['p'][ids].max()),
                k_min=float(arrays['k'][ids].min()),omega_min=float(arrays['omega'][ids].min()),
                fields_finite=all(bool(np.isfinite(a[ids]).all()) for a in arrays.values())))
        wall=case/f'VTK/espejo/espejo_{t.name}.vtk'
        # B has split surface patches; its wall exports are combined explicitly below.
        wallpaths=[wall] if wall.exists() else [v for v in (case/'VTK').glob(f'espejo*/espejo*_{t.name}.vtk')]
        if wallpaths:
            from wall_stats import summarize
            values=[];areas=[]
            for path in wallpaths:
                _,_,arr=wall_analyze(path);values.append(arr['yPlus']);areas.append(arr['Area'])
            values=np.concatenate(values);areas=np.concatenate(areas)
            yp.append(dict(time_s=time,**summarize(values,areas),area_above300=float(areas[values>300].sum()/areas.sum())))
        if time in selected:
            cut,profile=helper.vtk_cut_and_profiles(case/f'VTK/{n}_{t.name}.vtk')
            x,tri,values=cut
            np.savez_compressed(out/f'corte_{t.name}.npz',xyz=x,tri=tri,U=values['U'],p=values['p'])
            np.savetxt(out/f'perfiles_{t.name}.csv',profile,delimiter=',',header='x_m,y_m,z_m,Ux,Uy,Uz,p_kinematic,Ux_over_Uinf,valid')
    write(out/'estela.csv',rows);write(out/'yPlus.csv',yp);write(out/'diagnostico_espacial.csv',localized)
    result=dict(all_saved_fields_finite=True,all_saved_k_omega_positive=all(v['k_min']>0 and v['omega_min']>0 for v in rows),
        mesh_cells=nc,mesh_skewness=info,rows=rows,yPlus=yp,localized=localized,
        ROI='0<x<1.3, |y|<0.2, |z|<0.2 m; Ux<0; native cell centres and volumes',
        caveat='Inspección de tiempos guardados; no detecta todos los picos internos. Extremo central cuantizado por la malla; concavidad conservada.')
    (out/'campos.json').write_text(json.dumps(result,indent=2))
    print(n,dict(saved_times=len(rows),last=rows[-1],finite=True))
    return result

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('design',choices=list('OABC'));main(a.parse_args().design)
