"""Thin dielectric strips (TYPE 1, N = 0): error of VV and HH against the real slab (TYPE 3 rectangle) when the end panels may not get shorter than a part of the thickness.
ghost_strip_panels.py x WIDTH_M THICKNESS_M EPS START STOP STEP LIMITS...   (a limit of 0: as GHOST is; -1: no grading; otherwise times the thickness)"""
import sys, time
from ghost_kit import *
from ghost_backend.twod import geometry as g
W, T, eps = float(sys.argv[2]), float(sys.argv[3]), complex(sys.argv[4]); fs = np.arange(float(sys.argv[5]), float(sys.argv[6]) + 1e-9, float(sys.argv[7])); limits = [float(v) for v in sys.argv[8:]]
ang = [0., 15., 30., 45., 60., 75., 90.]; die = f'1 {eps.real:g} {eps.imag:g} 1 0'
strip = snapshot([('1 0 10 0 0', np.array([[-W / 2, 0], [W / 2, 0]]), False)], f'10 thin_dielectric {T:g} 1', die)
slab = snapshot([('3 -40 0 1 0', np.array([[-W / 2, -T / 2], [-W / 2, T / 2], [W / 2, T / 2], [W / 2, -T / 2]]), True)], '', die)
base = g.SHARP_GRADING_MIN_PANEL_M; began = time.time(); out = {v: [] for v in limits}
for f in fs:
    ref = mono(slab, float(f), ang, 'dense', 2)
    for v in limits:
        g.SHARP_GRADING_MIN_PANEL_M = v * T if v > 0 else base
        try: r = mono(strip, float(f), ang, mesh_grading=v >= 0)
        except Exception as exc: out[v].append((9., 9., 99., f)); print('refused', v, f, str(exc)[:80]); continue
        off = [np.abs(r[p] - ref[p]).max() / np.abs(ref[p]).max() for p in ('VV', 'HH')]
        out[v].append((*off, np.abs(width_db(r['VV'], f) - width_db(ref['VV'], f)).max(), f))
    if time.time() - began > 85: print('time at', f); break
g.SHARP_GRADING_MIN_PANEL_M = base
print(f'{1e3*W:g} mm wide, {1e3*T:g} mm thick, eps {eps}, {len(out[limits[0]])} frequencies {fs[0]:g} to {f:g} GHz, {time.time()-began:.0f} s')
for v in limits:
    a = np.array(out[v]); name = 'as GHOST is' if v == 0 else 'no grading' if v < 0 else f'end panels at least {v:g} thicknesses'
    print(f'   {name:38s} VV worst {100*a[:,0].max():6.2f} % of the peak at {a[a[:,0].argmax(),3]:.3f} GHz, median {100*np.median(a[:,0]):.2f} % | HH worst {100*a[:,1].max():.2f} %, median {100*np.median(a[:,1]):.2f} % | VV largest {a[:,2].max():.1f} dB, looks frequencies over 3 dB: {int((a[:,2]>3).sum())}')
