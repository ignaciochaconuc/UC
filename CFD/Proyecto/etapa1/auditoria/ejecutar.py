#!/usr/bin/env python3
"""Ejecuta un comando en el caso y conserva comando, salida y recursos sin sobrescribir."""
import datetime, os, shlex, subprocess, sys, threading, time, csv
from pathlib import Path
root=Path(__file__).resolve().parent
label,*cmd=sys.argv[1:]
log=root/(label+'.log')
with log.open('x') as out, (root/'comandos.md').open('a') as ledger:
    ledger.write(f'\n{datetime.datetime.now().astimezone().isoformat()} — `{shlex.join(cmd)}` (cwd: Espejo_OF14/base), salida `{log.name}`\n')
    ledger.flush()
    env=os.environ|{'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
    process=subprocess.Popen(['/usr/bin/time','-v',*cmd],cwd=root.parent/'Espejo_OF14/base',env=env,stdout=out,stderr=subprocess.STDOUT)
    with (root/(label+'_recursos.csv')).open('x') as f:
        w=csv.writer(f);w.writerow(['elapsed_s','procesos_foamRun','RSS_total_KiB','CPU_seg_acumulados'])
        start=time.monotonic()
        while process.poll() is None:
            rss=0;cpu=0.;count=0
            for proc in Path('/proc').glob('[0-9]*'):
                try:
                    if (proc/'comm').read_text().strip()!='foamRun':continue
                    st=(proc/'stat').read_text().split();rss+=int(st[23])*os.sysconf('SC_PAGE_SIZE')/1024
                    cpu+=(int(st[13])+int(st[14]))/os.sysconf('SC_CLK_TCK');count+=1
                except (OSError,ValueError,IndexError):pass
            w.writerow([time.monotonic()-start,count,rss,cpu]);f.flush();time.sleep(2)
    ledger.write(f'Código de salida: {process.returncode}\n')
sys.exit(process.returncode)
