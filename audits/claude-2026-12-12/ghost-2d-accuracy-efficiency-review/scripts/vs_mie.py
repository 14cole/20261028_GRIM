import sys, numpy as np
sys.path.insert(0, sys.argv[1]); import mie
out = sys.argv[2]
cases = dict(circ_pec=('pec', dict()), circ_ibc=('ibc', dict(zs=150+80j)), circ_diel=('diel', dict(eps=4-.5j, mu=1)),
             circ_mag=('diel', dict(eps=3-.3j, mu=2-.5j)), circ_coat=('coat', dict(eps=6-1j, mu=2-1j, b=1.)))
for name, (kind, kw) in cases.items():
    for br in ('main', 'dev'):
        d = np.load('{}/{}_{}_dense.npz'.format(out, name, br)); pol, num = d['pol'], d['num']
        a = .9 if kind == 'coat' else 1.
        line = [name, br]
        for p in ('VV', 'HH'):
            m = pol == p
            inc, sc = num[m, 1], num[m, 2]; f = num[m, 3] + 1j*num[m, 4]; w = num[m, 5]
            best = None
            for apol in ('TM', 'TE'):
                for sign in (0., 180.):
                    ref, fr = mie.width(kind, .6, a, sc - inc + sign, **kw)
                    r = ref[apol]; g = fr[apol]
                    big = r > 1e-3*r.max()
                    db = np.abs(10*np.log10(w[big]/r[big])).max()
                    c = np.vdot(g, f)/np.vdot(g, g)       # one complex constant for the whole pattern
                    ph = np.abs(f - c*g).max()/np.abs(f).max()
                    if best is None or db < best[0]: best = (db, apol, sign, ph, abs(c), np.degrees(np.angle(c)))
            line.append('{}={} off{:g}: maxdB {:.4f}, complex pattern mismatch {:.1e}, |c| {:.5f} arg {:.2f}'.format(p, best[1], best[2], best[0], best[3], best[4], best[5]))
        print(' | '.join(line))
