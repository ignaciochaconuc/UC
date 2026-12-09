#!/usr/bin/env python3
"""Ensayo autorizado: SOLO B, sin solver CFD. Presupuesto común de 300 s y 4 GiB."""
from pathlib import Path
import os,time,json,signal,subprocess,re,resource
ROOT=Path(__file__).resolve().parents[1]
COMMANDS=[('verificarDict',['foamDictionary','system/snappyHexMeshDict','-expand']),('blockMesh',['blockMesh']),('snappyHexMesh',['snappyHexMesh']),('checkMesh',['checkMesh']),('checkQuality',['checkMesh','-meshQuality']),('checkExtended',['checkMesh','-allGeometry','-allTopology','-writeSets','-writeSurfaces']),('vtkLayers',['foamToVTK','-time','0','-fields','(nSurfaceLayers thickness thicknessFraction)','-useTimeName','-noFunctionObjects'])]
COMMANDS += [(name, [os.environ.get('PYTHON_EXECUTABLE','/usr/bin/python3'),str(ROOT/'scripts'/script)]) for name,script in [('medirCapas','medir_capas_calidad.py'),('localizar','localizar.py'),('soporte','refinar_soporte.py'),('aristas','probar_aristas.py')]]
def rss_tree(pid):
    t={}
    for p in Path('/proc').glob('[0-9]*'):
        try:
            a=(p/'stat').read_text().rpartition(') ')[2].split();t[int(p.name)]=(int(a[1]),int(a[21])*os.sysconf('SC_PAGE_SIZE'))
        except (OSError,ValueError,IndexError):pass
    ids={pid}
    for _ in range(8):ids|={i for i,(parent,rss) in t.items() if parent in ids}
    return sum(t.get(i,(0,0))[1] for i in ids)
def launch_limits():
    os.nice(5)
    # Barrera adicional de espacio virtual por comando, independiente del monitor RSS.
    resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,4*1024**3))
def main():
    assert os.environ.get('WM_PROJECT_VERSION')=='14'
    c=ROOT/'caso_B';assert not (c/'constant/polyMesh').exists()
    logs=c/'logs';logs.mkdir(exist_ok=False);start=time.monotonic();records=[];status='EN_EJECUCION'
    try:
        for label,cmd in COMMANDS:
            assert time.monotonic()-start<295,'Presupuesto de tiempo agotado antes de otra etapa'
            t0=time.monotonic();peak=0;reason=None;stop=None;samples=[]
            with (logs/(label+'.log')).open('x') as out:
                p=subprocess.Popen(cmd,cwd=c,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=launch_limits,env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
                while p.poll() is None:
                    elapsed=time.monotonic()-start;rss=rss_tree(os.getpid());peak=max(peak,rss)
                    free=int(re.search(r'MemAvailable:\s*(\d+)',Path('/proc/meminfo').read_text())[1])*1024
                    samples.append([elapsed,rss,free])
                    if reason is None:
                        if elapsed>=295:reason='parada_anticipada_295s_para_respetar_300s'
                        elif rss>=int(3.8*1024**3):reason='parada_anticipada_RSS_3.8GiB_para_respetar_4GiB'
                        elif free<3*1024**3:reason='reserva_RAM_3GiB'
                        if reason:
                            stop=time.monotonic()
                            try:os.killpg(p.pid,signal.SIGINT)
                            except ProcessLookupError:pass
                    if reason and (elapsed>=300 or time.monotonic()-stop>=3):
                        try:os.killpg(p.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                    time.sleep(.1)
            rec=dict(command=cmd,cwd=str(c),wall_seconds=time.monotonic()-t0,total_elapsed_s=time.monotonic()-start,peak_aggregate_RSS_MiB=peak/1024**2,reason=reason,returncode=p.returncode,samples=samples)
            records.append(rec);(logs/(label+'.resources.json')).write_text(json.dumps(rec,indent=2)+'\n')
            print(label,{k:v for k,v in rec.items() if k!='samples'},flush=True)
            if reason or p.returncode:raise RuntimeError(f'{label}: {reason or p.returncode}')
        status='MALLADO_Y_VALIDACION_GEOMETRICA_TERMINADOS_SIN_CFD'
    except Exception as e:
        status='DETENIDO: '+str(e);raise
    finally:
        (ROOT/'auditoria/ejecucion.json').write_text(json.dumps(dict(status=status,CFD_executed=False,wall_seconds=time.monotonic()-start,commands=[{k:v for k,v in v.items() if k!='samples'} for v in records]),indent=2)+'\n')
if __name__=='__main__':main()
