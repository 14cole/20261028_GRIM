"""Mask Cut on a file with rounded positions; image and second cut of the cut file. argv: step dec fstep fdec"""
import sys, numpy as np
from kit import *
from GRIM_Backend.isar.masking import image_from_band, _cut_results
from GRIM_Backend.plotting.modes.isar_mode import form_isar
st, dec, fst, fdec = [float(v) for v in sys.argv[1:5]]
n = int(round(10/st)); taz = st*(np.arange(n + 1) - n//2); az = np.round(taz, int(dec)); tf = 9 + fst*np.arange(int(round(2/fst)) + 1); f = np.round(tf, int(fdec))
pts = [(-.5, .3, 0.), (.6, -.2, 0.)]; F = field(pts, taz, tf); F1 = field(pts[:1], taz, tf); F2 = field(pts[1:], taz, tf)
box = [(-.8, .0), (-.2, .0), (-.2, .6), (-.8, .6)]
def band_of(d):
    bands, _ = form_isar(d, aperture_mode='coherent', retain_complex=True); return bands[0]
def cut(d, name):
    b = band_of(d); img = image_from_band(b, dict(dataset=d, pol_idx=0, elevation_deg=0.0, window_name='Hanning', unit_name='m', freq_hz=np.asarray(d.frequencies, float)*1e9)); return b, _cut_results(img, box, name=name)
def field_of(g): return np.asarray(g.rcs)[:, 0, :, 0]
def rel(a, b): return 20*np.log10(np.sqrt(np.mean(abs(a - b)**2)/np.mean(abs(b)**2)))
for label, A, G in (('exact', taz, tf), ('stored', az, f)):
    d = grid(A, 0., G, F); b, res = cut(d, 'cut'); inc, exc = [g for _, g in res]
    fi, fe = field_of(inc), field_of(exc)
    same = np.array_equal(np.asarray(inc.azimuths), np.asarray(d.azimuths)) and np.array_equal(np.asarray(inc.frequencies), np.asarray(d.frequencies))
    print('%-7s axes kept %s; part 1 vs truth %.1f dB, part 2 vs truth %.1f dB, sum vs file %.1f dB' % (label, same, rel(fi, F1), rel(fe, F2), rel(fi + fe, F)))
    bi = band_of(inc); print('        image of the cut file: target %.2f dB (first image %.2f), other target %.2f dB, elsewhere %.2f dB' % (level(bi, *pts[0][:2], .06)[0], level(b, *pts[0][:2], .06)[0], level(bi, *pts[1][:2], .06)[0], highest_elsewhere(bi, [p[:2] for p in pts], .25, .25)[0]))
    b2, res2 = cut(inc, 'again'); f2 = field_of(res2[0][1]); print('        cut again vs first cut %.1f dB, vs truth %.1f dB' % (rel(f2, fi), rel(f2, F1)))
