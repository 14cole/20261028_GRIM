"""Compare cut datasets (complex fields) with known point components."""
from setup_grid import np, db, grid, form, point, peak
from GRIM_Backend.isar.masking import image_from_band, comparison_cuts, support_note
from GRIM_Backend.isar.mask_geometry import save_mask, load_mask
import tempfile
from pathlib import Path

a = np.linspace(-5, 5, 81)
f = np.linspace(9e9, 11e9, 201)
box = np.array([[-1,-1],[1,-1],[1,1],[-1,1]], float)


def run(d, b, poly):
    s = image_from_band(b, dict(dataset=d, pol_idx=0))
    cuts = comparison_cuts(s, poly, name='test')
    inc, exc = [radar.rcs[:,0,:,0] for _, radar in cuts]
    raw = s.inverse['native_samples']
    print('note', support_note(s, poly) or 'none', 'shape', b['magnitude'].shape,
          'fit', cuts[0][0].inverse['native_fit']['relative_complex_residual'],
          'max sum error', np.nanmax(abs(inc+exc-raw)), 'holes', np.isnan(inc).sum())
    return inc, exc


def level(z):
    return round(float(db(np.sqrt(np.nanmean(abs(z)**2)))), 5)


def crop():
    d = grid(a, f, point(a, f, 1.5, .3))
    for mode in ('coherent', 'composite'):
        for h in (2, .4):
            b = form(d, mode, half=(h,h), composite_side=128)
            inc, exc = run(d, b, box*.42)
            print(mode, h, 'include exclude dB', level(inc), level(exc))


def leakage():
    p = point(a, f, .025, .03)
    q = point(a, f, .95, .63)
    for ratio in (0, 1, 10, 100):
        z = p+ratio*q
        z[2,3] = np.nan
        d = grid(a, f, z)
        b = form(d, half=(2,2))
        inc, exc = run(d, b, box*.36)
        inside = np.s_[8:-8,20:-20]
        print('outside amplitude', ratio, 'RMS in,out,error dB', level(inc), level(exc), level(inc-p),
              'inner 80% each axis: inc RMS, percentiles dB', level(inc[inside]),
              np.percentile(db(inc[inside]), [0,5,50,95,100]), 'inc matched dB',
              db(np.nanmean(inc/p)))


def saved():
    d = grid(a, f, point(a, f, .95, .63))
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp)/'mask.csv'
        for flip in (False, True):
            b = form(d, half=(2,2), flip_x=flip)
            s = image_from_band(b, dict(dataset=d, pol_idx=0))
            if not flip:
                save_mask(file, s, box*.36+[.95,.63])
            poly, _ = load_mask(file, s)
            inc, exc = run(d,b,poly)
            print('flip X', flip, 'peak', peak(b), 'loaded center', poly.mean(0),
                  'include exclude dB', level(inc), level(exc))


if __name__ == '__main__':
    crop()
    saved()
    leakage()
