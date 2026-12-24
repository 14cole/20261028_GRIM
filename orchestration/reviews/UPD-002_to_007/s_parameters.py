"""UPD-007's extraction on slabs whose S-parameters come from my own two-by-two field matching (exp(+jwt), free space)."""
import numpy as np
from ibc.s_parameters import SParameters, SampleSetup, extract
C0 = 299792458.
def slab(f, eps, mu, d):
    k0 = 2*np.pi*f*1e9/C0; n = np.sqrt(eps*mu); n = np.where(n.imag > 0, -n, n); z = np.sqrt(mu/eps); z = np.where(z.real < 0, -z, z)
    s11, s21 = np.zeros((2, f.size), complex)
    for i in range(f.size):                     # unknowns: reflected, two waves inside, transmitted
        a = np.exp(-1j*k0[i]*n[i]*d)
        m = np.array([[-1, 1, 1, 0], [1, 1/z[i], -1/z[i], 0], [0, a, 1/a, -1], [0, a/z[i], -1/(a*z[i]), -1]])
        s11[i], _, _, s21[i] = np.linalg.solve(m, [1, 1, 0, 0])
    return s11, s21
f = np.linspace(8, 12, 81)
def lorentz(f0, strength, width): return 1 + strength*f0**2/(f0**2 - f**2 + 1j*f*width)
def go(name, eps, mu, d, conj=False, zeros=False, **more):
    s11, s21 = slab(f, eps, mu, d)
    data = SParameters(f, s11, s21, 0*s21, 0*s11) if zeros else SParameters(f, s11, s21, s21, s11)
    try: r = extract(data, SampleSetup(thickness_m=d, conjugate=conj, **more))
    except ValueError as e: return print(f'{name}: REFUSED: {e}')
    e = max(np.max(abs(r.eps/eps - 1)), np.max(abs(r.mu/mu - 1)))
    print(f'{name}: worst error {100*e:.3g} %, at 10 GHz eps {r.eps[40]:.3g} mu {r.mu[40]:.3g} (true {eps[40]:.3g}, {mu[40]:.3g}); notes: {list(r.notes)}')
flat = np.ones(f.size)
go('plain absorber 2 mm', (9-1j)*flat, (1.8-.7j)*flat, .002)
go('foam 5 mm', (1.08-.002j)*flat, (1+0j)*flat, .005)
go('foam 5 mm, S12 and S22 written as zeros', (1.08-.002j)*flat, (1+0j)*flat, .005, zeros=True)
go('plain absorber 2 mm, S12 and S22 written as zeros', (9-1j)*flat, (1.8-.7j)*flat, .002, zeros=True)
res = lorentz(9., .8, 2.)
print('resonant mu from', np.round(res[[0, 40, 80]], 2))
go('resonant absorber 1 mm', (10-.3j)*flat, res, .001)
go('resonant absorber 1 mm, with the option the message names', (10-.3j)*flat, res, .001, conj=True)
bad = n = 0; rng = np.random.default_rng(0)
for _ in range(200):
    eps, mu, d = rng.uniform(5, 15)*(1-1j*rng.uniform(.01, .2))*flat, lorentz(rng.uniform(6, 14), rng.uniform(.3, 1.5), rng.uniform(1, 6)), rng.uniform(.0005, .003)
    s11, s21 = slab(f, eps, mu, d); n += 1
    try: extract(SParameters(f, s11, s21), SampleSetup(thickness_m=d))
    except ValueError: bad += 1
print(f'{bad} of {n} noise-free resonant absorbers refused')
