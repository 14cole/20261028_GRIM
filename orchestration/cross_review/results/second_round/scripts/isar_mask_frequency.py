import sys
src = open(__import__('pathlib').Path(__file__).with_name('isar_mask_two_steps.py'), encoding='utf-8').read().split("f = np.arange(9, 10.001, .04); C_")[0]
exec(src)
az = np.arange(-15, 15.01, .5)
def runf(name, f):
    S = field_canon(A + B, az, f); d = grid(az, 0., f, S); img, band = mask_image(d); con = band['image_contract']
    bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2]); x, y = bx @ A[0][:2], by @ A[0][:2]; v = [(x-.3, y-.3), (x+.3, y-.3), (x+.3, y+.3), (x-.3, y+.3)]
    inc = finish_cut(img, v, include=True, name='c')[1]; I = np.asarray(inc.rcs)[:, 0, :, 0]/np.sqrt(4*np.pi); a, b = field_canon(A, inc.azimuths, f), field_canon(B, inc.azimuths, f); st = np.maximum(np.r_[0, np.diff(f)], np.r_[np.diff(f), 0]); out = []
    for tag, k in (('coarse', st > .9*st.max()), ('fine', st <= .9*st.max())):
        k = k & (f > f[0] + .1*np.ptp(f)) & (f < f[-1] - .1*np.ptp(f))
        if k.any(): c = np.linalg.lstsq(np.stack([a[8:-8][:, k].ravel(), b[8:-8][:, k].ravel()], 1), I[8:-8][:, k].ravel(), rcond=None)[0]; out.append(f'{tag} frequencies {20*np.log10(abs(c[0])):+.1f} dB')
    print(f'{name:44s} supported ±{band["supported_half_extent"][1]:.2f} m along; Include: {", ".join(out)} | {str(support_note(img, v))[:60]!r}')
runf('8..10 GHz, 50 MHz', np.arange(8, 10.001, .05))
runf('8..10 GHz, 50 MHz, 10 MHz in 8..8.5', np.unique(np.round(np.r_[np.arange(8, 10.001, .05), np.arange(8, 8.501, .01)], 6)))
