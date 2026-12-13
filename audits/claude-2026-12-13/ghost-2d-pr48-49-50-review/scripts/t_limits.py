import sys, numpy as np
from gh import run; from scene import ghost_text
P49 = sys.argv[1]; C0 = 299792458.
ANG = [7., 46., 84., 171., 217.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j)
def rel(a, b): return np.max(abs(a-b))/np.max(abs(b))
def amps(text, **kw):
    r = run(P49, text, 1., ANG, **kw)
    if r.get('error'): return None, r
    return {p: r[p][0] for p in ('VV', 'HH')}, r
n = 16
print('== Zs -> infinity: bridge vs dielectric-only (existing formulation)')
full = ghost_text([B0, B1], [(-.045, .055, 1+0j)], 0., n=n)
diel_only = full[:full.index('Segment: card0')] + full[full.index('Dielectrics:'):]
d, rd = amps(diel_only); print('  dielectric only dofs', rd['dense_largest_system'], rd.get('error'))
for z in (1e3, 1e5, 1e7, 1e9, 1e12):
    a, r = amps(ghost_text([B0, B1], [(-.045, .055, complex(z))], 0., n=n))
    print('  Zs=%.0e  cond %.1e res %.1e  VV %.2e  HH %.2e' % (z, r['condition_est_max'], r['residual_norm_max'], rel(a['VV'], d['VV']), rel(a['HH'], d['HH'])) if a else r['error'][:200], flush=True)
print('== contrast -> 0: bridge vs sheet-only (existing formulation)')
sheet_only = 'Title: s\n' + full[full.index('Segment: card0'):full.index('Dielectrics:')].replace('constant 1 0', 'constant 120 -35')
s, rs = amps(sheet_only); print('  sheet only dofs', rs['dense_largest_system'], rs.get('error'))
for de in (1e-1, 1e-2, 1e-3, 1e-4, 1e-6, 1e-9):
    b0 = B0[:4] + (1+de+0j, 1+0j); b1 = B1[:4] + (1+de+0j, 1+de+0j)
    a, r = amps(ghost_text([b0, b1], [(-.045, .055, 120-35j)], 0., n=n))
    print('  eps-1=%.0e cond %.1e res %.1e  VV %.2e  HH %.2e' % (de, r['condition_est_max'], r['residual_norm_max'], rel(a['VV'], s['VV']), rel(a['HH'], s['HH'])) if a else r['error'][:200], flush=True)
print('== Zs -> 0 (conducting-screen limit): successive differences')
prev = None
for z in (10., 1., 1e-1, 1e-2, 1e-3, 1e-5, 1e-8):
    a, r = amps(ghost_text([B0, B1], [(-.045, .055, complex(z))], 0., n=n))
    if a is None: print('  Zs=%g' % z, r['error'][:200]); continue
    print('  Zs=%-6g cond %.1e res %.1e gate %s' % (z, r['condition_est_max'], r['residual_norm_max'], r['quality_gate']), ('change VV %.2e HH %.2e' % (rel(a['VV'], prev['VV']), rel(a['HH'], prev['HH'])) if prev else ''), flush=True)
    prev = a
