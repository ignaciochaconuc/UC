from pathlib import Path
import time,os,json,subprocess,signal
from ejecutar_mallado import rss_tree,launch_limits
ROOT=Path(__file__).resolve().parents[1];start=(ROOT/'caso_B/logs/verificarDict.log').stat().st_mtime;records=[]
for name in ['geometria_exacta.py','metricas_extra.py']:
 assert time.time()-start<290,'Presupuesto global agotado; no ejecutar otra etapa'
 peak=0;reason=None;t=time.monotonic()
 with (ROOT/'auditoria'/('extra_'+name+'.log')).open('x') as out:
  p=subprocess.Popen(['/usr/bin/python3',str(ROOT/'scripts'/name)],stdout=out,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=launch_limits,env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
  while p.poll() is None:
   rss=rss_tree(os.getpid());peak=max(peak,rss)
   if time.time()-start>=295:reason='limite_global_300s'
   if rss>=3.8*1024**3:reason='limite_RSS'
   if reason:
    os.killpg(p.pid,signal.SIGTERM)
    try:p.wait(timeout=2)
    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
    break
   time.sleep(.1)
 rec=dict(script=name,wall_s=time.monotonic()-t,elapsed_since_mesh_start_s=time.time()-start,peak_aggregate_RSS_MiB=peak/1024**2,reason=reason,returncode=p.returncode);records.append(rec)
 (ROOT/'auditoria/extra_recursos.json').write_text(json.dumps(records,indent=2))
 assert p.returncode==0 and reason is None,rec
print(json.dumps(records,indent=2))
