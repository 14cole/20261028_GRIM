import sys, json, numpy as np
a, b = np.load(sys.argv[1]), np.load(sys.argv[2])
pa, na, nb = a['pol'], a['num'], b['num']
assert np.array_equal(pa, b['pol']) and np.allclose(na[:, :3], nb[:, :3])
fa = na[:, 3]+1j*na[:, 4]; fb = nb[:, 3]+1j*nb[:, 4]
rows = []
for f in np.unique(na[:, 0]):
    r = [f]
    for p in ('VV', 'HH'):
        m = (na[:, 0] == f) & (pa == p)
        r += [np.abs(fa[m]-fb[m]).max()/np.abs(fb[m]).max(), np.abs(20*np.log10(np.abs(fa[m])/np.abs(fb[m]))).max(), na[m, 6].max(), nb[m, 6].max()]
    rows.append(r)
rows = np.array(rows)
print('freq            VV field-diff  VV dB-diff  resA     resB   | HH field-diff HH dB-diff')
for r in rows:
    if r[1] > float(sys.argv[3]) or r[5] > float(sys.argv[3]):
        print('%.9f  %.2e  %.2e  %.1e %.1e | %.2e %.2e' % (r[0], r[1], r[2], r[3], r[4], r[5], r[6]))
print('max VV %.2e HH %.2e; median VV %.2e HH %.2e' % (rows[:, 1].max(), rows[:, 5].max(), np.median(rows[:, 1]), np.median(rows[:, 5])))
