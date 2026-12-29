"""S-parameter extraction on random samples with known eps and mu, in coax (2 to 18 GHz) and in an X-band waveguide. SEED SECONDS [FILE for one line per sample]
Right = the median error of n = sqrt(eps mu) is below 5% (a wrong whole turn of the phase changes n by far more in most samples)."""
import sys, time
import numpy as np
from ibc.s_parameters import SParameters, SampleSetup, extract
rng = np.random.default_rng(int(sys.argv[1])); end = time.time() + float(sys.argv[2]); each = open(sys.argv[3], 'w') if len(sys.argv) > 3 else None; count = 0; C = 299792458.; seen = {}
while time.time() < end:
    guide = rng.random() < .5; f = np.linspace(8.2, 12.4, 201) if guide else np.linspace(2, 18, 401); kc = 2 * np.pi * 6.557e9 / C if guide else 0.; k0 = 2 * np.pi * f * 1e9 / C
    kind = rng.choice(['dielectric', 'magnetic, lossy', 'dispersive', 'below cutoff' if guide else 'thick, magnetic, lossy']); g = np.linspace(1, rng.uniform(.8, 1), len(f))
    e = complex(rng.uniform(1.5, 20), 0) if kind != 'below cutoff' else complex(rng.uniform(.05, .3), 0); e = e.real * g - 1j * e.real * rng.uniform(0, .5) * (kind != 'below cutoff'); m = np.ones(len(f), complex)
    if kind == 'dispersive':     # Debye in eps, and in half of them in mu
        e = rng.uniform(1.5, 6) + rng.uniform(1, 20) / (1 + 1j * f / rng.uniform(1, 40)); m = 1 + rng.uniform(.5, 5) * (rng.random() < .5) / (1 + 1j * f / rng.uniform(1, 20))
    if 'magnetic' in kind: m = rng.uniform(1, 3) * g - 1j * rng.uniform(0, 3) * g
    d = rng.uniform(1e-3, 1e-2) if 'thick' not in kind else rng.uniform(1.5e-2, 3e-2)
    b0 = np.sqrt(k0 ** 2 - kc ** 2); b = np.sqrt(e * m * k0 ** 2 - kc ** 2 + 0j); b = np.where(b.imag > 0, -b, b)
    # Wave matrix of the slab: E and H at both faces, impedance mu/b against 1/b0.
    c, s = np.cos(b * d), np.sin(b * d); z = (m / b) * b0; den = 2 * c + 1j * s * (z + 1 / z); s21, s11 = 2 / den, 1j * s * (z - 1 / z) / den
    if not np.isfinite(s21).all() or np.median(np.abs(s21)) < 10 ** (-50 / 20): continue
    noise = rng.choice([0., .002, .01]); n = lambda: noise * (rng.normal(size=len(f)) + 1j * rng.normal(size=len(f))) / 2 ** .5
    count += 1
    try: got = extract(SParameters(f, s11 + n(), s21 + n()), SampleSetup(d, cutoff_ghz=6.557 if guide else 0., s_error=max(noise, .001)))
    except ValueError as problem: seen.setdefault((kind, noise), []).append((None, str(problem)[:80])); continue
    right = np.median(np.abs(np.sqrt(got.eps * got.mu + 0j) ** 2 - e * m) / np.abs(e * m)) < .1; seen.setdefault((kind, noise), []).append((bool(right), any('wrong' in v or 'branch' in v for v in got.notes)))
    if each: print(count, kind, noise, int(right), got.branch, f'eps {e[0]:.3g} mu {m[0]:.3g} d {d * 1e3:.2f} mm {"guide" if guide else "coax"}', f'whole turns {np.median(b.real * d) / 2 / np.pi:.2f}, S21 {20 * np.log10(np.median(np.abs(s21))):.0f} dB', sep=';', file=each)
for key in sorted(seen):
    v = seen[key]; print(f'{key[0]:26s} noise {key[1]:<6g}: {len(v):4d} samples, right {sum(r is True for r, _ in v):4d}, wrong with a warning {sum(r is False and w for r, w in v):3d}, wrong without one {sum(r is False and not w for r, w in v):3d}, refused {sum(r is None for r, _ in v)}')
