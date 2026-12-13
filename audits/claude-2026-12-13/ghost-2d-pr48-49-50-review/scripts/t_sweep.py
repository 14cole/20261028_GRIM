"""Frequency sweep, lossless bodies + reactive card: condition estimate and energy defect per frequency."""
import sys, numpy as np, pickle
from gh import run; from scene import ghost_text
P49 = sys.argv[1]; out = sys.argv[2]; C0 = 299792458.
B0 = (-.12, -.045, -.022, .032, 12+0j, 1+0j); B1 = (.055, .115, -.025, .028, 9+0j, 2+0j)
text = ghost_text([B0, B1], [(-.045, .055, -200j)], 0., n=24)
O = np.arange(0., 360., 2.); inc = [21., 111.]
freqs = np.round(np.linspace(.4, 3., 131), 4); rows = []
for chunk in np.array_split(freqs, 13):
    for f in chunk:
        r = run(P49, text, float(f), inc, obs=np.r_[O, [i + 180. for i in inc]])
        if r.get('error'): print(f, r['error'][:200]); continue
        k = 2*np.pi*f*1e9/C0; d = []
        for p in ('VV', 'HH'):
            G = r[p][0].reshape(2, -1); scat = np.sum(abs(G[:, :len(O)])**2, axis=1)*np.deg2rad(2.)/(8*np.pi*k)
            ext = np.array([G[i, len(O)+i].imag for i in range(2)])/k; d.append(np.max(abs(ext - scat)/abs(ext)))
        rows.append((f, r['condition_est_max'], r['residual_norm_max'], d[0], d[1], r['dense_largest_system']))
        print('%.4f GHz dofs %d cond %.2e res %.1e  energy defect VV %.1e HH %.1e' % (f, rows[-1][5], rows[-1][1], rows[-1][2], d[0], d[1]), flush=True)
pickle.dump(rows, open(out, 'wb'))
a = np.array(rows); print('max cond %.2e at %.3f; max defect VV %.1e at %.3f, HH %.1e at %.3f' % (a[:, 1].max(), a[a[:, 1].argmax(), 0], a[:, 3].max(), a[a[:, 3].argmax(), 0], a[:, 4].max(), a[a[:, 4].argmax(), 0]))
