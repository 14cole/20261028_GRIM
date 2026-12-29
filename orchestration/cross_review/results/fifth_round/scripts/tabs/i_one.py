import sys, numpy as np
from kit import *; import i_rand
i_rand.seed = int(sys.argv[1]); n = int(sys.argv[2])
rng, info, taz, tf, az, f, units = i_rand.case(n)
print(info); print('true steps', np.round(np.unique(np.round(np.diff(taz), 6)), 5), 'stored steps', np.unique(np.round(np.diff(az), 6), return_counts=True))
try:
    from GRIM_Backend.isar.support import without_rounding
    v, u = without_rounding(np.sort(np.degrees(az) if units else az)); print('unit', u, 'largest error of positions: stored %.4f, new %.4f' % (np.abs((np.degrees(az) if units else az)-taz).max(), np.abs(v-taz).max()), 'as part of a step', np.abs(v-taz).max()/info['step']); print('new steps', np.round(np.unique(np.round(np.diff(v), 5)), 5))
    w, uf = without_rounding(f); print('f unit', uf, np.abs(f-tf).max(), np.abs(w-tf).max(), 'step', info['fstep'])
except ImportError: pass
center = (taz[0] + taz[-1])/2; lx = C0/(4*tf[-1]*1e9*np.radians(np.median(np.diff(taz)))); ly = C0/(4*np.median(np.diff(tf))*1e9)
half = float(rng.uniform(.3, .9))*min(lx, ly, 12.); r = half*np.sqrt(rng.random(3)); t = rng.uniform(0, 2*np.pi, 3)
pts = [(a*np.cos(b), a*np.sin(b), g) for a, b, g in zip(r, t, (0., -6., -12.))]
F = field(pts, taz, tf); recon = str(rng.choice(['auto', 'auto', 'fast', 'accurate'])); ap = str(rng.choice(['auto', 'coherent']))
c = center % 360; 
for label, A, B, U in (('stored', az, f, units), ('exact positions', taz, tf, {})):
    bs = image(grid(A, 0., B, F, units=U), reconstruction=recon, aperture_mode=ap)
    for b in bs:
        X, Y = np.asarray(b['x_range']), np.asarray(b['y_range']); m = np.asarray(b['magnitude']); i, j = np.unravel_index(np.nanargmax(m), m.shape)
        print(label, recon, ap, 'peak %.2f dB at (%.3f, %.3f)' % (20*np.log10(m[i, j]), X[i], Y[j]), 'targets', [tuple(np.round(p, 3)) for p in pts], 'levels', [round(float(level(b, p[0], p[1], .08*half)[0]), 2) for p in pts], 'limits', b['supported_area'] and np.round(b['supported_area']['limits'], 3), 'grid', m.shape, 'x', X[0].round(2), X[-1].round(2), {k: b.get(k) for k in ('resolved_reconstruction',)})
