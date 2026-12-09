"""Consulta compacta de la supervisión; sólo lectura, no ejecuta CFD."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def status():
 out={}
 for phase in ['piloto','extension']:
  folder=ROOT/f'casos/B/logs_{phase}'
  if not folder.exists():continue
  events=[];p=folder/'monitor.jsonl'
  if p.exists():
   with p.open('rb') as f:
    f.seek(max(0,p.stat().st_size-150000));data=f.read().splitlines()
   for line in data:
    try:events.append(json.loads(line))
    except (ValueError,UnicodeDecodeError):pass
  last={e['event']:e for e in events}
  out[phase]={k:last[k] for k in ['step','resources','solicitud_writeNow','limite_duro_RSS'] if k in last}
  if (folder/'resultado.json').exists():out[phase]['result']=json.loads((folder/'resultado.json').read_text())
 return out
def main():
 import argparse,time
 p=argparse.ArgumentParser();p.add_argument('--esperar',type=float,default=0);p.add_argument('--breve',action='store_true');a=p.parse_args();assert 0<=a.esperar<=45
 time.sleep(a.esperar);out=status()
 if a.breve:
  v=out.get('extension',out.get('piloto',{}));s=v.get('step',{});r=v.get('resources',{})
  print(json.dumps(dict(time_s=s.get('time'),wall_phase_s=s.get('wall_s'),Co=s.get('co'),RSS_MiB=r.get('RSS_MiB'),continuity=s.get('continuity'),residuals=s.get('residuals'),alarm=v.get('solicitud_writeNow'),result=v.get('result')),indent=2))
 else:print(json.dumps(out,indent=2))
if __name__=='__main__':main()
