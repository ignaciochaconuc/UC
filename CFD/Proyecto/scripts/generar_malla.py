"""Generación local del B nuevo: serial, 300 s por ensayo y 4 GiB. No CFD."""
from pathlib import Path
import subprocess,os,time,signal,json,argparse,resource,re
ROOT=Path(__file__).resolve().parents[1]
def rss(pid):
 t={}
 for p in Path('/proc').glob('[0-9]*'):
  try:a=(p/'stat').read_text().rpartition(') ')[2].split();t[int(p.name)]=(int(a[1]),int(a[21])*os.sysconf('SC_PAGE_SIZE'))
  except (OSError,ValueError,IndexError):pass
 ids={pid}
 for _ in range(8):ids|={i for i,(pp,_) in t.items() if pp in ids}
 return sum(t.get(i,(0,0))[1] for i in ids)
def limit():os.nice(5);resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,4*1024**3))
def main():
 p=argparse.ArgumentParser();p.add_argument('--ejecutar',action='store_true');p.add_argument('--caso',type=Path,help='Copia nueva sin malla; nunca casos activos O/A/C');a=p.parse_args();c=a.caso.resolve() if a.caso else ROOT/'casos/B'
 cmds=[('surfaceCheck',['surfaceCheck','-checkSelfIntersection','constant/geometry/espejo.stl']),('dict',['foamDictionary','system/snappyHexMeshDict','-expand']),('blockMesh',['blockMesh']),('surfaceFeatures',['surfaceFeatures']),('snappyHexMesh',['snappyHexMesh']),('checkMesh',['checkMesh']),('checkQuality',['checkMesh','-meshQuality']),('checkExtended',['checkMesh','-allGeometry','-allTopology','-writeSets','-writeSurfaces']),('vtk_capas',['foamToVTK','-time','0','-fields','(nSurfaceLayers thickness thicknessFraction)','-useTimeName','-noFunctionObjects'])]
 if not a.ejecutar:print(json.dumps(cmds,indent=2));return
 assert c.resolve() not in [(ROOT/f'casos/{n}').resolve() for n in 'OAC'],'No modificar O/A/C activos'
 assert os.environ.get('WM_PROJECT_VERSION')=='14';assert not (c/'constant/polyMesh').exists();assert subprocess.run(['pgrep','-x','foamRun|snappyHexMesh|blockMesh'],capture_output=True).returncode==1
 logs=c/'logs';logs.mkdir(exist_ok=True);start=time.monotonic();records=[]
 try:
  for label,cmd in cmds:
   assert time.monotonic()-start<290;t=time.monotonic();peak=0;reason=None
   with (logs/(label+'.log')).open('x') as out:
    proc=subprocess.Popen(cmd,cwd=c,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=limit,env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
    while proc.poll() is None:
     m=rss(os.getpid());peak=max(peak,m)
     if time.monotonic()-start>=295:reason='limite_300s'
     if m>=3.8*1024**3:reason='limite_RSS'
     if reason:
      os.killpg(proc.pid,signal.SIGINT)
      try:proc.wait(timeout=2)
      except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
      break
     time.sleep(.1)
   records.append(dict(command=cmd,wall_s=time.monotonic()-t,peak_RSS_MiB=peak/1024**2,returncode=proc.returncode,reason=reason));assert proc.returncode==0 and reason is None,records[-1]
 finally:
  result_path=ROOT/'resultados/B/mallado_ejecucion.json' if c.resolve()==(ROOT/'casos/B').resolve() else c/'mallado_ejecucion.json'
  result_path.write_text(json.dumps(dict(CFD_executed=False,wall_s=time.monotonic()-start,commands=records),indent=2))
 print('Mallado completado; falta diagnóstico y decisión antes de CFD.')
if __name__=='__main__':main()
