import sys, numpy as np
from gh import run
ROOT = sys.argv[1]
body = 'Segment: body0 3\nproperties: 3 8 0 %s\n-0.12 -0.022 -0.12 0.032\n-0.12 0.032 -0.045 0.032\n-0.045 0.032 -0.045 -0.022\n-0.045 -0.022 -0.12 -0.022\n\n'
card = 'Segment: card 1\nproperties: 1 16 10 %s\n-0.03 0.0 0.055 0.0\n\n'
tail = 'IBCS_Resistances:\n10 constant 120 -35 0 0\n\nDielectrics:\n1 3.4 -0.08 1 0\n2 2.2 -0.18 1.1 -0.015\n'
ANG = [7., 46., 84., 171., 217.]
def go(name, text):
    r = run(ROOT, 'Title: t\n' + text + tail, 1., ANG)
    if r.get('error'): print('%-40s REJECTED %s' % (name, r['error'][:200].replace('\n', ' '))); return None
    v = np.r_[r['VV'][0], r['HH'][0]]; print('%-40s ACCEPTED' % name, np.round(v[[0, 5]], 5)); return v
a = go('diel only 1|0', body % '1 0'); b = go('diel only 1|2', body % '1 2'); c = go('diel only 2|0', body % '2 0')
if a is not None and b is not None: print('   1|2 vs 1|0 diff', np.max(abs(a-b))/np.max(abs(a)))
a = go('sheet only 0|0', card % '0 0'); b = go('sheet only 1|0', card % '1 0'); b2 = go('sheet only 1|1', card % '1 1')
if a is not None and b is not None: print('   sheet 1|0 vs 0|0 diff', np.max(abs(a-b))/np.max(abs(a)))
a = go('sheet+diel 0|0 , 1|0', body % '1 0' + card % '0 0'); b = go('sheet 1|0 + diel 1|0', body % '1 0' + card % '1 0'); c = go('sheet 0|0 + diel 1|2', body % '1 2' + card % '0 0'); d = go('sheet 2|2 + diel 1|2', body % '1 2' + card % '2 2')
