"""Smallest example of a Mask Cut that is refused or slow: two sweeps that meet at 20.000 and 20.00x deg.
argv: gap, frequency step (GHz), step (deg)"""
import sys, time
from plot_kit import *
gap, df, step = (float(x) for x in (sys.argv[3:]+['.001', '.05', '.5'][len(sys.argv)-3:]))
f = np.round(np.arange(8, 12.0001, df), 9); A = np.arange(0, 20.001, step); az = np.r_[A, np.round(A+20+gap, 6)]
c = np.deg2rad(20.+gap/2); t = lambda q: (q[0]*np.cos(c)+q[1]*np.sin(c), -q[0]*np.sin(c)+q[1]*np.cos(c), q[2], q[3])
inside = (.15, .1, 0, .7); others = [(-.2, -.15, 0, 2.), (.0, .25, -5, 1.), (-.25, .2, 3, .4)]
ds = grid(az, f, field([t(q) for q in [inside, *others]], az, f)); s = time.time()
try:
    bands, src, inc, exc = cut(ds, box(.15, .1, .1, .1))
    want = field([t(inside)], az, f)
    print(f'gap {gap}, {len(az)} looks x {len(f)} frequencies: cut {time.time()-s:.1f} s, include {rms_db(samples(inc))-rms_db(want):+.2f} dB')
except Exception as e: print(f'gap {gap}, {len(az)} looks x {len(f)} frequencies: {time.time()-s:.1f} s, {type(e).__name__}: {str(e)[:330]}')
