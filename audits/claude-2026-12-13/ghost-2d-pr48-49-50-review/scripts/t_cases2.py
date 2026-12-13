import sys, numpy as np, time, gc, pickle, os
from fem import Scene; from scene import ghost_text, fem_sheets; from gh import run
P49 = sys.argv[1]; out = sys.argv[2]; only = sys.argv[3:] 
res = pickle.load(open(out, 'rb')) if os.path.exists(out) else {}
ANG = [7., 46., 84., 171., 217.]; OBS = [0., 60., 135., 200., 290.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j); Z = 120-35j
def mat(b, eps, mu): return b[:4] + (eps, mu)
cases = {
 'T linear taper 30-10j to 600+100j': dict(bodies=[B0, B1], sheets=[(-.045, .055, (30-10j, 600+100j))]),
 'U corner contact both ends': dict(bodies=[(-.12, -.045, -.054, 0., 3.4-.08j, 1+0j), (.055, .115, 0., .053, 2.2-.18j, 1.1-.015j)], sheets=[(-.045, .055, Z)]),
 'V electrically small 0.1 GHz': dict(bodies=[B0, B1], sheets=[(-.045, .055, Z)], freq=.1e9, h=.01),
 'W 6 GHz': dict(bodies=[B0, B1], sheets=[(-.045, .055, Z)], freq=6e9, h=.002, runs=((32, 1), (64, 1), (128, 1), (32, 2))),
 'X three bodies, two cards': dict(bodies=[(-.12, -.06, -.022, .032, 3.4-.08j, 1+0j), (-.01, .02, -.04, .015, 6-1j, 1+0j), (.07, .115, -.025, .028, 2.2-.18j, 1.1-.015j)],
                                    sheets=[(-.06, -.01, 60+20j), (.02, .07, 400-90j)]),
 'Y eps 40 lossless + eps 2': dict(bodies=[mat(B0, 40+0j, 1+0j), mat(B1, 2+0j, 1+0j)], sheets=[(-.045, .055, Z)], runs=((32, 1), (64, 1), (128, 1), (32, 2))),
 'Z very lossy eps 4-20j': dict(bodies=[mat(B0, 4-20j, 1+0j), mat(B1, 2.2-.18j, 1.1-.015j)], sheets=[(-.045, .055, Z)]),
}
for name, c in cases.items():
    if only and not any(name.startswith(o) for o in only): continue
    f = c.get('freq', 1e9); sc = dict(bodies=c['bodies'], sheets=c['sheets'], ys=0.)
    for te in (True, False):
        key = (name, 'fem', te)
        if key not in res:
            t = time.time(); s = Scene(f, te=te, h=c.get('h', .005), L=20 if te else 12, bodies=sc['bodies'], sheets=fem_sheets(sc['sheets']), ys=0.)
            res[key] = s.amplitudes(ANG, OBS); print(name, 'fem', 'TE' if te else 'TM', s.ntot, '%.0fs' % (time.time()-t), flush=True)
            del s; gc.collect(); pickle.dump(res, open(out, 'wb'))
    for n, deg in c.get('runs', ((16, 1), (32, 1), (64, 1), (16, 2))):
        key = (name, 'ghost', n, deg)
        if key not in res:
            r = run(P49, ghost_text(n=n, **sc), f/1e9, ANG, obs=OBS, degree=deg)
            if r.get('error'): print(name, n, deg, r['error'][:300]); continue
            res[key] = dict(VV=r['VV'][0].reshape(5, 5), HH=r['HH'][0].reshape(5, 5), dofs=r['dense_largest_system'], cond=r['condition_est_max'], res=r['residual_norm_max'], gate=r['quality_gate'])
            pickle.dump(res, open(out, 'wb'))
        g = res[key]; fe, fm = res[name, 'fem', True], res[name, 'fem', False]
        print('%-36s P%d n=%-3d dofs %-5d cond %.1e | TE/VV %.2e  TM/HH %.2e | recip TE %.1e TM %.1e' % (name, deg, n, g['dofs'], g['cond'],
              np.max(abs(g['VV']-fe))/np.max(abs(fe)), np.max(abs(g['HH']-fm))/np.max(abs(fm)), 0, 0), flush=True)
