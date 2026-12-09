#!/usr/bin/env python3
"""Ejecución local supervisada A/C/B/O; sólo --ejecutar inicia CFD autorizado."""
from pathlib import Path
import argparse,json,os,subprocess,time,signal,re,shutil
from supervision import Guard,Tables
ROOT=Path(__file__).resolve().parents[1];CASE=None
def memory():
 table={}
 for p in Path('/proc').glob('[0-9]*'):
  try:
   a=(p/'stat').read_text().rpartition(') ')[2].split();table[int(p.name)]=(int(a[1]),int(a[21])*os.sysconf('SC_PAGE_SIZE'))
  except (OSError,IndexError,ValueError):pass
 rootpid=int(os.environ.get('MONITOR_JOB_ROOT_PID',os.getpid()));rootpid=rootpid if Path(f'/proc/{rootpid}').exists() else os.getpid();ids={rootpid}
 for _ in range(8):ids|={i for i,(parent,rss) in table.items() if parent in ids}
 return sum(table.get(i,(0,0))[1] for i in ids)
def request_stop():
 p=CASE/'system/controlDict';text,n=re.subn(r'(?m)^stopAt\s+[^;]+;','stopAt writeNow;',p.read_text());assert n==1
 tmp=p.with_name('controlDict.monitor.tmp');tmp.write_text(text);tmp.replace(p)
def terminate(proc,sig):
 try:os.killpg(proc.pid,sig)
 except ProcessLookupError:pass

def main():
 global CASE
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('design',choices=list('ACBO'));parser.add_argument('--stage',default='extension',choices=['extension','piloto','extension01','extension05','extension10','extension15']);parser.add_argument('--ejecutar',action='store_true');args=parser.parse_args();CASE=ROOT/'casos'/args.design;policy=json.loads((ROOT/f'resultados/politica_{args.design}.json').read_text())
 assert (args.stage=='piloto')==(args.design=='B' and policy['start_s']==0), 'Fase incorrecta'
 if not args.ejecutar:
  print(json.dumps(dict(status='PLAN_SIN_EJECUCION_CFD',case=str(CASE),policy=policy),indent=2));return
 from preflight import check_case
 check_case(args.design,policy)
 assert os.environ.get('WM_PROJECT_VERSION')=='14','Requiere Foundation 14 local'
 assert shutil.disk_usage(CASE).free>=policy['preflight_disk_free_GiB']*1024**3
 for i in range(4):assert (CASE/f'processor{i}/{policy["start_s"]:g}').is_dir()
 assert sorted(float(p.name) for p in CASE.iterdir() if p.is_dir() and re.fullmatch(r'[\d.eE+-]+',p.name))[-1]==policy['start_s'],'La copia ya contiene un avance; no sobrescribir'
 logs=CASE/('logs_'+args.stage);logs.mkdir(exist_ok=False);cmd=['mpirun','--host','localhost:4','-np','4','foamRun','-fileHandler','uncollated','-solver','incompressibleFluid','-parallel']
 (logs/'comando.json').write_text(json.dumps(cmd)+'\n');g=Guard(policy);tables=Tables();start=time.monotonic();peak=0;stop=None;buffer='';pos=0;reason=None;reviews=set();seen_end=False;last_resources=-5
 with (logs/'solver.log').open('x') as out,(logs/'monitor.jsonl').open('x') as events:
  proc=subprocess.Popen(cmd,cwd=CASE,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=lambda:os.nice(5),env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
  try:
   while True:
    elapsed=time.monotonic()-start;rss=memory();peak=max(peak,rss);free=int(re.search(r'MemAvailable:\s*(\d+)',Path('/proc/meminfo').read_text())[1])*1024
    with (logs/'solver.log').open() as f:f.seek(pos);text=buffer+f.read();pos=f.tell()
    lines=text.split('\n');buffer=lines.pop()
    for line in lines:
     if line.strip()=='End':seen_end=True
     step=g.line(line)
     if step is not None:events.write(json.dumps(dict(event='step',wall_s=elapsed,**step))+'\n')
    for pattern,kind in [('arrastre/*/forceCoeffs.dat','cd'),('fuerzas/*/forces.dat','force')]:
     for p in sorted((CASE/'postProcessing').glob(pattern),key=lambda p:float(p.parent.name)):tables.read(p,kind,g)
    g.missing_forces(elapsed)
    if elapsed>=policy['request_stop_at_wall_seconds']:g.fail('limite_tiempo')
    if rss>=policy['request_stop_RSS_GiB']*1024**3:g.fail('limite_RSS')
    if free<policy['min_available_RAM_GiB']*1024**3:g.fail('reserva_RAM')
    if shutil.disk_usage(CASE).free<policy['min_disk_free_GiB']*1024**3:g.fail('reserva_disco')
    if elapsed-last_resources>=5:
     events.write(json.dumps(dict(event='resources',wall_s=elapsed,RSS_MiB=rss/1024**2,available_RAM_GiB=free/1024**3,disk_free_GiB=shutil.disk_usage(CASE).free/1024**3,physical_s=g.latest_time,latest_force_pair_s=g.last_pair_time))+'\n');last_resources=elapsed
    for target in policy['review_times_s']:
     if g.latest_time>=target and target not in reviews:events.write(json.dumps(dict(event='checkpoint_revision',physical_s=target,wall_s=elapsed,latest=g.latest_time))+'\n');reviews.add(target)
    if g.reason and stop is None:
     reason=g.reason;stop=time.monotonic();request_stop();events.write(json.dumps(dict(event='solicitud_writeNow',reason=reason,wall_s=elapsed))+'\n')
    if rss>=policy['max_aggregate_RSS_GiB']*1024**3:
     terminate(proc,signal.SIGKILL)
     events.write(json.dumps(dict(event='limite_duro_RSS',wall_s=elapsed,RSS_MiB=rss/1024**2))+'\n')
    events.flush()
    if proc.poll() is not None:break
    if stop is not None and time.monotonic()-stop>=15:terminate(proc,signal.SIGTERM)
    if (stop is not None and time.monotonic()-stop>=20) or elapsed>=policy['max_wall_seconds']-1:terminate(proc,signal.SIGKILL)
    time.sleep(.25)
  except BaseException:
   reason=reason or 'interrupcion_externa'
   request_stop()
   try:proc.wait(timeout=15)
   except subprocess.TimeoutExpired:terminate(proc,signal.SIGKILL);proc.wait()
   raise
  finally:
   if proc.poll() is None:terminate(proc,signal.SIGKILL);proc.wait()
   reached=proc.returncode==0 and seen_end and abs(g.latest_time-policy['target_s'])<1e-8
   result=dict(status='OBJETIVO_FISICO_ALCANZADO_PENDIENTE_ANALISIS' if reached else 'DETENIDA_O_INCOMPLETA',reason=reason or g.reason,returncode=proc.returncode,physical_end_s=g.latest_time,wall_s=time.monotonic()-start,peak_RSS_MiB=peak/1024**2,force_pair_last_time_s=g.last_pair_time,complete=reached)
   (logs/'resultado.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
 # Se preservan todos los checkpoints MPI. La reconstrucción es una etapa separada
 # de posproceso, con presupuesto sugerido de 120 s, sin avance físico del solver.
 print('Campos MPI conservados. Reconstrucción posterior preparada: reconstructPar -fileHandler uncollated -newTimes (en la copia).')
if __name__=='__main__':main()
