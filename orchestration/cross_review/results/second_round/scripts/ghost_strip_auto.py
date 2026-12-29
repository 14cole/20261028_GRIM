"""The checked default (Automatic) on thin strips, frequency by frequency, as GHOST is and with end panels at least LIMIT thicknesses long.   ghost_strip_auto.py x WIDTH_M THICKNESS_M EPS START STOP STEP LIMIT..."""
import sys, time
from ghost_kit import *
from ghost_backend.twod import geometry as g
W, T, eps = float(sys.argv[2]), float(sys.argv[3]), complex(sys.argv[4]); fs = np.arange(float(sys.argv[5]), float(sys.argv[6]) + 1e-9, float(sys.argv[7]))
ang = [0., 30., 60., 90.]; die = f'1 {eps.real:g} {eps.imag:g} 1 0'
strip = snapshot([('1 0 10 0 0', np.array([[-W / 2, 0], [W / 2, 0]]), False)], f'10 thin_dielectric {T:g} 1', die)
slab = snapshot([('3 -40 0 1 0', np.array([[-W / 2, -T / 2], [-W / 2, T / 2], [W / 2, T / 2], [W / 2, -T / 2]]), True)], '', die)
base = g.SHARP_GRADING_MIN_PANEL_M; began = time.time()
for v in map(float, sys.argv[8:]):
    g.SHARP_GRADING_MIN_PANEL_M = v * T if v > 0 else base; gone, off = [], []
    for f in fs:
        try: r = auto(strip, float(f), ang)
        except Exception as exc: gone.append((round(float(f), 3), str(exc)[:60])); continue
        ref = mono(slab, float(f), ang, 'dense', 2); off.append(100 * np.abs(r['VV'] - ref['VV']).max() / np.abs(ref['VV']).max())
    print(f'limit {v:g}: solved {len(off)} of {len(fs)}, worst VV {max(off or [0]):.2f} % of the peak, refused {gone[:6]}, {time.time()-began:.0f} s', flush=True)
