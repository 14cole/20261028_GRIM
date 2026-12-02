from math import sin, cos
from pathlib import Path
import sys

panels = int(sys.argv[1]); dst=Path(sys.argv[2])
def point(t):
    a = -0.77 + 2.45*t
    r = 0.080 + 0.022*t + 0.009*t*t
    return r*cos(a) + 0.018*t*t, r*sin(a) - 0.009*t
text = ['Title: asymmetric open spiral arc', 'Segment: arc 1','properties: 1 1 10 0 0']
for i in range(panels):
    text.append(' '.join(format(v,'.17g') for v in [*point(i/panels), *point((i+1)/panels)]))
text.extend(['','IBCS_Resistances:', '10 thin_dielectric 0.00037 2','','Dielectrics:','2 2.9 -0.08 1.27 -0.025'])
dst.write_text('\n'.join(text)+'\n')
