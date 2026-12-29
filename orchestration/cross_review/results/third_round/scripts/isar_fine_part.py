"""Mask Cut for sweeps with a small finer part around a flash: time, cells, refusal and level."""
import sys, time, json; from plot_kit import *
inside = (.10, .05, 0, .7); others = [(-.12, -.08, 0, 2.), (.0, .14, -5, 1.)]
def run(name, az, fr, mode='coherent', hx=.05):
    ds = grid(az, fr, field([inside, *others], az, fr))
    s = time.time()
    try:
        bands = image(ds, retain_complex=True, aperture_mode=mode)
        t1 = time.time()-s; s = time.time()
        src = masking.image_from_band(bands[0], dict(dataset=ds, pol_idx=0, unit_name='m'))
        c = np.deg2rad(bands[0]['image_contract'].get('look_center_degrees', 0.)) if not bands[0].get('composite') else 0.
        x, y = inside[0]*np.cos(c)-inside[1]*np.sin(c), inside[0]*np.sin(c)+inside[1]*np.cos(c)
        inc = masking.comparison_cuts(src, box(x, y, hx), name='c')[0][1]
        I = samples(inc); want = field([inside], np.asarray(inc.azimuths, float), fr)
        fit = json.loads(str(np.asarray(inc.extra['mask_cut_json']).item()))['native_fit']
        print(f'{name:66s} {len(bands)} image(s), area {np.round(bands[0]["supported_half_extent"], 3)}, include {rms_db(I)-rms_db(want):+.2f} dB, error {rms_db(I-want)-rms_db(want):.1f} dB, cells {fit["fit_shape"]}, image {t1:.1f} s, cut {time.time()-s:.1f} s', flush=True)
    except Exception as e:
        print(f'{name:66s} REFUSED after {time.time()-s:.1f} s: {e}', flush=True)
F = np.round(np.arange(8, 12.0001, .1), 9)
sel = sys.argv[3:]
cases = {
 '1': ('0-359 by 1, fine .1 within 2 deg of 90, composite', np.unique(np.round(np.r_[np.arange(0, 360, 1.), np.arange(88, 92.001, .1)], 6)), F, 'composite'),
 '2': ('0-359 by 1, fine .1 within 2 deg of 90, coherent', np.unique(np.round(np.r_[np.arange(0, 360, 1.), np.arange(88, 92.001, .1)], 6)), F, 'coherent'),
 '3': ('0-359 by 1, fine .05 within 2 deg of 90, composite', np.unique(np.round(np.r_[np.arange(0, 360, 1.), np.arange(88, 92.001, .05)], 6)), F, 'composite'),
 '4': ('-30..30 by .5, fine .05 within 1 deg of 0, composite', np.unique(np.round(np.r_[np.arange(-30, 30.01, .5), np.arange(-1, 1.001, .05)], 6)), F, 'composite'),
 '5': ('-30..30 by .5 even, composite', np.arange(-30, 30.01, .5), F, 'composite'),
 '6': ('0-359 by 1 even, composite', np.arange(0, 360, 1.), F, 'composite'),
 '7': ('0-359 by 1, fine .25 within 2 deg of 90, composite', np.unique(np.round(np.r_[np.arange(0, 360, 1.), np.arange(88, 92.001, .25)], 6)), F, 'composite'),
}
for k in (sel or cases): run(k+': '+cases[k][0], *cases[k][1:])
