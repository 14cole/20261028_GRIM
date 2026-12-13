import sys, numpy as np
from gh import run; from scene import ghost_text
P49 = sys.argv[1]; ANG = [7., 46., 84., 171., 217.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j)
def rel(a, b): return np.max(abs(a-b))/np.max(abs(b))
def amps(text):
    r = run(P49, text, 1., ANG); return {p: r[p][0] for p in ('VV', 'HH')}, r
ref = {}
for n in (16, 32, 64, 128):
    full = ghost_text([B0, B1], [(-.045, .055, 1e9+0j)], 0., n=n)
    d, rd = amps(full[:full.index('Segment: card0')] + full[full.index('Dielectrics:'):]); a, r = amps(full)
    s, rs = amps('Title: s\n' + full[full.index('Segment: card0'):full.index('Dielectrics:')].replace('constant 1000000000 0', 'constant 120 -35'))
    e, re_ = amps(ghost_text([B0[:4] + (1+1e-9+0j, 1+0j), B1[:4] + (1+1e-9+0j, 1+1e-9+0j)], [(-.045, .055, 120-35j)], 0., n=n))
    ref[n] = (d, a, s, e)
    print('n=%-3d Zs=1e9 vs dielectric-only(dofs %d vs %d): VV %.2e HH %.2e | eps=1+1e-9 vs sheet-only(dofs %d vs %d): VV %.2e HH %.2e' % (n, r['dense_largest_system'], rd['dense_largest_system'],
          rel(a['VV'], d['VV']), rel(a['HH'], d['HH']), re_['dense_largest_system'], rs['dense_largest_system'], rel(e['VV'], s['VV']), rel(e['HH'], s['HH'])), flush=True)
for n in (16, 32, 64):
    print('n=%d self-convergence to n=128:' % n, *['%s %s %.1e' % (lab, p, rel(ref[n][i][p], ref[128][i][p])) for i, lab in enumerate(('diel-only', 'mixed-Zinf', 'sheet-only', 'mixed-eps1')) for p in ('VV', 'HH')])
