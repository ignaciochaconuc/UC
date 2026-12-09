import sys,os,time,math,signal,subprocess,collections,shutil,re
from pathlib import Path
n,jid=sys.argv[1:]
ctrl=Path('system/controlDict').read_text()
end=float(re.search(r'(?m)^endTime\s+([^;]+)',ctrl)[1])
tail=collections.deque(maxlen=25);step=0;t0=None;tic=time.monotonic();bad=0
with open('logs/flujo-'+jid+'.log','x',buffering=1) as f:
    p=subprocess.Popen(['mpirun','-np',n,'pimpleFoam','-parallel'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',start_new_session=True)
    try:
        for line in p.stdout:
            f.write(line);tail.append(line)
            if line.startswith('Courant Number mean:'):
                co=float(line.split()[-1]);bad=bad+1 if co>1.5 else 0
                if not math.isfinite(co) or co>5 or bad>=10:raise RuntimeError('Courant anómalo')
            if line.startswith('Time = '):
                t=float(line.split()[2]);step+=1
                if t0 is None:t0=t
                if step in (1,10,50) or step%100==0:
                    free=shutil.disk_usage('.').free/2**30
                    eta=(end-t)*(time.monotonic()-tic)/(t-t0)/3600 if t>t0 else None
                    print('Paso',step,'| t =',t,'s | horas restantes aprox.',round(eta,2) if eta is not None else '?','| GiB libres',round(free,1),flush=True)
                    if free<1:raise RuntimeError('Queda menos de 1 GiB')
        if p.wait()!=0 or not step:raise RuntimeError('Revisar el log de pimpleFoam')
    except BaseException:
        if p.poll() is None:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        print(''.join(tail));raise
