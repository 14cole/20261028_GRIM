"""rounded_ways.py: every way of forming an ISAR image, from exact positions and from the same samples with rounded ones.

Two targets of 0 and -6 dBsm. For each way: their levels, and the strongest return elsewhere within the shown area, in dB.
Start with the fourth round's run.sh: run.sh CHECKOUT ../../../../reviews/UPD-218/rounded_ways.py [sector|seam|circle ...]
"""
import sys
wanted = sys.argv[1:] or ['sector', 'seam', 'circle']
from ghost import *
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.isar import support
sys.excepthook = sys.__excepthook__
A, B = (.3, 1.3, 0., .3), (-.25, -.9, -6., 1.)       # in the vehicle's coordinates, m; false targets of rounded steps lie within the shown area


def levels(data, **how):
    out = []
    for band in form_isar(data, retain_complex=False, **how)[0]:
        con = band['image_contract']; bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2])
        X, Y = np.asarray(band['x_range']), np.asarray(band['y_range']); m = np.array(band['magnitude'], float); XX, YY = np.meshgrid(X, Y, indexing='ij')
        area = band.get('supported_area')
        inside = support.is_supported(X, Y, area['limits'], area['sector_degrees']) if area else np.ones(m.shape, bool)
        sx, sy = band['supported_half_extent']; inside = np.broadcast_to(inside, m.shape) & (np.abs(XX) <= sx) & (np.abs(YY) <= sy)
        places = [(bx @ t[:2], by @ t[:2]) for t in (A, B)]; at = [peak(band, *where, .12)[0] for where in places]
        m[~inside | ~np.isfinite(m)] = 0.
        for x, y in places: m[(np.abs(XX - x) < .35) & (np.abs(YY - y) < .35)] = 0.
        out.append((sx, sy, *at, 20*np.log10(max(m.max(), 1e-9))))
    return np.array(out)


def rounded(values, digits): return half_up(values, digits)


def case(name, az_true, az, f_true, f, ways):
    F = field_vehicle([A, B], az_true, f_true); exact, stored = grid(np.round(az_true % 360 if name.startswith('seam') else az_true, 9), 0., np.round(f_true, 9), F, extra=VEH), grid(az, 0., f, F, extra=VEH)
    for way, how in ways:
        one, two = levels(exact, **how), levels(stored, **how); same = one.shape == two.shape
        far = np.abs(one[:, :4] - two[:, :4]).max(0) if same else np.full(4, np.nan)
        for tag, r in (('exact', one), ('rounded', two)):
            i = int(np.argmax(r[:, 4])); print(f'{name:24s} {way:22s} {tag:8s} {len(r):3d} image(s), area ±{r[i, 0]:.3f} x ±{r[i, 1]:.3f} m, targets {r[i, 2]:+6.2f} {r[i, 3]:+6.2f}, elsewhere {r[i, 4]:6.1f} dB', flush=True)
        good = same and far[0] <= .02*one[:, 0].max() and far[1] <= .02*one[:, 1].max() and far[2:].max() <= .5 and two[:, 4].max() <= max(one[:, 4].max() + 3., -30.)
        print('    ' + ('right' if good else f'=== DIFFERENT: {np.round(far, 3)}'), flush=True)


f_true = 8 + .025*np.arange(121); f = rounded(f_true, 2)
grid_az = np.arange(-6, 6.001, .15)
WAYS = [('Recommended', {}), ('Fast PFA', dict(reconstruction='fast')), ('Accurate PFA', dict(reconstruction='accurate')), ('Backprojection', dict(reconstruction='backprojection')),
        ('Interp Az', dict(azimuth_target_degrees=grid_az)), ('Composite', dict(aperture_mode='composite')), ('Hanning off', dict(window='Rectangular'))]
if 'sector' in wanted:
    a = .15*np.arange(-40, 41); case('sector, both rounded', a, rounded(a, 1), f_true, f, WAYS)
if 'seam' in wanted:
    a = np.sort((.15*np.arange(-40, 41)) % 360); order = np.argsort(a); case('seam 354 to 6', a, rounded(a, 1), f_true, f, [w for w in WAYS if w[0] != 'Interp Az'])
if 'circle' in wanted:
    a = np.arange(1081)/3; case('circle of 1/3 deg', a, np.round(a, 1), f_true[:41], f[:41], [WAYS[0], WAYS[5]])
