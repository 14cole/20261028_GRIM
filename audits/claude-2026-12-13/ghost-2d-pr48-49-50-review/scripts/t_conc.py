import sys, numpy as np
sys.path.insert(0, sys.argv[1] if False else '.')
from gh import run; import ref
P49 = sys.argv[1]
ang = [0., 37., 121.]; obs = [0., 37., 90., 180., 263.]
cases = [('base .08GHz', .08e9, 1., 1.6, 2.5-.08j, 1.1-.01j, 120-35j),
         ('lossless .3GHz', .3e9, 1., 1.6, 4+0j, 1+0j, 200+0j),
         ('reactive .3GHz', .3e9, 1., 1.6, 4+0j, 1+0j, 0+150j),
         ('lowZ .2GHz', .2e9, 1., 1.3, 2.5-.5j, 2-.3j, 5+2j),
         ('highZ .2GHz', .2e9, 1., 1.3, 12+0j, 1+0j, 2000-900j),
         ('close b=1.02', .15e9, 1., 1.02, 3+0j, 1+0j, 80+40j)]
for name, f, a, b, eps, mu, zs in cases:
    for N in (96, 192, 384):
        # polygon with equal area to circle: scale radius so inscribed polygon area matches
        sc = np.sqrt(2*np.pi/(N*np.sin(2*np.pi/N)))
        text = ref.circles_text(N, int(N*1.5)//2*2, a*sc, b*np.sqrt(2*np.pi/(int(N*1.5)//2*2*np.sin(2*np.pi/(int(N*1.5)//2*2)))), eps, mu, zs)
        r = run(P49, text, f/1e9, ang, obs=obs)
        if r.get('error'): print(name, N, r['error']); continue
        line = [name, N, r['dense_largest_system'], 'cond %.2e' % (r['condition_est_max'] or 0)]
        for pol, te in (('VV', True), ('HH', False)):
            g = r[pol].reshape(len(ang), len(obs))
            ex = np.array([ref.concentric(f, a, b, eps, mu, zs, te, np.deg2rad(np.array(obs) - ai)) for ai in ang])
            line.append('%s %.2e (peak %.3g)' % (pol, np.max(abs(g - ex))/np.max(abs(ex)), np.max(abs(ex))))
        print(*line, flush=True)
