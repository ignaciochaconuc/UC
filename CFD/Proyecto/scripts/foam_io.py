import re
import numpy as np
from medir_pared import Reader
def internal(path):
 r=Reader(path);m=re.search(rb'internalField\s+nonuniform\s+List<(scalar|vector)>\s*',r.b)
 if m:r.pos=m.end();return r.array(r.scalar,3 if m[1]==b'vector' else 1)
 m=re.search(rb'internalField\s+uniform\s+([^;]+);',r.b);assert m,path
 return np.asarray(list(map(float,m[1].replace(b'(',b' ').replace(b')',b' ').split())))
