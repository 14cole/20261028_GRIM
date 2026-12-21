"""Does an equal-area smooth body reproduce the polygon answer? Scale each smooth curve about its centroid so its area equals
the area of the 328-chord polygon, solve with my reference, compare with the product run on the literal 328-chord polygon."""
import sys, numpy as np
sys.path.insert(0, sys.argv[1]); import mfs
o = sys.argv[2]
def area_centroid(z):
    x, y = z.real, z.imag; xn, yn = np.roll(x, -1), np.roll(y, -1); c = x*yn-xn*y; A = c.sum()/2
    return A, complex(((x+xn)*c).sum(), ((y+yn)*c).sum())/(6*A)
sc = []
for i in (0, 1):
    Ap, _ = area_centroid(mfs.curve('skew', i, 2*np.pi*np.arange(328)/328)[0]); As, cs = area_centroid(mfs.curve('skew', i, 2*np.pi*np.arange(65536)/65536)[0])
    sc.append((np.sqrt(Ap/As), cs)); print('curve', i, 'polygon/smooth area ratio %.9f  linear scale %.9f  predicted frequency shift of a size-scaled mode %.1f kHz at 1480 MHz' % (Ap/As, sc[-1][0], (1/sc[-1][0]-1)*1480e3))
orig = mfs.curve
def scaled(which):
    def f(fam, i, t):
        z, dz = orig(fam, i, t)
        if i in which: s, c = sc[i]; return c+s*(z-c), s*dz
        return z, dz
    return f
G = np.load(o+'/g-skewp1.npy'); G2 = np.load(o+'/g-fixed656.npy'); R = np.load(o+'/mfs-skew.npy')
rel = lambda x, y: ['%.3e' % v for v in abs(x-y).max(0)/abs(y).max(0)]
print('product 328-chord P1 vs smooth reference', rel(G, R), '; 656 collinear P1 vs smooth', rel(G2, R))
for which in ((1,), (0,), (0, 1)):
    mfs.curve = scaled(which); F = mfs.solve('skew', 1.48, 400., N=(400, 500), tau=(6, 6)); mfs.curve = orig
    np.save(o+'/mfs-skew-scaled-%s.npy' % ''.join(map(str, which)), F)
    print('equal-area smooth body, scaled curves', which, ': product 328 P1 vs it', rel(G, F), '; 656 collinear P1 vs it', rel(G2, F), '; it vs smooth reference', rel(F, R), flush=True)
