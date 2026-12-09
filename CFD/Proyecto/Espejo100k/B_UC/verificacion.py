"""Lee las medias que ya dejó cada trabajo. No vuelve a ejecutar el solver."""
from pathlib import Path
import csv,sys
a,b=map(float,sys.argv[1:3] or (.2,.3))
casos='G_969203 O_969200 F_969204 D_969201 T_969205'.split()
datos={}
for c in casos:
    p=Path('casos')/c/'analisis'/('media_%g_%g.csv'%(a,b))
    if not p.exists():
        print('Falta',p,'— revisar cobertura de la serie y generar resumen.')
        continue
    with p.open() as f:datos[c[0]]=next(csv.DictReader(f))
print('Intervalo %g a %g s. Cambio positivo indica más arrastre que O.'%(a,b))
print('Caso     Celdas    Cd medio  Cambio/O %   Fuerza N   Deriva %   Balance máx. %')
def num(x,fmt):return format(float(x),fmt) if x else 's/d'
for k,r in datos.items():
    ref=float(datos.get('O',{}).get('Cd',0))
    change=('%+.3f'%(100*(float(r['Cd'])/ref-1))) if ref else 's/d'
    print('%-9s %6s %11s %11s %10s %10s %16s'%(r['carpeta'],r['celdas'],num(r['Cd'],'.6f'),change,num(r['Fx_N'],'.4f'),num(r['deriva_pct'],'+.3f'),num(r['desbalance_max_pct'],'.3g')))
print('Deriva compara las dos mitades. Revisar también ventanas.csv, Cd.csv, residuos, capas e y+ en cada caso.')
for x,y,tema in [('D','O','Dominio'),('G','O','Gruesa y media'),('O','F','Media y fina'),('T','O','Paso temporal')]:
    if x in datos and y in datos and float(datos[y]['Cd']):
        print('%s | diferencia absoluta de Cd (%s frente a %s) = %.3f %%'%(tema,x,y,100*abs(float(datos[x]['Cd'])/float(datos[y]['Cd'])-1)))
