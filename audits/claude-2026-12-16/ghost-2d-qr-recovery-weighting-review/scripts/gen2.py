"""Concentric penetrable circles: shell (outer radius R, material 1) around a core (radius A, material 2); n straight sides per circle.
usage: gen2.py OUT.geo SIDES CORE_EPS_RE CORE_EPS_IM [SHELL_EPS_RE SHELL_EPS_IM] [R A]"""
import sys
import numpy as np
out, n = sys.argv[1], int(sys.argv[2]); core = sys.argv[3:5]; shell = sys.argv[5:7] if len(sys.argv) > 6 else ['3.4', '-0.08']
R, A = (float(sys.argv[7]), float(sys.argv[8])) if len(sys.argv) > 8 else (.10, .045)
tx = ['Title: concentric dielectrics']
for label, kind, mat, r in (('outer', 3, '1 0', R), ('inner', 5, '1 2', A)):
    tx += ['Segment: %s %d' % (label, kind), 'properties: %d 1 0 %s' % (kind, mat)]
    t = -2*np.pi*np.arange(n)/n; xy = r*np.stack((np.cos(t), np.sin(t)), axis=1)
    tx += [' '.join('%.16g' % v for v in (*a, *c)) for a, c in zip(xy, np.roll(xy, -1, axis=0))]
tx += ['', 'Dielectrics:', '1 %s %s 1 0' % tuple(shell), '2 %s %s 1 0' % tuple(core), '']
open(out, 'w').write('\n'.join(tx))
