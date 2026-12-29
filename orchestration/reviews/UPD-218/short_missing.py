"""An exact, short sweep with two looks missing: does GRIM take it for a rounded one, and what does that do to the picture and to Exclude?

usage: PYTHON=… orchestration/cross_review/results/fourth_round/scripts/run.sh CHECKOUT ../../../../reviews/UPD-218/short_missing.py
"""
import itertools
from ghost import *
fr = np.round(np.arange(9.5, 10.5001, .02), 9)
def picture(keep, step, share):
    at = step*np.asarray(keep, float); at -= np.round((at[0]+at[-1])/2, 9); at = np.round(at, 9); half = C0/(4*10.5e9*np.radians(step)); x = share*half
    F = field_canon([(x, 0., 0., 0.)], at, fr); img, band = mask_image(grid(at, 0., fr, F), aperture_mode='coherent')
    X, Y = np.asarray(band['x_range']), np.asarray(band['y_range']); m = np.array(band['magnitude'], float); sx, sy = band['supported_half_extent']
    XX, YY = np.meshgrid(X, Y, indexing='ij'); here = m[(np.abs(XX-x) < .1) & (np.abs(YY) < .1)]
    if not here.size: return f'shown ±{sx:.2f} m, the target at {x:+.2f} m lies outside of the picture'
    level = 20*np.log10(max(here.max(), 1e-9))
    m[(np.abs(XX-x) < 2.5*C0/(2*10e9*np.radians(np.ptp(at)))) | (np.abs(XX) > sx) | (np.abs(YY) > .1)] = 0.; i, j = np.unravel_index(np.argmax(m), m.shape)
    h = 1.2*C0/(2*10e9*np.radians(np.ptp(at))); E = np.asarray(finish_cut(img, [(x-h, -.3), (x+h, -.3), (x+h, .3), (x-h, .3)], include=False, name='e')[1].rcs)[:, 0, :, 0]/np.sqrt(4*np.pi)
    s = (slice(len(at)//6, -(len(at)//6)), slice(len(fr)//6, -(len(fr)//6)))
    return f'shown ±{sx:.2f} m, target {level:+.1f} dB, next {20*np.log10(max(m[i, j], 1e-9)):6.1f} dB at {X[i]:+.2f}, Exclude leaves {20*np.log10(np.linalg.norm(E[s])/np.linalg.norm(F[s])):6.1f} dB'
for step, looks, gone in ((.5, 24, (4, 11)), (.5, 24, (6, 15)), (.5, 29, (3, 13)), (.5, 41, (9, 28))):
    keep = np.delete(np.arange(looks), gone)
    for share in (.3, .7): print(f'{step:g} deg, {looks} looks without {gone}, target at {share:g} of the half: {picture(keep, step, share)}', flush=True)
