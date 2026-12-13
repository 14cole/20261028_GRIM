"""PR 48 edge paths: P2 basis, bistatic compressed, open PEC strip with a sheet, two conductors, polygonal (non-circular) conductor at resonance."""
import sys, numpy as np
from gh import run; import ref
roots = {'main': sys.argv[1], 'p48': sys.argv[2]}
sc = lambda n: np.sqrt(2*np.pi/(n*np.sin(2*np.pi/n)))
N, Ns = 128, 192; zs = 120-35j; f = .114737e9; ang = [0., 37., 121.]
text = ref.circles_text(N, Ns, sc(N), 1.6*sc(Ns), 1+0j, 1+0j, zs, pec=True)
ex = {te: np.array([ref.concentric(f, 1., 1.6, 1, 1, zs, te, np.deg2rad(np.array(ang) - a), core='pec') for a in ang]) for te in (True, False)}
env = {'GHOST_HMATRIX_MIN_UNKNOWNS': '1'}
for tag, root in roots.items():
    for deg in (1, 2):
        for be in ('dense', 'compressed'):
            r = run(root, text, f/1e9, ang, obs=ang, backend=be, degree=deg, env=env)
            if r.get('error'): print('%-4s P%d %-10s bistatic: %s' % (tag, deg, be, r['error'][:150])); continue
            print('%-4s P%d %-10s bistatic %-12s cond %.2e | VV %.2e HH %.2e (vs analytic, at the TM interior resonance)' % (tag, deg, be, r['linear_backend'], r['condition_est_max'],
                  np.max(abs(r['VV'][0].reshape(3, 3)-ex[True]))/np.max(abs(ex[True])), np.max(abs(r['HH'][0].reshape(3, 3)-ex[False]))/np.max(abs(ex[False]))), flush=True)
strip = 'Title: s\nSegment: p 2\nproperties: 2 24 0 0 0\n-0.1 0.05 0.1 0.05\n\nSegment: c 1\nproperties: 1 24 10 0 0\n-0.1 -0.05 0.1 -0.05\n\nIBCS_Resistances:\n10 constant 120 -35 0 0\n\nDielectrics:\n'
for tag, root in roots.items():
    out = {}
    for be in ('dense', 'compressed'):
        r = run(root, strip, 2., ang, backend=be, env=env); out[be] = r
        print('%-4s open PEC strip + card %-10s: %s' % (tag, be, r.get('error', '')[:120] if r.get('error') else 'ok backend %s cond %.2e warnings %d' % (r['linear_backend'], r['condition_est_max'], len(r['warnings']))))
    if all('VV' in o for o in out.values()): print('     compressed vs dense: VV %.1e HH %.1e' % tuple(np.max(abs(out['compressed'][p]-out['dense'][p]))/np.max(abs(out['dense'][p])) for p in ('VV', 'HH')))
