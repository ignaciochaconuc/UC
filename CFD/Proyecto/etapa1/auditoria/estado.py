from pathlib import Path
import re,json
p=Path(__file__).resolve().parent.parent/'Espejo_OF14/base'
s=(p/'logs/solver.log').read_text(errors='replace')
a=re.findall(r'Time = ([\deE.+-]+)s',s);co=re.findall(r'Courant Number mean: [\deE.+-]+ max: ([\deE.+-]+)',s);clock=re.findall(r'ClockTime = ([\d.]+) s',s);dt=re.findall(r'deltaT = ([\deE.+-]+)',s)
print(json.dumps(dict(t=float(a[-1]),porcentaje=100*float(a[-1])/.02,pasos=len(clock),Co=float(co[-1]),dt=float(dt[-1]),reloj_s=float(clock[-1]),fatal='FOAM FATAL' in s,bounding=s.count('bounding'),campos=[f.name for f in p.glob('processor0/[0-9]*') if f.is_dir()]),ensure_ascii=False))
