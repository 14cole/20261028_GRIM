"""Even sweeps whose file holds rounded coordinates. Data at the true coordinates. Image and Mask Cut against the exact sum."""
import sys
from plot_kit import *
from decimal import Decimal, ROUND_HALF_UP
def half_up(v, d): return np.array([float(Decimal(repr(round(float(x), 10))).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)) for x in v])
az = np.arange(-10, 10.01, .5); fr = np.round(np.arange(8, 12.0001, .1), 9)
def go(title, at, a, ft, f, far, near_db=-10., mode='coherent'):
    near = (0., 0., near_db, 0.); V = field([far, near], at, ft); ds = grid(a, f, V)
    bands = image(ds, retain_complex=True, aperture_mode=mode); b = bands[0]; out = []
    src = masking.image_from_band(b, dict(dataset=ds, pol_idx=0, unit_name='m'))
    for name, q, v in (('strong', far, box(far[0], far[1], .12, .12)), ('weak', near, box(0, 0, .12, .12))):
        try:
            res = masking.comparison_cuts(src, v, name='c'); I = samples(res[0][1]); X = samples(res[1][1])
            out.append(f'{name} Include {rms_db(I)-rms_db(field([q], at, ft)):+.2f} dB, note {masking.support_note(src, v)[:60]!r}')
        except Exception as e: out.append(f'{name}: {type(e).__name__} {str(e)[:70]}')
    print(f"{title:46s} area ±{b['supported_half_extent'][0]:.2f} x ±{b['supported_half_extent'][1]:.2f} m, image at strong {level_at(b, far[0], far[1], .03)[0]-far[2]:+.2f} dB, at weak {level_at(b, 0, 0, .03)[0]-near_db:+.2f} dB | " + ' | '.join(out))
t = 8 + np.arange(121)/30.
go('33.3 MHz exact', az, az, t, t, (.2, 1.2, 0, .5)); go('33.3 MHz, GHz with 2 decimals', az, az, t, np.round(t, 2), (.2, 1.2, 0, .5))
go('33.3 MHz, GHz with 2 decimals, far at 1.45', az, az, t, np.round(t, 2), (.0, 1.45, 0, .5))
t = 8 + np.arange(161)/40.
go('25 MHz, GHz with 2 decimals (half up)', az, az, t, half_up(t, 2), (.1, 2.5, 0, .5))
t = np.arange(-30, 31)/3.
go('1/3 deg exact', t, t, fr, fr, (.6, .3, 0, .5)); go('1/3 deg, one decimal', t, np.round(t, 1), fr, fr, (.6, .3, 0, .5)); go('1/3 deg, one decimal, far at .7', t, np.round(t, 1), fr, fr, (.7, .0, 0, .5))
t = np.arange(-40, 41)/4.
go('1/4 deg, one decimal (half up)', t, half_up(t, 1), fr, fr, (1.2, .2, 0, .5))
