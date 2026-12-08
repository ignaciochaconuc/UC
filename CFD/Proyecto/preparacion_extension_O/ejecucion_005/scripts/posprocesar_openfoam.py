#!/usr/bin/env python3
"""Reconstrucción y campos derivados existentes; no solver ni cambios de malla."""
from pathlib import Path
import os,time,subprocess,json,signal,shutil,re
ROOT=Path(__file__).resolve().parents[1];CASE=ROOT.parent/'caso_O_extension'
def rss(pid):
 table={}
 for p in Path('/proc').glob('[0-9]*'):
  try:
   a=(p/'stat').read_text().rpartition(') ')[2].split();table[int(p.name)]=(int(a[1]),int(a[21])*os.sysconf('SC_PAGE_SIZE'))
  except (OSError,ValueError,IndexError):pass
 ids={pid}
 for _ in range(8):ids|={i for i,(pp,v) in table.items() if pp in ids}
 return sum(table.get(i,(0,0))[1] for i in ids)
def main():
 assert os.environ.get('WM_PROJECT_VERSION')=='14'
 result=json.loads((CASE/'logs_extension/resultado.json').read_text());assert result['returncode']==0,'Examinar una parada fatal antes de reconstruir'
 end=result['physical_end_s'];interval=f'0.002:{end:.12g}';start=time.monotonic();records=[]
 oldco=CASE/'0.002/Co'
 if oldco.exists():shutil.copy2(oldco,ROOT/'auditoria/Co_inicial_antes_post.foam')
 for label,cmd in [('reconstruct',['reconstructPar','-fileHandler','uncollated','-newTimes']),('CourantNo',['foamPostProcess','-func','CourantNo','-time',interval]),('VTK',['foamToVTK','-time',interval,'-fields','(U p k omega nut yPlus Co)','-useTimeName','-noFunctionObjects'])]:
  t=time.monotonic();peak=0;why=None
  with (ROOT/f'auditoria/post_{label}.log').open('x') as out:
   proc=subprocess.Popen(cmd,cwd=CASE,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'},preexec_fn=lambda:os.nice(5))
   while proc.poll() is None:
    m=rss(os.getpid());peak=max(peak,m)
    if time.monotonic()-start>120:why='limite_total_post_120s'
    if m>3.8*1024**3:why='limite_memoria'
    if why:
     try:os.killpg(proc.pid,signal.SIGINT);proc.wait(timeout=3)
     except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
     break
    time.sleep(.2)
  rec=dict(command=cmd,wall_s=time.monotonic()-t,peak_RSS_MiB=peak/1024**2,returncode=proc.returncode,reason=why);records.append(rec)
  (ROOT/'auditoria/posproceso_recursos.json').write_text(json.dumps(records,indent=2)+'\n')
  assert proc.returncode==0 and why is None,rec
 print(json.dumps(records,indent=2))
if __name__=='__main__':main()
