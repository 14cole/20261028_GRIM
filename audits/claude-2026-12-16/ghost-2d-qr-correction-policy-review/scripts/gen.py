"""Write circular test geometries (dielectric cylinder or shell) as .geo text. usage: gen.py OUT.geo PANELS EPS_RE EPS_IM MU_RE MU_IM [shell]"""
import sys
import numpy as np
out, n = sys.argv[1], int(sys.argv[2]); mat = sys.argv[3:7]; shell = len(sys.argv) > 7
tx = ['Title: circular test']
for j, r in enumerate([.14, .098] if shell else [.14]):
    tx += ['Segment: ring'+str(j), 'properties: %d 1 0 1 0' % (3+j)]
    t = -2*np.pi*np.arange(n)/n; xy = r*np.stack((np.cos(t), np.sin(t)), axis=1)
    for a, c in zip(xy, np.roll(xy, -1, axis=0)): tx.append(' '.join('%.16g' % v for v in (*a, *c)))
tx += ['', 'IBCS_Resistances:', '', 'Dielectrics:', '1 '+' '.join(mat), '']
open(out, 'w').write('\n'.join(tx))
