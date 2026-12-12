import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from cmp import compare
out = sys.argv[1]
cases = sys.argv[2:]
print('%-12s | %-25s | %-25s | %-25s' % ('case', 'dense dev vs main', 'main compressed vs dense', 'dev compressed vs dense'))
for c in cases:
    cells = []
    for a, b in (('dev_dense', 'main_dense'), ('main_compressed', 'main_dense'), ('dev_compressed', 'dev_dense')):
        try:
            r = compare('%s/%s_%s.npz' % (out, c, a), '%s/%s_%s.npz' % (out, c, b))
            cells.append('VV %.1e HH %.1e' % (r['VV'][0], r['HH'][0]))
        except Exception as e:
            cells.append('n/a ' + type(e).__name__)
    print('%-12s | %-25s | %-25s | %-25s' % (c, *cells))
