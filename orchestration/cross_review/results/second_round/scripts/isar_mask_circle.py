"""A more ordinary file: full circle in 1 deg steps, 0.2 deg steps around both broadsides (80..100, 260..280); 2.5..3.5 GHz. Three targets of a 2 m body, all inside the 1 deg limit."""
import sys
src = open(__import__('pathlib').Path(__file__).with_name('isar_mask_base.py'), encoding='utf-8').read().split("f = np.arange(8, 12.0001, .04)")[0]
exec(src)
import warnings; warnings.simplefilter('ignore')
from GRIM_Backend.isar.masking import support_note
T = [(.7, 0., 0., .3), (-.6, .3, 0., 1.), (-.5, -.4, -5., 2.)]
f = np.arange(2.5, 3.501, .05); print('1 deg supports', round(C0/(4*3.5e9*np.radians(1.)), 2), 'm; 0.2 deg', round(C0/(4*3.5e9*np.radians(.2)), 2), 'm; 50 MHz', round(C0/(4*50e6), 2), 'm')
for name, az in (('1 deg', np.arange(0, 360, 1.)), ('1 deg and 0.2 deg at broadside', np.unique(np.round(np.r_[np.arange(0, 360, 1.), np.arange(80, 100.01, .2), np.arange(260, 280.01, .2)], 6)))):
    d = grid(az, 0., f, field_canon(T, az, f)); img, band = mask_image(d); con = band['image_contract']
    bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2]); x, y = bx @ T[0][:2], by @ T[0][:2]; v = [(x-.2, y-.2), (x+.2, y-.2), (x+.2, y+.2), (x-.2, y+.2)]
    for inc in (True, False):
        ds = finish_cut(img, v, include=inc, name='c')[1]; G = np.asarray(ds.rcs)[:, 0, :, 0]/np.sqrt(4*np.pi); a2 = np.asarray(ds.azimuths); parts = [field_canon([t], a2, f) for t in T]; s = slice(3, -3); out = []
        for tag, k in (('noses 330..30', (a2 % 360 >= 330) | (a2 % 360 <= 30)), ('60..78', (a2 >= 60) & (a2 <= 78)), ('broadside 82..98', (a2 >= 82) & (a2 <= 98))):
            c = np.linalg.lstsq(np.stack([q[k][:, s].ravel() for q in parts], 1), G[k][:, s].ravel(), rcond=None)[0]; out.append(f'{tag}: {20*np.log10(abs(c[0])):+.1f} dB (others {20*np.log10(abs(c[1])+1e-9):+.1f}, {20*np.log10(abs(c[2])+1e-9):+.1f})')
        print(f'{name:32s} {"Include" if inc else "Exclude"} of the target at (0.7, 0): {"; ".join(out)} | message {str(support_note(img, v))[:90]!r}', flush=True)
