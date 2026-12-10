"""Comparación de B con la referencia elegida. Solo lee tablas ya calculadas."""
from pathlib import Path as P
import json,csv,sys,math,re
def comparar(b,ini=.20,fin=.30):
    m=json.loads((b/'caso.json').read_text())
    if m['geometria']!='B' or not re.fullmatch(r'[ODGFT]_\d+',m['referencia']):raise ValueError('Referencia inválida')
    ref=b.parent/m['referencia']
    om=json.loads((ref/'caso.json').read_text())
    if any(m[k]!=om[k] for k in ('dominio','malla','maxCo')):raise ValueError('Configuraciones distintas')
    rows=[]
    for c,area in [(ref,m['area_comun_m2']),(b,m['area_propia_m2'])]:
        p=c/'analisis'/('media_%g_%g.csv'%(ini,fin))
        if not p.exists():raise SystemExit('Falta '+str(p)+'. Revisar que ambas series cubran la ventana sin interrupciones.')
        with p.open() as f:r=next(csv.DictReader(f))
        if r['carpeta']!=c.name or (float(r['desde']),float(r['hasta']))!=(ini,fin):raise ValueError('Revisar '+str(p))
        force=float(r['Fx_N']);cd=float(r['Cd'])
        if not math.isfinite(force) or not math.isclose(force,.5*1.184*41.67**2*m['area_comun_m2']*cd,rel_tol=1e-5):raise ValueError('Revisar fuerza o área')
        out={k:r[k] for k in ('carpeta','desde','hasta','celdas','Fx_N','Fx_presion_N','Fx_viscosa_N','sigma_temporal','deriva_pct','desbalance_max_pct','ampliado')}
        out.update(area_frontal_m2=area,Cd_area_comun=cd,Cd_area_propia=cd*m['area_comun_m2']/area)
        rows.append(out)
    for r in rows:
        for k in ('Fx_N','Cd_area_propia'):
            r['reduccion_'+k+'_pct']=100*(1-float(r[k])/float(rows[0][k]))
    path=b/'analisis'/('diseno_%g_%g.csv'%(ini,fin))
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    for r in rows:
        print('{carpeta} | Fx = {Fx_N} N | Cd común = {Cd_area_comun:.6f} | Cd propio = {Cd_area_propia:.6f} | deriva entre mitades = {deriva_pct} %'.format(**r))
    print('Reducción de fuerza = %.3f %% | reducción de Cd propio = %.3f %%'%(rows[1]['reduccion_Fx_N_pct'],rows[1]['reduccion_Cd_area_propia_pct']))
    print('Positivo indica reducción. Contrastar con sensibilidad, variación temporal y pérdida de superficie reflectante.')
    print(path)
if __name__=='__main__':comparar(P(sys.argv[1]),*map(float,sys.argv[2:]))
