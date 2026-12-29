"""How the loss of Include at the coarse looks depends on the width of the sweep (0.5 deg steps, finer steps in the last 10 deg)."""
import sys
import time; t0 = time.time()
src = open(__import__('pathlib').Path(__file__).with_name('isar_mask_base.py'), encoding='utf-8').read().split("f = np.arange(8, 12.0001, .04)")[0]
exec(src)
import warnings; warnings.simplefilter('ignore')
A, B = [(.3, .2, 0., .3)], [(-.35, -.3, 0., 1.)]
f = np.arange(9, 10.001, .05)
for span in (20, 40, 60, 90, 120):
    for fine in (None, .2, .1):
        if time.time() - t0 > 95: break
        az = np.arange(-span/2, span/2 + .01, .5); az = az if fine is None else np.unique(np.round(np.r_[az, np.arange(span/2 - 10, span/2 + .001, fine)], 6))
        d = grid(az, 0., f, field_canon(A + B, az, f))
        try: img, band = mask_image(d, aperture_mode='coherent')
        except SystemExit as e: print(span, fine, e); continue
        con = band['image_contract']; bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2]); x, y = bx @ A[0][:2], by @ A[0][:2]; v = [(x-.25, y-.25), (x+.25, y-.25), (x+.25, y+.25), (x-.25, y+.25)]
        G = np.asarray(finish_cut(img, v, include=True, name='c')[1].rcs)[:, 0, :, 0]/np.sqrt(4*np.pi); k = (az > -.42*span) & (az < span/2 - 11); s = slice(3, -3)
        c = np.linalg.lstsq(np.stack([field_canon(q, az, f)[k][:, s].ravel() for q in (A, B)], 1), G[k][:, s].ravel(), rcond=None)[0]
        e = np.linalg.norm((G - field_canon(A, az, f))[k][:, s])/np.linalg.norm(field_canon(A, az, f)[k][:, s])
        print(f'sweep of {span:3d} deg, 0.5 deg steps{"" if fine is None else f", {fine} deg in its last 10 deg"}: Include at the 0.5 deg looks {20*np.log10(abs(c[0])):+.1f} dB, error {20*np.log10(e):.1f} dB', flush=True)
