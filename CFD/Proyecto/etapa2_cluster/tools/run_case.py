#!/usr/bin/env python3
"""Lanzador general sin gestor de colas. Sin --execute solo muestra el plan."""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
from common import load,save,mesh_digest,mesh_config_digest,physics_digest,verify_certificate,digest

TOOLS=Path(__file__).resolve().parent

def require(condition,message):
    if not condition: raise RuntimeError(message)

def latest(case):
    dirs=[p for p in case.iterdir() if p.is_dir() and re.fullmatch(r'[0-9.eE+-]+',p.name)]
    return max(dirs,key=lambda p:float(p.name)) if dirs else None

def assert_fresh(case):
    require(not list(case.glob('processor[0-9]*')), 'Hay particiones previas; no se sobrescriben')
    require(not list(case.glob('processors*')), 'Formato collated no admitido por este lanzador')
    require(not any(p.is_dir() and re.fullmatch(r'[0-9.eE+-]+',p.name) and float(p.name)>0
                    for p in case.iterdir()), 'Hay tiempos previos; usar resume o un caso nuevo')

def assert_wall(case):
    text=(case/'constant/polyMesh/boundary').read_text()
    sections=re.findall(r'(?m)^\s*(espejo\w*)\s*\{([^}]*)\}',text)
    count=0
    for name,body in sections:
        require(re.search(r'\btype\s+wall\s*;',body) is not None,'El espejo no es wall')
        count+=int(re.search(r'\bnFaces\s+(\d+)',body)[1])
    require(count>0,'No hay caras de pared del espejo')
    return count

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['mesh-snap','mesh-layers','solve','resume','export'])
    p.add_argument('--case',type=Path,required=True)
    p.add_argument('--execute',action='store_true',help='Solo después de autorización de ejecución')
    p.add_argument('--cluster-config',type=Path)
    p.add_argument('--np',type=int)
    p.add_argument('--selection',type=Path,help='Decisiones de dominio/dt/duración para producción')
    args=p.parse_args();case=args.case.resolve();meta=load(case/'case.json')
    plan={'case':str(case),'action':args.action,'role':meta['role'],
          'execute':args.execute,'nproc':args.np,'status':'NO_VALIDADO',
          'note':'Mallado serial por etapas; flujo MPI. No envía trabajos a ningún gestor.'}
    print(json.dumps(plan,indent=2),flush=True)
    if not args.execute: return
    require(args.cluster_config is not None,'Falta --cluster-config con datos verificados del clúster')
    cluster=load(args.cluster_config)
    require(cluster.get('environment_verified') is True,'Entorno del clúster aún no verificado')
    require(os.environ.get('WM_PROJECT_VERSION')=='14' and os.environ.get('WM_PROJECT')=='OpenFOAM',
            'Cargar OpenFOAM Foundation14 y su MPI compatible antes de ejecutar')
    require(args.np is not None and args.np>0,'Especificar --np según la asignación real del clúster')
    if args.action.startswith('mesh-'): require(args.np==1,'Este flujo de mallado es serial; asignar un proceso y memoria suficiente')
    if cluster.get('allocated_tasks') is not None:
        require(args.np<=cluster['allocated_tasks'],'np excede la asignación declarada')
    if args.np>1:
        require(cluster.get('mpi_abi_verified') is True,'Verificar compatibilidad de MPI con Foundation14')
    if meta['role']=='time' and args.action.startswith('mesh-'):
        raise RuntimeError('Casos temporales: importar exactamente la malla validada de malla/media, no remallar')
    art=case/'artifacts';art.mkdir(exist_ok=True)
    with (art/'case.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run=art/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')+'_'+args.action)
        run.mkdir()
        shutil.copytree(case/'system',run/'system_used')
        for filename in ['case.json','constant/physicalProperties','constant/momentumTransport']:
            shutil.copy2(case/filename,run/Path(filename).name)
        shutil.copy2(args.cluster_config,run/'cluster_used.json')
        save(run/'configuration.json',dict(mesh_config_digest=mesh_config_digest(case),
            physics_digest=physics_digest(case),control_sha256=digest([case/'system/controlDict']),
            np=args.np,action=args.action))
        def call(cmd,name,monitor=False):
            require(shutil.which(cmd[0]) is not None,f'Herramienta ausente: {cmd[0]}')
            save(run/(name+'.command.json'),cmd)
            with (run/(name+'.log')).open('x') as out:
                proc=subprocess.Popen(cmd,cwd=case,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                    text=True,bufsize=1,start_new_session=True,
                    env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
                stopped=[]
                def stop(reason):
                    if stopped: return
                    stopped.append(reason)
                    save(run/'STOP_REQUESTED.json',{'reason':reason})
                    subprocess.run(['foamDictionary','system/controlDict','-entry','stopAt','-set','writeNow'],
                                   cwd=case,stdout=out,stderr=subprocess.STDOUT,check=True)
                previous={}
                if monitor:
                    for sig in [signal.SIGINT,signal.SIGTERM]:
                        previous[sig]=signal.signal(sig,lambda s,f:stop('señal '+str(s)))
                try:
                    for line in proc.stdout:
                        out.write(line);out.flush();print(line,end='',flush=True)
                        if monitor:
                            m=re.search(r'Courant Number mean: [\deE.+-]+ max: ([\deE.+-]+)',line)
                            # Política conservadora: flujo fijo no excede0.7; piloto admite5% por ajuste previo.
                            if m and float(m[1])>(.735 if meta['role']=='validation' else .7):
                                stop('Courant excedió política; revisar dt antes de continuar')
                    code=proc.wait()
                finally:
                    for sig,handler in previous.items():signal.signal(sig,handler)
                save(run/(name+'.exit.json'),{'returncode':code,'stopped':stopped})
                require(code==0,f'{name} terminó con código{code}; revisar log')
                require(not stopped,'Ensayo detenido; NO consta como completado')
            return run/(name+'.log')
        def check(name,flags):
            f=call(['checkMesh',*flags],name)
            require('Mesh OK.' in f.read_text(),f'{name} no aprueba; no continuar automáticamente')
        if args.action=='mesh-snap':
            assert_fresh(case)
            require(not (case/'constant/polyMesh').exists(),'Ya existe polyMesh: conservarlo y crear un caso nuevo')
            surface=call(['surfaceCheck','constant/geometry/espejo.stl'],'surfaceCheck').read_text()
            require('Surface is closed.' in surface and 'Surface has no illegal triangles.' in surface
                    and re.search(r'Number of unconnected parts\s*:\s*1\b',surface), 'Superficie no cerrada/válida/conectada')
            call(['blockMesh'],'blockMesh')
            call(['surfaceFeatures'],'surfaceFeatures')
            call(['snappyHexMesh','-dict','system/snappyHexMeshDict.snap'],'snappy_snap')
            assert_wall(case)
            check('check_snap',['-meshQuality','-time','0'])
            save(art/'snap_complete.json',dict(mesh_digest=mesh_digest(case),mesh_config_digest=mesh_config_digest(case),run=str(run.relative_to(case))))
        elif args.action=='mesh-layers':
            assert_fresh(case);verify_certificate(case,'artifacts/snap_complete.json')
            require(not (art/'layers_complete.json').exists(),'Ya existe inserción de capas; no sobrescribir')
            backup=run/'pre_layers';backup.mkdir()
            shutil.copytree(case/'constant/polyMesh',backup/'polyMesh')
            shutil.copytree(case/'0',backup/'0')
            call(['snappyHexMesh','-dict','system/snappyHexMeshDict.layers'],'snappy_layers')
            assert_wall(case)
            # Ejecutar los tres controles aunque uno falle, conservando evidencias completas.
            checks={}
            for name,flags in [('check_standard',[]),('check_quality',['-meshQuality']),
                               ('check_extended',['-allGeometry','-allTopology','-writeSets','-writeSurfaces'])]:
                f=call(['checkMesh',*flags],name);checks[name]='Mesh OK.' in f.read_text()
            save(art/'layers_complete.json',dict(mesh_digest=mesh_digest(case),
                mesh_config_digest=mesh_config_digest(case),run=str(run.relative_to(case)),checks=checks,
                status='REQUIERE_REVISION_DE_CAPAS_Y_CALIDAD'))
            print('Capas generadas, NO aceptadas. Exportar VTK de pared y ejecutar wall_stats/review_mesh.')
        elif args.action in ['solve','resume']:
            verify_certificate(case,'artifacts/mesh_accepted.json')
            if meta['role']!='validation':
                verify_certificate(case,'artifacts/wall_validated.json')
                require(args.selection is not None,'Falta selección documentada de dominio, dt y ventana estadística')
                selection=load(args.selection)
                require(selection.get('confirmed') is True,'Selección de estudio aún provisional')
                require(selection['study_parameters'][meta['name']]['dt_s']==meta['dt_s'],'dt de selección no coincide')
                require(selection['study_parameters'][meta['name']]['end_s']==meta['end_s'],'endTime de selección no coincide')
                start=selection['statistics_start_s'];end=selection['statistics_end_s']
                require(0<start<end<=meta['end_s'],'Ventana estadística inválida')
                if meta['role'] in ['mesh','time']:
                    require(selection['selected_lateral_m']==meta['lateral_m'],'Primero regenerar configuración para el dominio seleccionado')
                    require(selection.get('selected_domain_extensions',{})==meta['domain_extensions'],'Extensiones del dominio no coinciden con la selección')
                shutil.copy2(args.selection,run/'selection.json')
            control=(case/'system/controlDict').read_text()
            require(re.search(r'\bstopAt\s+endTime\s*;',control) is not None,'Revisar stopAt antes de reanudar')
            require(re.search(r'\bendTime\s+([^;]+)',control) and
                    float(re.search(r'\bendTime\s+([^;]+)',control)[1])==meta['end_s'],'controlDict difiere de metadatos')
            if meta['dt_s'] is not None:
                require(re.search(r'\badjustTimeStep\s+no\s*;',control) is not None,'Estudio requiere dt fijo')
                require(float(re.search(r'\bdeltaT\s+([^;]+)',control)[1])==meta['dt_s'],'deltaT difiere de metadatos')
            parts=sorted(case.glob('processor[0-9]*'))
            require(not list(case.glob('processors*')),'No mezclar formato collated con este flujo')
            if args.action=='solve':
                assert_fresh(case)
                call(['foamDictionary','system/decomposeParDict','-entry','numberOfSubdomains','-set',str(args.np)],'set_np')
                if args.np>1:call(['decomposePar','-fileHandler','uncollated','-time','0'],'decompose')
                save(art/'decomposition.json',dict(mesh_digest=mesh_digest(case),
                    mesh_config_digest=mesh_config_digest(case),np=args.np,
                    processor_meshes={str(i):mesh_digest(case/f'processor{i}') for i in range(args.np)} if args.np>1 else {}))
            else:
                decomposition=verify_certificate(case,'artifacts/decomposition.json')
                require(decomposition['np']==args.np,'Conservar np del checkpoint')
                if args.np>1:
                    require({p.name for p in parts}=={f'processor{i}' for i in range(args.np)},'Reanudar con las mismas particiones/np')
                    times=[latest(part) for part in parts]
                    require(all(mesh_digest(case/f'processor{i}')==decomposition['processor_meshes'][str(i)] for i in range(args.np)),
                            'Cambió una malla de procesador; revisar antes de reiniciar')
                    require(all(times) and len({p.name for p in times})==1,'Tiempos inconsistentes entre ranks; preservar y revisar antes de reiniciar')
                else:
                    require(not parts,'Caso descompuesto; conservar el mismo np')
                    times=[latest(case)]
                for time in times:
                    require(time is not None and float(time.name)>0,'No hay checkpoint para continuar')
                    require(float(time.name)<meta['end_s'],'Ya se alcanzó endTime; cambiar duración de forma documentada')
                    for field in ['U','p','k','omega','nut']:
                        require((time/field).is_file() and (time/field).stat().st_size>0,f'Checkpoint incompleto: {time/field}')
            command=['foamRun','-fileHandler','uncollated','-solver','incompressibleFluid']
            if args.np>1:
                mpi=cluster.get('mpi_command')
                require(isinstance(mpi,list) and mpi and any('{np}' in x for x in mpi),'Configurar mpi_command con {np}, compatible con el clúster')
                command=[x.replace('{np}',str(args.np)) for x in mpi]+command+['-parallel']
            call(command,'solver',monitor=True)
            # Reconstrucción es explícita con export: no duplica automáticamente grandes campos.
            save(run/'solver_returned.json',{'note':'Verificar tiempo final y estadísticas; retorno0 no significa convergencia aerodinámica'})
        elif args.action=='export':
            parts=list(case.glob('processor[0-9]*'))
            if parts:call(['reconstructPar','-fileHandler','uncollated','-newTimes'],'reconstruct')
            if (case/'VTK').exists():shutil.move(str(case/'VTK'),str(run/'VTK_previous'))
            call(['foamToVTK','-useTimeName','-fields',
                  '(U p k omega nut yPlus nSurfaceLayers thickness thicknessFraction UMean pMean UPrime2Mean pPrime2Mean)','-noFunctionObjects'],'foamToVTK')
            cert=art/'vtk_export.json'
            if cert.exists():shutil.move(str(cert),str(run/'vtk_export_previous.json'))
            save(cert,dict(mesh_digest=mesh_digest(case),mesh_config_digest=mesh_config_digest(case),
                physics_digest=physics_digest(case),run=str(run.relative_to(case))))
        save(run/'finished.json',{'action':args.action,'result':'COMMANDS_COMPLETED_NOT_SCIENTIFIC_CONVERGENCE'})

if __name__=='__main__':
    try:main()
    except (RuntimeError,AssertionError,FileNotFoundError,KeyError,BlockingIOError) as e:
        print('DETENIDO: '+str(e),file=sys.stderr);sys.exit(2)
