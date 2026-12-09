from pathlib import Path
import argparse,math,json,re,csv,bisect
def stats(t,y,a,b):
    if not (t[0]<=a<b<=t[-1]):raise ValueError('La ventana debe quedar dentro de la serie')
    def interp(x):
        i=bisect.bisect_left(t,x)
        if t[i]==x:return y[i]
        return y[i-1]+(y[i]-y[i-1])*(x-t[i-1])/(t[i]-t[i-1])
    i,j=bisect.bisect_right(t,a),bisect.bisect_left(t,b)
    x=[a]+t[i:j]+[b];v=[interp(a)]+y[i:j]+[interp(b)]
    m=math.fsum((x[i+1]-x[i])*(v[i]+v[i+1])/2 for i in range(len(x)-1))/(b-a)
    dev=[z-m for z in v]
    var=math.fsum((x[i+1]-x[i])*(dev[i]**2+dev[i]*dev[i+1]+dev[i+1]**2)/3 for i in range(len(x)-1))/(b-a)
    return m,math.sqrt(var)
K=.5*1.184*41.67**2*.03140331153
ROOT=Path(__file__).resolve().parent
def datos(c,obj):
    data={}
    for f in sorted((c/'postProcessing'/obj).glob('*/*.dat'),key=lambda p:float(p.parent.name)):
        if obj=='fuerzas' and f.name!='force.dat':continue
        ix=None;new={}
        with f.open(errors='replace') as h:
            for line in h:
                z=line.strip()
                if not z or not line.endswith('\n'):continue
                if z.startswith('#'):
                    a=z.lstrip('# ').split()
                    if a and a[0]=='Time' and 'Cd' in a:ix=a.index('Cd')
                    continue
                if obj=='arrastre' and ix is None:continue
                a=z.replace('(',' ').replace(')',' ').split()
                if obj=='fuerzas':
                    if len(a)<10:continue
                    row=tuple(float(a[j]) for j in (1,4,7))
                else:row=(float(a[ix if obj=='arrastre' else 1]),)
                t=float(a[0])
                if not all(map(math.isfinite,(t,)+row)):raise ValueError('Datos no finitos en '+str(f))
                new[t]=row
        if new:
            start=float(f.parent.name);data={x:v for x,v in data.items() if x<=start+1e-12};data.update(new)
    return dict(sorted(data.items()))
def guardar(f,rows):
    if not rows:return
    with f.open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def logstats(c):
    co=0;res=0;cont=0;bound=0;dt=[];lastp=lastc=0
    for f in sorted((c/'logs').glob('flujo-*.log'),key=lambda f:f.stat().st_mtime):
        with f.open(errors='replace') as h:
            for line in h:
                if line.startswith('Time = '):lastp=lastc=0
                elif line.startswith('Courant Number mean:'):co=max(co,float(line.split()[-1]))
                elif line.startswith('deltaT = '):dt.append(float(line.split()[2]))
                elif 'Solving for p,' in line:lastp=float(line.split('Final residual = ')[1].split(',')[0])
                elif 'time step continuity errors' in line:lastc=abs(float(line.split('global = ')[1].split(',')[0]))
                elif 'bounding ' in line:bound+=1
                elif line.startswith('ExecutionTime = '):res=max(res,lastp);cont=max(cont,lastc)
    return dict(Co_max=co,dt_min_s=min(dt,default=None),dt_max_s=max(dt,default=None),residuo_p_final_max=res,continuidad_global_final_abs_max=cont,avisos_bounding=bound)
def analizar(c,a,b,exigir=False):
    meta=json.loads((c/'caso.json').read_text());d=datos(c,'arrastre')
    if len(d)<2:raise ValueError('Aún sin serie Cd legible')
    t=list(d);y=[v[0] for v in d.values()]
    print(c.name,'| último Cd registrado en',t[-1],'s | Cd instantáneo',y[-1])
    if exigir:
        e=float(re.search(r'(?m)^endTime\s+([^;]+)',(c/'system/controlDict').read_text())[1])
        if t[-1]<e-1e-9:raise ValueError('Falta llegar al final programado')
        for i in range(meta['procesos']):
            if not (c/('processor%d'%i)/format(e,'.12g')).is_dir():raise ValueError('Falta tiempo final en partición '+str(i))
    out=c/'analisis';out.mkdir(exist_ok=True)
    guardar(out/'Cd.csv',[dict(t_s=x,Cd=v) for x,v in zip(t,y)])
    info=logstats(c);print(info)
    (out/'numerica.json').write_text(json.dumps(info,indent=2))
    qi,qo=[datos(c,'Q'+s) for s in ('entrada','salida')]
    bal=[dict(t_s=x,desbalance_pct=100*abs(qi[x][0]+qo[x][0])/abs(qi[x][0])) for x in sorted(qi.keys()&qo.keys()) if qi[x][0]]
    guardar(out/'balance.csv',bal)
    def rango(l,r):
        if t[0]>l or t[-1]<r:return False
        return all(v-u<=5.01e-5 for u,v in zip(t,t[1:]) if u<r and v>l)
    ventanas=[]
    for k in range(1,int(t[-1]*100+1e-7)):
        l=k/100;r=(k+1)/100
        if rango(l,r):
            m,sd=stats(t,y,l,r);ventanas.append(dict(desde=l,hasta=r,Cd=m,sigma_temporal=sd))
    guardar(out/'ventanas.csv',ventanas)
    if not rango(a,b):
        print('Sin cobertura continua en la ventana solicitada. Revisar analisis/ventanas.csv si existe.');return
    m,sd=stats(t,y,a,b);mid=(a+b)/2
    i=stats(t,y,a,mid)[0];j=stats(t,y,mid,b)[0]
    ck=(c/'logs/ampliada.log').read_text()
    n=int(re.search(r'(?m)^\s*cells:\s*(\d+)',ck)[1])
    p=v=None;ff=datos(c,'fuerzas')
    if ff and min(ff)<=a and max(ff)>=b and all(y-x<=5.01e-5 for x,y in zip(ff,list(ff)[1:]) if x<b and y>a):
        tot,p,v=[stats(list(ff),[z[h] for z in ff.values()],a,b)[0] for h in range(3)]
        if abs(tot-m*K)>1e-3*max(1,abs(tot)) or abs(p+v-tot)>1e-3*max(1,abs(tot)):
            print('Revisar formato de force.dat o balance de contribuciones.');p=v=None
    row=dict(carpeta=c.name,geometria=meta['geometria'],dominio=meta['dominio'],malla=meta['malla'],maxCo=meta['maxCo'],celdas=n,ampliado='OK' if 'Mesh OK' in ck else 'REVISAR',desde=a,hasta=b,Cd=m,sigma_temporal=sd,Cd_1=i,Cd_2=j,deriva_pct=100*(j-i)/abs(m) if m else None,Fx_N=m*K,Fx_presion_N=p,Fx_viscosa_N=v,desbalance_max_pct=max((q['desbalance_pct'] for q in bal if a<=q['t_s']<=b),default=None),**info)
    print('Cd medio %.6f | mitades %.6f y %.6f | Fx %.4f N'%(m,i,j,m*K))
    guardar(out/('media_%g_%g.csv'%(a,b)),[row]);return row
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--desde',type=float,default=.2);ap.add_argument('--hasta',type=float,default=.30)
    ap.add_argument('--caso',type=Path);ap.add_argument('--exigir-fin',action='store_true');args=ap.parse_args()
    if not 0<=args.desde<args.hasta:ap.error('Revisar ventana')
    dirs=[args.caso] if args.caso else sorted((ROOT/'casos').glob('*_*'))
    rows=[]
    for c in dirs:
        try:r=analizar(c,args.desde,args.hasta,args.exigir_fin)
        except (ValueError,OSError,IndexError,KeyError) as e:
            if args.exigir_fin:raise
            print(c.name,e);continue
        if r:rows.append(r)
    if not args.caso and rows:
        ref=[r for r in rows if r['carpeta'].startswith('O_')]
        if len(ref)==1 and ref[0]['Cd']:
            for r in rows:r['cambio_Cd_pct_vs_O']=100*(r['Cd']/ref[0]['Cd']-1)
            print('Cambio positivo significa más arrastre. Revisar que las condiciones sean comparables.')
        f=ROOT/('comparacion_%g_%g.csv'%(args.desde,args.hasta));guardar(f,rows);print(f)
    print('La dispersión temporal no mide por sí sola la incertidumbre. Revisar ventanas, malla, pared y estela.')
