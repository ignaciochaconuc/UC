"""Historias y ventanas reales. No extrapola ni ejecuta CFD."""
from pathlib import Path
import sys,json,csv,re,argparse
import numpy as np
ROOT=Path(__file__).resolve().parents[1];PROJECT=ROOT.parent
sys.path.insert(0,str(PROJECT/'exploracion_geometrias/scripts'))
from analizar_cd import leer_caso,resumen,recortar
NUM=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
QREF=.5*1.184*41.67**2*.03140331153

def write(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def window(series,start,end):
    mean,std,h1,h2=resumen(series,start,end)
    part=np.asarray(recortar(series,[t for t,_ in series],start,end))
    t=part[:,0];y=part[:,1];dt=np.diff(t);t0=t[:-1];v0=y[:-1];dv=np.diff(y);duration=end-start
    moment=float(np.sum(dt*(t0*v0+(t0*dv+dt*v0)/2+dt*dv/3)))/duration
    slope=(moment-(start+end)/2*mean)/(duration**2/12)
    return dict(start_s=start,end_s=end,mean=mean,std=std,half1=h1,half2=h2,
        half_drift_percent=100*(h2-h1)/max(abs(mean),1e-15),
        linear_change_percent=100*slope*duration/max(abs(mean),1e-15),
        detrended_std=float(np.sqrt(max(0,std**2-slope**2*duration**2/12))),
        duration_D_over_U=duration*41.67/.2,samples=len(part))

def segments(case,function,filename):
    rows={};header=None
    for path in sorted((case/'postProcessing'/function).glob('*/'+filename),key=lambda p:float(p.parent.name)):
        new={}
        for line in path.read_text().splitlines():
            if line.startswith('#'):
                names=line.lstrip('# ').split()
                if names[:1]==['Time']:header=names
            elif line.strip():new[float(line.split()[0])]=line
        if new:
            rows={t:v for t,v in rows.items() if t<=float(path.parent.name)};rows.update(new)
    return header,rows

def analyze(n):
    c=ROOT/'casos'/n;out=ROOT/'resultados'/n;out.mkdir(exist_ok=True)
    series=leer_caso(c);end=series[-1][0]
    write(out/'Cd_t.csv',[dict(time_s=t,Cd=v) for t,v in series])
    header,coeffs=segments(c,'arrastre','forceCoeffs.dat');coefficient_rows=[]
    for t,line in sorted(coeffs.items()):coefficient_rows.append(dict(zip(['time_s']+header[1:],map(float,line.split()))))
    write(out/'coeficientes.csv',coefficient_rows)
    _,forces=segments(c,'fuerzas','forces.dat');force_rows=[]
    for t,line in sorted(forces.items()):
        vectors=[list(map(float,re.findall(NUM,v))) for v in re.findall(r'\(([^()]+)\)',line)]
        assert len(vectors) in [4,6]
        half=len(vectors)//2;row=dict(time_s=t)
        for offset,quantity in [(0,'F'),(half,'M')]:
            for j,label in enumerate(['pressure','viscous','porous'][:half]):
                for axis,value in zip('xyz',vectors[offset+j]):row[f'{quantity}{axis}_{label}']=value
            for i,axis in enumerate('xyz'):row[f'{quantity}{axis}_total']=sum(v[i] for v in vectors[offset:offset+half])
        row['Cd_pressure']=row['Fx_pressure']/QREF;row['Cd_viscous']=row['Fx_viscous']/QREF
        force_rows.append(row)
    write(out/'fuerzas.csv',force_rows)
    fdict={v['time_s']:v['Fx_total'] for v in force_rows}
    errors=[abs(cd-fdict[t]/QREF)/max(1,abs(cd)) for t,cd in series if t in fdict]
    windows=[]
    intervals=[(i/100,(i+1)/100) for i in range(1,15)]
    intervals += [(.10,.15),(.10,.125),(.125,.15)]
    if end>.012:intervals += [(end-.01,end)]
    for a,b in intervals:
        if b>end+1e-12 or a<series[0][0]:continue
        b=min(b,end);w=window(series,a,b)
        for label in ['Fx_pressure','Fx_viscous','Fx_total','Fy_total','Fz_total']:
            vals=window([(v['time_s'],v[label]) for v in force_rows],a,b)
            w[label+'_mean']=vals['mean'];w[label+'_std']=vals['std']
        for label in [v for v in header[1:] if v!='Cd']:
            vals=window([(v['time_s'],v[label]) for v in coefficient_rows],a,b)
            w[label+'_mean']=vals['mean'];w[label+'_std']=vals['std']
        windows.append(w)
    write(out/'ventanas.csv',windows)
    events=[];runs=[]
    for folder in sorted(c.glob('logs_*')):
        if not folder.exists():continue
        if (folder/'resultado.json').exists():runs.append(json.loads((folder/'resultado.json').read_text()))
        for v in (folder/'monitor.jsonl').read_text().splitlines():
            if v.strip():events.append(json.loads(v))
    steps=sorted((v for v in events if v['event']=='step'),key=lambda v:v['time'])
    write(out/'estabilidad.csv',[dict(time_s=v['time'],co=v['co'],dt=v['dt'],continuity=v['continuity'],bounding=v['bounding'],**{'res_'+k:x for k,x in v['residuals'].items()}) for v in steps])
    alarms=[v for v in events if v['event']=='solicitud_writeNow']
    stat=dict(time_end_s=end,Cd_last=series[-1][1],samples=len(series),windows=windows,
        force_Cd_discrepancy_max=max(errors),runs=runs,solver_wall_s=sum(v['wall_s'] for v in runs),
        peak_RSS_MiB=max((v['peak_RSS_MiB'] for v in runs),default=None),
        Co_max=max((v['co'] for v in steps),default=None),
        continuity_global_abs_max=max((abs(v['continuity']) for v in steps if v['continuity'] is not None),default=None),
        final_residual_max={f:max((v['residuals'].get(f,0) for v in steps),default=None) for f in ['p','Ux','Uy','Uz','k','omega']},
        alarms=alarms,statistical_convergence_claim=False,definitive_Cd_mean=None)
    (out/'series.json').write_text(json.dumps(stat,indent=2))
    print(n,dict(end=end,Cd_last=stat['Cd_last'],wall_s=stat['solver_wall_s'],alarms=alarms))
    return stat

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('design',nargs='+',choices=list('OABC'));args=a.parse_args()
    for n in args.design:analyze(n)
