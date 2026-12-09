from pathlib import Path
import shutil,os,json,re,hashlib
ROOT=Path(__file__).resolve().parents[1]
def main():
 c=ROOT/'casos/B';c.mkdir(exist_ok=False);(c/'0').mkdir();(c/'constant').mkdir();(c/'constant/geometry').mkdir()
 o=ROOT/'casos/O'
 for name in ['U','p','k','omega','nut']:shutil.copy2(o/'0'/name,c/'0'/name)
 for name in ['physicalProperties','momentumTransport']:shutil.copy2(o/'constant'/name,c/'constant'/name)
 shutil.copytree(o/'system',c/'system');(c/'constant/geometry/espejo.stl').symlink_to('../../../../geometrias/B.stl');(c/'espejo.foam').touch()
 t=(c/'system/controlDict').read_text()
 for k,v in [('startFrom','latestTime'),('startTime','0'),('endTime','0.002'),('deltaT','2e-07'),('writeInterval','0.002'),('stopAt','endTime')]:t,n=re.subn(r'(?m)^'+k+r'\s+[^;]+;',f'{k} {v};',t);assert n==1
 (c/'system/controlDict').write_text(t)
 g=json.loads((ROOT/'resultados/geometria.json').read_text());area=g['designs']['B']['projected_area_x_m2'];t=(c/'system/functions').read_text();start=t.index('arrastre\n');a=t.index('{',start);depth=1;i=a+1
 while depth:depth+=int(t[i]=='{')-int(t[i]=='}');i+=1
 own=t[start:i].replace('arrastre\n','arrastrePropio\n',1);own,n=re.subn(r'Aref\s+[^;]+;',f'Aref {area:.17g};',own);assert n==1
 (c/'system/functions').write_text(t+'\n// Segundo Cd: misma fuerza, área frontal propia del B achatado.\n'+own+'\n')
 (ROOT/'informes/cambios_mallado_B.txt').write_text('Primera configuración: blockMeshDict, snappyHexMeshDict, surfaceFeaturesDict y meshQualityDict idénticos byte a byte a O. Sólo cambia el STL, mediante escala Z=0.6. Capas: tres, primera 0.45mm, expansión1.2; misma ley Spalding. No se reutiliza ninguna malla del B sustituido.\n')
 print('B nuevo preparado desde O; STL nuevo y doble coeficiente Cd; sin malla reutilizada.')
if __name__=='__main__':main()
