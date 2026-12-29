"""Rows of an exported IBC: error of the straight line between rows, seen on my own dense grid."""
import sys, time, random, math, collections, pickle
import numpy as np
from ibc.compute import LoadedLayer, ConstantMaterial, MaterialTable
import ibc.impedance_rows as ir
ETA0 = math.sqrt(4e-7*math.pi/8.854187817e-12); C0 = 1/math.sqrt(4e-7*math.pi*8.854187817e-12)
def myz(f, stack):
    """own solver: normal incidence, PEC, by admittance/impedance pair (E,H); f array in GHz"""
    k0 = 2*np.pi*f*1e9/C0; e = np.zeros(f.size, complex); h = np.ones(f.size, complex)
    for s in reversed(stack):
        if len(s) == 2: h = h + e*ETA0/s[1]; continue
        eps, mu = (np.interp(f, s[3], v.real)+1j*np.interp(f, s[3], v.imag) for v in (s[0], s[1])) if len(s) == 4 else (s[0], s[1])
        n = np.sqrt(eps*mu+0j); n = np.where(n.imag > 0, -n, n); z = mu/n; p = k0*n*s[2]
        c, si = np.cos(p), 1j*np.sin(p); e, h = c*e+z*si*h, si/z*e+c*h
        m = np.maximum(abs(e), abs(h)); e, h = e/m, h/m
    return e, h
def layers_of(stack):
    out = []
    for s in stack:
        if len(s) == 2: out.append(LoadedLayer(0., False, 0., None, None, True, s[1]))
        elif len(s) == 4: out.append(LoadedLayer(s[2], False, 0., MaterialTable(list(s[3]), list(s[0]), list(s[1])), None))
        else: out.append(LoadedLayer(s[2], False, 0., ConstantMaterial(s[0], s[1]), None))
    return out
def random_stack(rng):
    st = []
    for _ in range(rng.choice([1, 1, 2, 2, 3, 3, 4, 5])):
        k = rng.random()
        if k < .25: st.append(('sheet', rng.choice([10, 30, 100, 200, 377, 500, 1000, 3000]))); continue
        tan = rng.choice([0, 1e-4, 1e-3, 5e-3, .02, .1, .5]); er = rng.choice([1, 1.05, 2.2, 2.55, 3.4, 4.4, 6, 9.8, 16, 30])
        m = 1+0j
        if rng.random() < .25: mr = rng.uniform(1, 5); m = complex(mr, -mr*rng.choice([0, .01, .1, .5, 1]))
        d = rng.choice([.127e-3, .508e-3, 1e-3, 1.5e-3, 3.175e-3, 6.35e-3, 10e-3, 20e-3])*rng.uniform(.8, 1.25)
        st.append((complex(er, -er*tan), m, d))
    return st
def worst_error(rows, stack, lo, hi, dense=60001):
    rf, rz = np.array(rows.frequencies), np.array(rows.impedance)
    def err(f):
        e, h = myz(f, stack); exact = (e-h)/(e+h)
        z = np.interp(f, rf, rz.real)+1j*np.interp(f, rf, rz.imag); return abs((z-ETA0)/(z+ETA0)-exact)
    f = np.linspace(lo, hi, dense); f = np.union1d(f, np.concatenate([rf[:-1]+(rf[1:]-rf[:-1])*u for u in (.1, .25, .4, .5, .6, .75, .9)]))
    e = err(f); order = np.argsort(-e)[:5]; best = (e.max(), f[e.argmax()])
    for i in order:   # sharpen
        a, b = f[max(0, i-1)], f[min(f.size-1, i+1)]
        g = np.linspace(a, b, 401); eg = err(g)
        if eg.max() > best[0]: best = (eg.max(), g[eg.argmax()])
    return best
if __name__ == '__main__':
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; N = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    rng = random.Random(seed); t0 = time.time(); spent = 0; res = []
    for n in range(N):
        if time.time()-t0 > 100: break
        st = random_stack(rng)
        if all(len(s) == 2 for s in st): continue
        lo, hi, step = rng.choice([(2, 18, .1), (2, 18, .5), (2, 18, 1), (8, 12, .1), (8, 12, .5), (1, 10, .25), (2, 18, 2), (2, 18, 4)])
        fs = np.linspace(lo, hi, round((hi-lo)/step)+1).tolist()
        t = time.time(); f = lambda q: ir.compute_stack_impedance_many(q, layers_of(st), 'pec')
        if hasattr(ir, 'refine_stack_rows'): rows = ir.refine_stack_rows(fs, layers_of(st))
        else:
            from ibc.compute import compute_stack_impedance_many as c; L = layers_of(st); rows = ir.refine_impedance_rows(fs, lambda q: c(q, L, 'pec'))
        spent += time.time()-t
        e, at = worst_error(rows, st, lo, hi); res.append((e, at, rows.added, rows.unresolved, rows.after, (lo, hi, step), st))
    e = np.array([r[0] for r in res]); quiet = np.array([r[3] == 0 for r in res])
    print(f'{len(res)} stacks, refinement took {spent:.1f} s, rows added median {np.median([r[2] for r in res]):.0f} max {max(r[2] for r in res)}')
    for lim in (.0101, .011, .0125, .015, .02, .05, .1, .5): print(f'true error above {lim}: {np.sum(e > lim)}, of these without notice {np.sum((e > lim) & quiet)}')
    print('unresolved reported:', np.sum(~quiet))
    for r in sorted([r for r in res if r[3] == 0], key=lambda r: -r[0])[:8]: print(f'  {r[0]:.4f} at {r[1]:.6f} GHz, claimed {r[4]:.4f}, added {r[2]}, sweep {r[5]}, {r[6]}')
    print('reported unresolved:'); 
    for r in [r for r in res if r[3]][:6]: print(f'  {r[0]:.4f} at {r[1]:.6f} GHz, claimed {r[4]:.4f}, added {r[2]}, unresolved {r[3]}, sweep {r[5]}, {r[6]}')
