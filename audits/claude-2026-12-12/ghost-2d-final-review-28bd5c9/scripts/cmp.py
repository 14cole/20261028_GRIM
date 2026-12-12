"""cmp.py A.npz B.npz -> per-polarization complex-field difference relative to channel peak, and max dB difference."""
import sys, numpy as np
def load(p):
    d = np.load(p); return d['pol'], d['num']
def compare(a, b):
    pa, na = load(a); pb, nb = load(b)
    assert np.array_equal(pa, pb) and np.allclose(na[:, :3], nb[:, :3]), 'grids differ'
    out = {}
    for p in sorted(set(pa)):
        m = pa == p
        fa = na[m, 3] + 1j*na[m, 4]; fb = nb[m, 3] + 1j*nb[m, 4]
        peak = np.abs(fb).max()
        big = np.abs(fb) > 1e-3*peak
        out[p] = (float(np.abs(fa-fb).max()/peak), float(np.abs(20*np.log10(np.abs(fa[big])/np.abs(fb[big]))).max()))
    return out
if __name__ == '__main__':
    r = compare(sys.argv[1], sys.argv[2])
    print(' '.join('{} field {:.2e} dB {:.2e}'.format(p, *v) for p, v in r.items()))
