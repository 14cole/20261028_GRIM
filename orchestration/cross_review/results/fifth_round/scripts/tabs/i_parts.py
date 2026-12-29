"""Finer nose part joined with coarser sides, azimuths stored with DEC decimals: PFA and backprojection. argv: fine coarse nose edge dec"""
import sys, numpy as np
from kit import *
fine, coarse, nose, edge, dec = [float(v) for v in sys.argv[1:6]]; dec = int(dec)
side = np.arange(nose + coarse, edge + 1e-9, coarse); mid = fine*np.arange(-round(nose/fine), round(nose/fine) + 1)
taz = np.r_[-side[::-1], mid, side]; az = np.round(taz, dec); f = np.round(9 + .02*np.arange(101), 9)
pts = [(0.0, 0.0, 0.), (0.12, 0.0, 0.)]        # two equal targets 12 cm apart; the whole sweep resolves about 3-5 cm
F = field(pts, taz, f)
print('looks', len(az), 'stored steps', np.unique(np.round(np.diff(az), 6), return_counts=True))
for recon in ('accurate', 'fast', 'auto'):
    for label, A in (('exact', taz), ('stored', az)):
        b = image(grid(A, 0., f, F), reconstruction=recon, aperture_mode='coherent')[0]
        X, Y = np.asarray(b['x_range']), np.asarray(b['y_range']); m = np.asarray(b['magnitude']); j = abs(Y).argmin(); cut = 20*np.log10(np.maximum(m[:, max(0, j-3):j+4].max(axis=1), 1e-9)); k = abs(X) < .4
        # width of the target at x=0 to the left, at -6 dB; dip between the targets
        left = X[k & (X <= 0) & (cut > -6)].min(); dip = cut[(X > .02) & (X < .10)].min(); 
        s = b.get('sampling') or {}
        print('%-9s %-7s levels %6.2f %6.2f dB, dip between %7.2f dB, -6 dB edge at %.3f m, resolution said %s, gaps %s fraction %s' % (recon, label, level(b, 0, 0, .03)[0], level(b, .12, 0, .03)[0], dip, left, b.get('cross_resolution', s.get('cross_resolution')), b.get('az_gap_count'), b.get('az_gap_fraction')))
    if recon == 'accurate': print('   keys', [k for k in b if 'gap' in k or 'cover' in k or 'resol' in k or 'sampl' in k][:12])
