#!/usr/bin/env python3
"""SOLO mallado de B, para ejecutar después de autorización; nunca llama un solver CFD."""
from pathlib import Path
import json,os,signal,subprocess,time,re,sys
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT.parent/'exploracion_geometrias'
sys.path.insert(0,str(SOURCE/'scripts'))
from wall_stats import analyze
import vtk

def memory(pid):
    table={}
    for p in Path('/proc').glob('[0-9]*'):
        try:
            s=(p/'stat').read_text().rpartition(') ')[2].split();table[int(p.name)]=(int(s[1]),int(s[21])*os.sysconf('SC_PAGE_SIZE'))
        except (OSError,ValueError,IndexError):pass
    ids={pid}
    for i in range(5):ids|={p for p,(pp,rss) in table.items() if pp in ids}
    return sum(table.get(p,(0,0))[1] for p in ids)

def main():
    assert os.environ.get('WM_PROJECT_VERSION')=='14'
    c=ROOT/'casos_mallado/B';assert not (c/'constant/polyMesh').exists(),'No sobrescribir una malla anterior'
    start=time.monotonic();records=[];logs=c/'logs';logs.mkdir(exist_ok=True)
    commands=[('blockMesh',['blockMesh']),('snappyHexMesh',['snappyHexMesh']),('checkMesh',['checkMesh']),('checkQuality',['checkMesh','-meshQuality']),('checkExtended',['checkMesh','-allGeometry','-allTopology','-writeSets','-writeSurfaces']),('vtkLayers',['foamToVTK','-time','0','-fields','(nSurfaceLayers thickness thicknessFraction)','-useTimeName','-noFunctionObjects'])]
    try:
        for label,cmd in commands:
            log=logs/(label+'.log');peak=0;reason=None;terminated=None
            with log.open('x') as out:
                p=subprocess.Popen(cmd,cwd=c,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=lambda:os.nice(5),env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
                while p.poll() is None:
                    rss=memory(p.pid);peak=max(peak,rss)
                    available=int(re.search(r'MemAvailable:\s*(\d+)',Path('/proc/meminfo').read_text())[1])*1024
                    if not reason:
                        if time.monotonic()-start>300:reason='limite_total_300_s'
                        elif rss>4*1024**3:reason='limite_RSS_4_GiB'
                        elif available<3*1024**3:reason='reserva_RAM_3_GiB'
                        if reason:terminated=time.monotonic();os.killpg(p.pid,signal.SIGINT)
                    elif time.monotonic()-terminated>10:
                        try:os.killpg(p.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                    time.sleep(.25)
            records.append(dict(command=cmd,returncode=p.returncode,reason=reason,peak_RSS_MiB=peak/1024**2,total_elapsed_s=time.monotonic()-start))
            if p.returncode or reason:raise RuntimeError(f'{label}: {reason or p.returncode}')
        standard=(logs/'checkMesh.log').read_text();quality=(logs/'checkQuality.log').read_text();extended=(logs/'checkExtended.log').read_text()
        cells=int(re.search(r'cells:\s*(\d+)',standard)[1]);assert cells<=350000,'Excede objetivo de celdas'
        app=vtk.vtkAppendPolyData();readers=[]
        for patch in ['espejo_frente','espejo_posterior']:
            path=c/f'VTK/{patch}/{patch}_0.vtk';assert path.exists(),path
            rd=vtk.vtkPolyDataReader();rd.SetFileName(str(path));rd.ReadAllScalarsOn();rd.Update();app.AddInputData(rd.GetOutput());readers.append(rd)
        app.Update();wall=ROOT/'resultados/B_pared_revision.vtk';writer=vtk.vtkPolyDataWriter();writer.SetFileName(str(wall));writer.SetInputData(app.GetOutput());writer.Write()
        layers,_,_=analyze(wall);(ROOT/'resultados/B_capas_revision.json').write_text(json.dumps(layers,indent=2)+'\n')
        # La aceptación no se deduce del retorno de checkMesh, que puede devolver 0 con fallos.
        passed=all('Mesh OK.' in t for t in [standard,quality,extended])
        status=dict(status='MALLADA_PENDIENTE_REVISION',cells=cells,all_mesh_checks_pass=passed,
            layers=layers['regions'],CFD_executed=False,yPlus_new=None,
            note='No hay y+ nuevo: requiere flujo. La cobertura no compensa ningún fallo geométrico.')
        (ROOT/'resultados/B_mallado_revision.json').write_text(json.dumps(status,indent=2)+'\n')
        print(json.dumps(status,indent=2))
    finally:
        (ROOT/'auditoria/mallado_B_recursos.json').write_text(json.dumps(records,indent=2)+'\n')
if __name__=='__main__':main()
