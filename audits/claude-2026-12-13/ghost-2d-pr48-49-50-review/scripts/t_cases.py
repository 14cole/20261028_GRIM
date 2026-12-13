import sys, numpy as np, time, gc, pickle, os
from fem import Scene; from scene import ghost_text; from gh import run
P49 = sys.argv[1]; out = sys.argv[2]; only = sys.argv[3:] 
res = pickle.load(open(out, 'rb')) if os.path.exists(out) else {}
ANG = [7., 46., 84., 171., 217.]; OBS = [0., 60., 135., 200., 290.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j); Z = 120-35j
def mat(b, eps, mu): return b[:4] + (eps, mu)
cases = {
 'A bridge': dict(bodies=[B0, B1], sheets=[(-.045, .055, Z)]),
 'B left attached, right free': dict(bodies=[B0, B1], sheets=[(-.045, .03, Z)]),
 'C both free (10 mm gaps)': dict(bodies=[B0, B1], sheets=[(-.035, .045, Z)]),
 'D corner contact left': dict(bodies=[(-.12, -.045, -.054, 0., 3.4-.08j, 1+0j), B1], sheets=[(-.045, .055, Z)]),
 'E high contrast lossless': dict(bodies=[mat(B0, 12+0j, 1+0j), mat(B1, 9+0j, 2+0j)], sheets=[(-.045, .055, 377+0j)]),
 'F low Zs 5+2j': dict(bodies=[B0, B1], sheets=[(-.045, .055, 5+2j)]),
 'G high Zs 3000-1000j': dict(bodies=[B0, B1], sheets=[(-.045, .055, 3000-1000j)]),
 'H reactive -200j lossless': dict(bodies=[mat(B0, 3.4+0j, 1+0j), mat(B1, 2.2+0j, 1.1+0j)], sheets=[(-.045, .055, -200j)]),
 'I bridge 3 GHz': dict(bodies=[B0, B1], sheets=[(-.045, .055, Z)], freq=3e9, h=.0025),
 'J two cards, free ends, different Zs': dict(bodies=[B0, B1], sheets=[(-.045, -.005, 60+20j), (.01, .055, 400-90j)]),
 'K gap 1e-3': dict(bodies=[B0, B1], sheets=[(-.044, .055, Z)]),
 'K gap 1e-4': dict(bodies=[B0, B1], sheets=[(-.0449, .055, Z)]),
 'K gap 1e-5': dict(bodies=[B0, B1], sheets=[(-.04499, .055, Z)]),
 'K gap 1e-6': dict(bodies=[B0, B1], sheets=[(-.044999, .055, Z)]),
 'L magnetic lossy both': dict(bodies=[mat(B0, 1+0j, 4-1j), mat(B1, 5-2j, 3-.5j)], sheets=[(-.045, .055, Z)]),
 'M inductive +300j': dict(bodies=[B0, B1], sheets=[(-.045, .055, 20+300j)]),
}
for name, c in cases.items():
    if only and not any(name.startswith(o) for o in only): continue
    f = c.get('freq', 1e9); sc = dict(bodies=c['bodies'], sheets=c['sheets'], ys=0.)
    for te in (True, False):
        key = (name, 'fem', te)
        if key not in res:
            t = time.time(); s = Scene(f, te=te, h=c.get('h', .005), L=20 if te else 12, **sc)
            res[key] = s.amplitudes(ANG, OBS); print(name, 'fem', 'TE' if te else 'TM', s.ntot, '%.0fs' % (time.time()-t), flush=True)
            del s; gc.collect(); pickle.dump(res, open(out, 'wb'))
    for n, deg in ((16, 1), (32, 1), (64, 1), (16, 2)):
        key = (name, 'ghost', n, deg)
        if key not in res:
            r = run(P49, ghost_text(n=n, **sc), f/1e9, ANG, obs=OBS, degree=deg)
            if r.get('error'): print(name, n, deg, r['error'][:300]); continue
            res[key] = dict(VV=r['VV'][0].reshape(5, 5), HH=r['HH'][0].reshape(5, 5), dofs=r['dense_largest_system'], cond=r['condition_est_max'], res=r['residual_norm_max'], gate=r['quality_gate'])
            pickle.dump(res, open(out, 'wb'))
        g = res[key]; fe, fm = res[name, 'fem', True], res[name, 'fem', False]
        print('%-36s P%d n=%-3d dofs %-5d cond %.1e | TE/VV %.2e  TM/HH %.2e | recip TE %.1e TM %.1e' % (name, deg, n, g['dofs'], g['cond'],
              np.max(abs(g['VV']-fe))/np.max(abs(fe)), np.max(abs(g['HH']-fm))/np.max(abs(fm)), 0, 0), flush=True)
