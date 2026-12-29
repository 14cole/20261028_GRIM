"""Trial outside GHOST: the layer's normal-polarization term K*d*(1-1/eps) becomes K*(M + d^2/12*K)^-1*M*d*(1-1/eps), so that it stays bounded for changes along the layer that are shorter than its thickness.
ghost_strip_law.py x WIDTH_M THICKNESS_M EPS START STOP STEP [N ...]    against the real slab (TYPE 3 rectangle)"""
import sys, time, inspect
from ghost_kit import *
from ghost_backend.twod.formulations import thin_layer as tl
from scipy.sparse.linalg import splu
class Bounded:
    def __init__(self, smooth, stiff, mass, d, sign=1.): self.a, self.k, self.m, self.lu, self.s = smooth.tocsr(), stiff.tocsr(), mass.tocsr(), None, sign; self.f = (mass + d * d / 12. * stiff).tocsc(); self.lu = splu(self.f)
    def __matmul__(self, x): return self.s * (self.a @ x + self.k @ self.lu.solve(np.asarray(self.m @ x, complex)))
    def __neg__(self):
        other = object.__new__(Bounded); other.__dict__ = dict(self.__dict__, s=-self.s); return other
old = 'C = (C + coo_matrix((values, (rows, columns)), shape=(n, n))).tocsr()'
new = 'C = Kept(C, coo_matrix((values, (rows, columns)), shape=(n, n)), mass, d, normal_term)'
class Kept(Bounded):
    def __init__(self, smooth, stiff, mass, d, normal): super().__init__(smooth.astype(complex), stiff, mass, 0.); self.f = (mass.astype(complex) + d * d / 12. * (stiff / normal)).tocsc(); self.lu = splu(self.f)
name_of, function = next((k, v) for k, v in vars(tl).items() if inspect.isfunction(v) and v.__module__ == tl.__name__ and old in inspect.getsource(v))
original, tl.Kept = function, Kept
place = {}; exec(compile(inspect.getsource(function).replace(old, new), tl.__file__, 'exec'), tl.__dict__, place); changed = place[name_of]
import ghost_backend.twod.solver as rcs
users = [m for m in list(sys.modules.values()) if getattr(m, '__name__', '').startswith('ghost_backend') and vars(m).get(name_of) is function]
def switch(which):
    for m in users: setattr(m, name_of, which)
print('changed', name_of, 'in', [m.__name__ for m in users])
W, T, eps = float(sys.argv[2]), float(sys.argv[3]), complex(sys.argv[4]); fs = np.arange(float(sys.argv[5]), float(sys.argv[6]) + 1e-9, float(sys.argv[7])); counts = [int(v) for v in sys.argv[8:]] or [0]
ang = [0., 15., 30., 45., 60., 75., 90.]; die = f'1 {eps.real:g} {eps.imag:g} 1 0'
slab = snapshot([('3 -40 0 1 0', np.array([[-W / 2, -T / 2], [-W / 2, T / 2], [W / 2, T / 2], [W / 2, -T / 2]]), True)], '', die)
began = time.time(); out = {}
for f in fs:
    ref = mono(slab, float(f), ang, 'dense', 2)
    for n in counts:
        strip = snapshot([(f'1 {n} 10 0 0', np.array([[-W / 2, 0], [W / 2, 0]]), False)], f'10 thin_dielectric {T:g} 1', die)
        for name, which in (('as GHOST is', original), ('bounded law', changed)):
            switch(which)
            try: r = mono(strip, float(f), ang)
            except Exception as exc: print('refused', name, n, f, str(exc)[:90]); continue
            out.setdefault((n, name), []).append((100 * np.abs(r['VV'] - ref['VV']).max() / np.abs(ref['VV']).max(), 100 * np.abs(r['HH'] - ref['HH']).max() / np.abs(ref['HH']).max(), np.abs(width_db(r['VV'], f) - width_db(ref['VV'], f)).max(), f))
    if time.time() - began > 85: print('time at', f); break
switch(original)
print(f'{1e3*W:g} mm wide, {1e3*T:g} mm thick, eps {eps}, {fs[0]:g} to {f:g} GHz, {time.time()-began:.0f} s')
for (n, name), rows in out.items():
    a = np.array(rows); print(f'   N {n:4d} {name:12s} VV worst {a[:,0].max():6.2f} % of the peak at {a[a[:,0].argmax(),3]:.3f} GHz, median {np.median(a[:,0]):.2f} % | HH worst {a[:,1].max():.2f} % | VV largest {a[:,2].max():.1f} dB, frequencies over 3 dB: {int((a[:,2]>3).sum())} of {len(a)}')
