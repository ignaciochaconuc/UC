"""Secuencia cerrada autorizada: espera A, C, piloto B, B condicionado, O.

No contiene regeneración de mallas ni envío al clúster. Cada solver conserva
sus guardas y límites. Un fallo de caso no provoca reintentos ni ajustes.
"""
from pathlib import Path
import json,os,subprocess,sys,time,shutil,re,math
ROOT=Path(__file__).resolve().parents[1];S=ROOT/'scripts'
ENV=os.environ|{'MONITOR_JOB_ROOT_PID':str(os.getpid()),'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}

def record(event,**values):
    with (ROOT/'auditoria/secuencia.jsonl').open('a') as f:
        f.write(json.dumps(dict(event=event,**values))+'\n')
    print(event,values,flush=True)

def python(script,*args):
    cmd=[sys.executable,str(S/script),*args]
    with (ROOT/'auditoria/secuencia_comandos.log').open('a') as f:
        result=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,env=ENV)
    record('command',cmd=cmd,returncode=result.returncode)
    if result.returncode:raise RuntimeError(f'{script}: código {result.returncode}')

def post(n,stage='extension'):
    python('posprocesar.py',n,'--stage',stage)
    if not (ROOT/f'resultados/{n}/geometria_estatica.npz').exists():python('geometria_exacta.py',n)
    python('campos.py',n)
    python('series.py',n)

def execute(n,stage='extension'):
    python('ejecutar.py',n,'--stage',stage,'--ejecutar')
    result=json.loads((ROOT/f'casos/{n}/logs_{stage}/resultado.json').read_text())
    record('solver_result',design=n,stage=stage,**result)
    if result['returncode']==0:post(n,stage)
    else:record('no_post_on_fatal',design=n)
    return result

def main():
    assert os.environ.get('WM_PROJECT_VERSION')=='14'
    # A is already running in its own guarded process; do not launch a second solver.
    first=ROOT/'casos/A/logs_extension/resultado.json'
    record('waiting_for_A')
    while not first.exists():time.sleep(.5)
    active=subprocess.run(['pgrep','-x','foamRun'],capture_output=True)
    assert active.returncode==1,'A no ha terminado completamente'
    try:
        if json.loads(first.read_text())['returncode']==0:post('A')
    except Exception as e:record('analysis_error',design='A',error=str(e))
    try:execute('C')
    except Exception as e:record('case_error',design='C',error=str(e))
    try:
        python('posprocesar.py','B','--decompose','--stage','piloto')
        pilot=execute('B','piloto')
        fields=json.loads((ROOT/'resultados/B/campos.json').read_text())
        series=json.loads((ROOT/'resultados/B/series.json').read_text())
        passed=(pilot['complete'] and pilot['reason'] is None and not series['alarms']
            and fields['all_saved_fields_finite'] and fields['all_saved_k_omega_positive']
            and fields['mesh_cells']==162744
            and fields['rows'][-1]['Co_max']<.7
            and all(v['fields_finite'] for v in fields['localized'])
            and series['force_Cd_discrepancy_max']<.001)
        decision=dict(passed=passed,precision_validated=False,pilot=pilot,
            finite=fields['all_saved_fields_finite'],positive_k_omega=fields['all_saved_k_omega_positive'],
            concave_region_diagnostic=[v for v in fields['localized'] if v['region']!='maxskew'])
        (ROOT/'resultados/decision_piloto_B.json').write_text(json.dumps(decision,indent=2))
        shutil.copytree(ROOT/'resultados/B',ROOT/'resultados/B_piloto')
        record('B_pilot_decision',passed=passed)
        if passed:
            spent=pilot['wall_s'];start=.002
            shutil.copy2(ROOT/'resultados/politica_B.json',ROOT/'auditoria/politica_B_piloto.json')
            for target,label in [(.01,'extension01'),(.05,'extension05'),(.1,'extension10'),(.15,'extension15')]:
                remaining=math.floor(2700-spent)
                if remaining<=30:
                    record('B_budget_exhausted',spent_solver_s=spent);break
                policy=json.loads((ROOT/'resultados/politica_B.json').read_text())
                policy.update(start_s=start,target_s=target,max_wall_seconds=remaining,
                    request_stop_at_wall_seconds=remaining-30,
                    review_times_s=[v for v in [.01,.025,.05,.075,.1,.125,.15] if start<v<=target])
                policy.pop('initialization_force_envelope_until_s',None)
                (ROOT/'resultados/politica_B.json').write_text(json.dumps(policy,indent=2))
                shutil.copy2(ROOT/'resultados/politica_B.json',ROOT/f'auditoria/politica_B_{label}.json')
                c=ROOT/'casos/B/system/controlDict';text=c.read_text()
                dt=float(re.search(r'(?m)^deltaT\s+([^;]+)',(ROOT/f'casos/B/processor0/{start:g}/uniform/time').read_text())[1])
                for key,value in [('startTime',f'{start:g}'),('endTime',f'{target:g}'),('deltaT',f'{dt:.12g}'),('writeInterval','.005')]:
                    text,count=re.subn(r'(?m)^'+key+r'\s+[^;]+;',f'{key} {value};',text);assert count==1
                c.write_text(text)
                result=execute('B',label);spent+=result['wall_s']
                shutil.copytree(ROOT/'resultados/B',ROOT/f'resultados/B_{label}')
                check=json.loads((ROOT/'resultados/B/campos.json').read_text())
                healthy=check['all_saved_fields_finite'] and check['all_saved_k_omega_positive']
                if not result['complete'] or result['reason'] is not None or not healthy:
                    record('B_not_continued',stage=label,spent_solver_s=spent,reason=result['reason'],healthy=healthy);break
                start=target
        else:record('B_not_extended',reason='No superó todos los controles del piloto')
    except Exception as e:record('case_error',design='B',error=str(e))
    try:execute('O')
    except Exception as e:record('case_error',design='O',error=str(e))
    record('sequence_finished_no_further_CFD')
    (ROOT/'resultados/SECUENCIA_TERMINADA.json').write_text(json.dumps(dict(finished=True,no_further_CFD=True),indent=2))

if __name__=='__main__':main()
