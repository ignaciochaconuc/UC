"""Secuencia autorizada B achatado: piloto, decisión de coste, continuación; 45 min total."""
from pathlib import Path
import sys,os,subprocess,json,re,math,time,hashlib
ROOT=Path(__file__).resolve().parents[1];S=ROOT/'scripts';CASE=ROOT/'casos/B';ENV=os.environ|{'MONITOR_JOB_ROOT_PID':str(os.getpid()),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
def call(script,*args):
 cmd=[sys.executable,str(S/script),*args]
 with (ROOT/'resultados/B/ejecucion_etapas.log').open('a') as f:rc=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,env=ENV).returncode
 assert rc==0,(script,rc)
def post(stage):
 call('posprocesar.py','B','--stage',stage)
 call('campos.py','B');call('series.py','B')
def main():
 if '--plan' in sys.argv:
  complete=ROOT/'resultados/B/SECUENCIA_TERMINADA.json'
  print(json.dumps(dict(status='SOLO_LECTURA_SIN_CFD',policy=json.loads((ROOT/'resultados/politica_B.json').read_text()),finished=json.loads(complete.read_text()) if complete.exists() else None,phase_logs=[p.name for p in CASE.glob('logs_*')]),indent=2));return
 assert '--ejecutar' in sys.argv,'Ejecutar sólo tras autorización; el usuario autorizó este B concreto.'
 assert not (CASE/'logs_piloto').exists(),'No repetir ni sobrescribir una ejecución'
 from preflight import check_B_mesh_authorization
 check_B_mesh_authorization()
 inputs={str(f.relative_to(CASE)):hashlib.sha256(f.read_bytes()).hexdigest() for folder in ['0','constant','system'] for f in (CASE/folder).rglob('*') if f.is_file() and f.relative_to(CASE)!=Path('system/controlDict')}
 (ROOT/'resultados/B/entradas_sha256.json').write_text(json.dumps(inputs,indent=2))
 call('posprocesar.py','B','--decompose','--stage','piloto');call('ejecutar.py','B','--stage','piloto','--ejecutar')
 pilot=json.loads((CASE/'logs_piloto/resultado.json').read_text());remaining=math.floor(2700-pilot['wall_s'])
 if pilot['returncode']==0:post('piloto')
 if not pilot['complete'] or pilot['reason'] is not None:
  (ROOT/'resultados/B/decision_piloto.json').write_text(json.dumps(dict(continue_to_015=False,reason='Piloto incompleto o con alarma',pilot=pilot),indent=2));return
 fields=json.loads((ROOT/'resultados/B/campos.json').read_text());events=[json.loads(v) for v in (CASE/'logs_piloto/monitor.jsonl').read_text().splitlines()];steps=[v for v in events if v['event']=='step'];a=steps[-min(100,len(steps)):];dt=a[-1]['time']-a[0]['time'];rate=(a[-1]['wall_s']-a[0]['wall_s'])/dt if dt>0 else pilot['wall_s']/.002;forecast=rate*.148
 good=bool(fields['rows']) and fields['all_saved_fields_finite'] and fields['all_saved_k_omega_positive'];reasonable=forecast<=remaining
 decision=dict(pilot=pilot,fields_finite=good,estimated_additional_to_015_s=forecast,remaining_solver_budget_s=remaining,cost_reasonable=reasonable,continue_to_015=good and remaining>60,criterion='Autorización explícita de malla actual: continuar si piloto sin alarmas, campos finitos y k/omega positivos; respetar siempre 2700 s acumulados aunque la previsión no garantice 0.15 s.',precision_validated=False)
 (ROOT/'resultados/B/decision_piloto.json').write_text(json.dumps(decision,indent=2))
 if not decision['continue_to_015']:return
 # Preserve small pilot diagnosis and raw solver logs, not a second case/mesh.
 (ROOT/'resultados/B/piloto_resumen.json').write_text(json.dumps(dict(decision=decision,field_last=fields['rows'][-1]),indent=2))
 policy=json.loads((ROOT/'resultados/politica_B.json').read_text());policy.update(start_s=.002,target_s=.15,max_wall_seconds=remaining,request_stop_at_wall_seconds=remaining-30,review_times_s=[.025,.05,.075,.1,.125,.15]);policy.pop('initialization_force_envelope_until_s',None);(ROOT/'resultados/politica_B.json').write_text(json.dumps(policy,indent=2))
 text=(CASE/'system/controlDict').read_text();dt=re.search(r'(?m)^deltaT\s+([^;]+)',(CASE/'processor0/0.002/uniform/time').read_text())[1]
 for key,value in [('startTime','.002'),('endTime','.15'),('deltaT',dt),('writeInterval','.005')]:text,n=re.subn(r'(?m)^'+key+r'\s+[^;]+;',f'{key} {value};',text);assert n==1
 (CASE/'system/controlDict').write_text(text);call('ejecutar.py','B','--stage','extension','--ejecutar')
 result=json.loads((CASE/'logs_extension/resultado.json').read_text())
 if result['returncode']==0:post('extension')
 (ROOT/'resultados/B/SECUENCIA_TERMINADA.json').write_text(json.dumps(dict(finished=True,physical_end_s=result['physical_end_s'],solver_wall_s=pilot['wall_s']+result['wall_s'],no_further_CFD=True),indent=2))
if __name__=='__main__':main()
