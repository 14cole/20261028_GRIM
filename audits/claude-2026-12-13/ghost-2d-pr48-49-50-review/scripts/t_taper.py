"""Pre-existing sheet-only path (main): tapered card alone vs FEM with exact Z(x)."""
import sys, numpy as np
from fem import Scene; from scene import fem_sheets; from gh import run
MAIN = sys.argv[1]; ANG = [7., 46., 84., 171., 217.]
sheets = [(-.045, .055, (30-10j, 600+100j))]
ref = {te: Scene(1e9, te=te, h=.005, L=20 if te else 12, bodies=[], sheets=fem_sheets(sheets), ys=0.).amplitudes(ANG) for te in (True, False)}
for deg, ns in ((1, (32, 64, 128, 256)), (2, (32, 64)), (3, (32,))):
    for n in ns:
        text = 'Title: t\nSegment: card 1\nproperties: 1 %d 10 0 0\n-0.045 0 0.055 0\n\nIBCS_Resistances:\n10 linear 30 -10 600 100\n\nDielectrics:\n' % n
        r = run(MAIN, text, 1., ANG, degree=deg)
        print('main sheet-only taper P%d panels %-3d TE/VV %.2e  TM/HH %.2e' % (deg, n, np.max(abs(r['VV'][0]-ref[True]))/np.max(abs(ref[True])), np.max(abs(r['HH'][0]-ref[False]))/np.max(abs(ref[False]))), flush=True)
