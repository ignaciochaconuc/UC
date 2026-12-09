"""Utilidades de posproceso o partición de malla existente; nunca malladores/solver."""
from pathlib import Path
import argparse,json,subprocess,os,time,signal
ROOT=Path(__file__).resolve().parents[1]

def rss(pid):
    table={}
    for p in Path('/proc').glob('[0-9]*'):
        try:
            a=(p/'stat').read_text().rpartition(') ')[2].split()
            table[int(p.name)]=(int(a[1]),int(a[21])*os.sysconf('SC_PAGE_SIZE'))
        except (OSError,IndexError,ValueError):pass
    ids={pid}
    for _ in range(8):ids|={i for i,(parent,_) in table.items() if parent in ids}
    return sum(table.get(i,(0,0))[1] for i in ids)

def command(case,cmd,log,limit=180):
    start=time.monotonic();peak=0;reason=None
    with log.open('x') as out:
        proc=subprocess.Popen(cmd,cwd=case,stdout=out,stderr=subprocess.STDOUT,
            start_new_session=True,env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'},preexec_fn=lambda:os.nice(5))
        while proc.poll() is None:
            m=rss(os.getpid());peak=max(peak,m)
            if time.monotonic()-start>limit:reason='limite_tiempo_posproceso'
            if m>3.8*1024**3:reason='limite_RSS_posproceso'
            if reason:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=3)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
                break
            time.sleep(.2)
    result=dict(command=cmd,wall_s=time.monotonic()-start,peak_RSS_MiB=peak/1024**2,returncode=proc.returncode,reason=reason)
    log.with_suffix('.resources.json').write_text(json.dumps(result,indent=2))
    assert result['returncode']==0 and reason is None,result
    return result

def main():
    args=argparse.ArgumentParser();args.add_argument('design',choices=list('ACBO'));args.add_argument('--decompose',action='store_true');args.add_argument('--stage',default='extension');a=args.parse_args()
    assert os.environ.get('WM_PROJECT_VERSION')=='14'
    c=ROOT/'casos'/a.design
    if a.decompose:
        assert a.design=='B' and not list(c.glob('processor*'))
        commands=[('decompose',['decomposePar','-fileHandler','uncollated','-time','0'])]
    else:
        result=json.loads((c/f'logs_{a.stage}/resultado.json').read_text())
        assert result['returncode']==0,'Inspeccionar una parada fatal antes del posproceso'
        end=result['physical_end_s']
        commands=[('reconstruct',['reconstructPar','-fileHandler','uncollated','-newTimes']),
          ('CourantNo',['foamPostProcess','-func','CourantNo','-time',f'0.002:{end:.12g}']),
          ('VTK',['foamToVTK','-time',f'0.002:{end:.12g}','-fields','(U p k omega nut yPlus Co)','-useTimeName','-noFunctionObjects'])]
    for name,cmd in commands:
        command(c,cmd,ROOT/f'resultados/{a.design}/post_{a.stage}_{name}.log')
    print('Posproceso completado',a.design,a.stage)

if __name__=='__main__':main()
