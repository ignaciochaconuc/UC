#!/usr/bin/env python3
"""Ejecución autorizada local y secuencial, con límites, checkpoints y logs nuevos."""
import argparse,datetime,json,os,re,signal,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NUMBER=r'[-+\deE.]+'

def family(pid):
    table={}
    for p in Path('/proc').glob('[0-9]*'):
        try:
            s=(p/'stat').read_text().rpartition(') ')[2].split()
            table[int(p.name)]=(int(s[1]),int(s[21])*os.sysconf('SC_PAGE_SIZE'))
        except (OSError,ValueError,IndexError):pass
    ids={pid}
    for i in range(5):ids|={p for p,(parent,rss) in table.items() if parent in ids}
    return ids,sum(table.get(p,(0,0))[1] for p in ids)

def available():
    m=re.search(r'MemAvailable:\s*(\d+)',Path('/proc/meminfo').read_text())
    return int(m[1])*1024

def run(case,cmd,label,limit,solver=False):
    logs=case/'logs';logs.mkdir(exist_ok=True);log=logs/(label+'.log')
    if log.exists():raise RuntimeError('Log ya existe: '+str(log))
    with (ROOT/'auditoria/comandos.jsonl').open('a') as ledger:
        ledger.write(json.dumps(dict(time=datetime.datetime.now().astimezone().isoformat(),cwd=str(case),command=cmd,log=str(log),limit_s=limit))+'\n')
    start=time.monotonic();peak=0;reason=None;stop_at=None;samples=[]
    with log.open('x') as out:
        proc=subprocess.Popen(cmd,cwd=case,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,
            env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'},preexec_fn=lambda:os.nice(5))
        while proc.poll() is None:
            elapsed=time.monotonic()-start;ids,rss=family(proc.pid);peak=max(peak,rss)
            samples.append((elapsed,rss,available()))
            if not reason:
                if elapsed>limit:reason='limite_tiempo'
                elif rss>4*1024**3:reason='limite_RSS_4GiB'
                elif samples[-1][2]<3*1024**3:reason='reserva_RAM_3GiB'
                if reason:
                    stop_at=elapsed
                    if solver:
                        subprocess.run(['foamDictionary','system/controlDict','-entry','stopAt','-set','writeNow'],cwd=case,stdout=out,stderr=subprocess.STDOUT)
                    else:os.killpg(proc.pid,signal.SIGINT)
            if reason and elapsed-stop_at>20:
                for pid in ids:
                    try:os.kill(pid,signal.SIGTERM if elapsed-stop_at<25 else signal.SIGKILL)
                    except ProcessLookupError:pass
            time.sleep(.5)
        code=proc.wait()
    report=dict(command=cmd,wall_seconds=time.monotonic()-start,peak_RSS_MiB=peak/1024**2,
        reason=reason,returncode=code,samples=samples)
    (logs/(label+'.resources.json')).write_text(json.dumps(report,indent=2)+'\n')
    if code or reason:raise RuntimeError(f'{case.name}/{label}: {reason or code}, datos conservados')
    return report

def change(case,key,value):
    subprocess.run(['foamDictionary','system/controlDict','-entry',key,'-set',str(value)],cwd=case,check=True,stdout=subprocess.DEVNULL)

def mesh(case):
    if (case/'constant/polyMesh').exists():raise RuntimeError('No sobrescribir malla existente')
    total=time.monotonic()
    for f in [*list((case/'0').iterdir()),*list((case/'system').iterdir()),case/'constant/physicalProperties',case/'constant/momentumTransport']:
        subprocess.run(['foamDictionary',str(f.relative_to(case)),'-expand'],cwd=case,check=True,stdout=subprocess.DEVNULL)
    for cmd,label in [(['surfaceCheck','-checkSelfIntersection','constant/geometry/espejo.stl'],'surfaceCheck'),
                      (['blockMesh'],'blockMesh'),(['surfaceFeatures'],'surfaceFeatures'),(['snappyHexMesh'],'snappyHexMesh'),
                      (['checkMesh'],'checkMesh'),(['checkMesh','-meshQuality'],'checkQuality'),
                      (['checkMesh','-allGeometry','-allTopology','-writeSets','-writeSurfaces'],'checkExtended')]:
        run(case,cmd,label,max(1,120-(time.monotonic()-total)))
    s=(case/'logs/checkMesh.log').read_text();q=(case/'logs/checkQuality.log').read_text();e=(case/'logs/checkExtended.log').read_text()
    assert 'Mesh OK.' in s and 'Mesh OK.' in q,'Malla no aceptable según controles estándar/configurados'
    assert 'Face tets OK.' in e and 'Cell volumes OK.' in e and 'Face pyramids OK.' in e,'Descomposición geométrica inválida'
    flags=[l.strip() for l in e.splitlines() if '***' in l]
    assert all('Concave cells' in l for l in flags),'Hay fallos ampliados distintos de concavidad de poliedros'
    cells=int(re.search(r'cells:\s*(\d+)',s)[1]);assert cells<=200000,'Exceso de celdas para el presupuesto local'
    report=dict(cells=cells,non_orth_max=float(re.search('non-orthogonality Max: ('+NUMBER+')',s)[1]),
        skew_max=float(re.search('Max skewness = ('+NUMBER+')',s)[1]),extended_flags=flags,
        wall_seconds=time.monotonic()-total,status='APTA_PARA_PRUEBA_EXPLORATORIA_NO_VALIDADA_AERODINAMICAMENTE')
    (case/'malla.json').write_text(json.dumps(report,indent=2)+'\n');return report

def flow(case,phase):
    assert (case/'malla.json').exists()
    c=case/'system/controlDict';(case/f'logs/controlDict_antes_{phase}').write_bytes(c.read_bytes())
    target=.002 if phase=='smoke' else .12
    for k,v in [('endTime',target),('writeInterval',.002 if phase=='smoke' else .01),('stopAt','endTime')]:change(case,k,v)
    if phase=='smoke':
        assert not list(case.glob('processor*'))
        run(case,['decomposePar','-fileHandler','uncollated','-time','0'],'decompose',30)
    start=time.monotonic()
    remaining=1200-sum(json.loads(f.read_text())['wall_seconds'] for f in (ROOT/'casos').glob('*/logs/solver_*.resources.json'))
    assert remaining>0,'Presupuesto total de cálculo agotado'
    report=run(case,['mpirun','-np','4','foamRun','-fileHandler','uncollated','-solver','incompressibleFluid','-parallel'],
               'solver_'+phase,min(300,remaining),solver=True)
    text=(case/f'logs/solver_{phase}.log').read_text()
    times=list(map(float,re.findall(r'^Time = ('+NUMBER+')',text,re.M)))
    assert times and abs(times[-1]-target)<1e-8 and '\nEnd\n' in text,'Solver no completó el objetivo físico'
    assert 'FOAM FATAL' not in text and not re.search(r'\bnan\b',text,re.I)
    force=list((case/'postProcessing/arrastre').glob('*/forceCoeffs.dat'));assert force,'No se registró Cd'
    report['physical_end_s']=times[-1];report['steps']=len(times)
    co=list(map(float,re.findall('Courant Number mean: '+NUMBER+' max: ('+NUMBER+')',text)))
    report['Co_max']=max(co) if co else None
    executions=re.findall(r'ExecutionTime = ('+NUMBER+r') s\s+ClockTime = ('+NUMBER+')',text)
    if phase=='smoke' and len(times)>20 and len(executions)==len(times):
        a=max(0,len(times)-40);dt=times[-1]-times[a]
        report['projected_prelim_seconds']=(float(executions[-1][1])-float(executions[a][1]))/dt*(.12-times[-1]) if dt>0 else None
    (case/f'{phase}.json').write_text(json.dumps(report,indent=2)+'\n')
    run(case,['reconstructPar','-fileHandler','uncollated','-newTimes'],'reconstruct_'+phase,60)
    return {k:v for k,v in report.items() if k!='samples'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['mesh','smoke','prelim']);p.add_argument('--designs',nargs='+',default=list('OABC'));args=p.parse_args()
    assert os.environ.get('WM_PROJECT_VERSION')=='14'
    if args.phase=='prelim':
        estimates={name:json.loads((ROOT/f'casos/{name}/smoke.json').read_text()).get('projected_prelim_seconds') for name in args.designs}
        spent=sum(json.loads(f.read_text())['wall_seconds'] for f in (ROOT/'casos').glob('*/logs/solver_*.resources.json'))
        feasible=all(v is not None and v<=300 for v in estimates.values()) and sum(v or 0 for v in estimates.values())<=1200-spent
        decision=dict(physical_target_s=.12,estimates_seconds=estimates,spent_solver_seconds=spent,
            remaining_budget_seconds=1200-spent,prelim_launched=feasible,
            reason='Estimación fuera del presupuesto; no se recorta el tiempo físico' if not feasible else 'Dentro del presupuesto estimado')
        (ROOT/'resultados/decision_coste.json').write_text(json.dumps(decision,indent=2)+'\n')
        if not feasible:
            print(json.dumps(decision,indent=2));return
    reports={}
    for name in args.designs:
        assert name in 'OABC' and len(name)==1
        case=ROOT/'casos'/name
        try:
            report=mesh(case) if args.phase=='mesh' else flow(case,args.phase)
            reports[name]=report;print(name,json.dumps(report),flush=True)
        except Exception as error:
            (ROOT/f'resultados/{args.phase}_interrumpido.json').write_text(json.dumps({'design':name,'reason':str(error),'completed':reports},indent=2)+'\n')
            raise
    (ROOT/f'resultados/{args.phase}.json').write_text(json.dumps(reports,indent=2)+'\n')

if __name__=='__main__':main()
