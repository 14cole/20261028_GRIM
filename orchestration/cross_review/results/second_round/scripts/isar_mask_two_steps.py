"""Mask Cut on sweeps with a finer part. Both targets (0 dBsm) lie inside what the COARSE steps support.
For each cut: level of the masked target in Include, what is left of it in Exclude, level of the other one in Exclude; coarse and fine looks apart."""
import sys
src = open(__import__('pathlib').Path(__file__).with_name('isar_mask_base.py'), encoding='utf-8').read().split("f = np.arange(8, 12.0001, .04)")[0]
exec(src)
import warnings; warnings.simplefilter('ignore')
from GRIM_Backend.isar.masking import support_note
A, B = [(.5, .3, 0., .3)], [(-.2, -.4, 0., 1.)]
def run(name, az, f, hole=None, **opt):
    S = field_canon(A + B, az, f)
    if hole is not None: S[hole] = np.nan
    d = grid(az, 0., f, S)
    try: img, band = mask_image(d, **opt)
    except Exception as e: print(f'{name}: {e}'); return
    con = band['image_contract']; bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2])
    x, y = bx @ A[0][:2], by @ A[0][:2]; v = [(x-.35, y-.35), (x+.35, y-.35), (x+.35, y+.35), (x-.35, y+.35)]
    inc, exc = (finish_cut(img, v, include=q, name='c')[1] for q in (True, False)); az2 = np.asarray(inc.azimuths)
    a, b = field_canon(A, az2, f), field_canon(B, az2, f); I, E = (np.asarray(q.rcs)[:, 0, :, 0]/np.sqrt(4*np.pi) for q in (inc, exc)); out = []
    step = np.maximum(np.r_[0, np.diff(az2)], np.r_[np.diff(az2), 0]); fin = np.isfinite(I)
    kinds = (('coarse', ~fin.all(axis=1)), ('fine', fin.all(axis=1))) if hole is not None else (('coarse', step > .9*step.max()), ('fine', step <= .9*step.max()))
    for tag, k in kinds:
        k = k & (abs(az2 - az2.mean()) < .85*np.ptp(az2)/2)
        if not k.any(): continue
        ok = fin[k]; ok[:, :5] = ok[:, -5:] = False; u, w = a[k][ok], b[k][ok]
        M = np.stack([u, w], 1); ci, _, _, _ = np.linalg.lstsq(M, I[k][ok], rcond=None); ce, _, _, _ = np.linalg.lstsq(M, E[k][ok], rcond=None); L = lambda c: f'{20*np.log10(abs(c) + 1e-9):+.1f}'
        out.append(f'{tag} looks: Include {L(ci[0])} dB, left in Exclude {L(ce[0])} dB, the other target in Exclude {L(ce[1])} dB')
    print(f'{name:40s} supported ±{band["supported_half_extent"][0]:.2f} by ±{band["supported_half_extent"][1]:.2f} | {" || ".join(out)} | message: {str(support_note(img, v))[:120]!r}', flush=True)
f = np.arange(9, 10.001, .04); C_ = np.arange(-20, 20.01, .5); U = lambda *q: np.unique(np.round(np.r_[q], 6))
for m in ({}, dict(recon='accurate')):
    print(m or 'Recommended')
    run('0.5 deg', C_, f, **m)
    for st in (.25, .2, .1): run(f'0.5 deg with {st} deg in 10..20', U(*C_, *np.arange(10, 20.01, st)), f, **m)
    run('0.5 deg with 0.1 deg in -2..2', U(*C_, *np.arange(-2, 2.01, .1)), f, **m)
f2 = np.arange(9, 10.001, .02); az = np.arange(-20, 20.01, .25); hole = np.zeros((len(az), len(f2)), bool); hole[np.ix_(abs(az) > 5, np.arange(1, len(f2), 2))] = True
run('40 MHz with 20 MHz in -5..5 deg', az, f2, hole)
run('two passes, 0.1 deg apart, 0.5 deg steps', U(*C_, *(C_ + .2)), f)
