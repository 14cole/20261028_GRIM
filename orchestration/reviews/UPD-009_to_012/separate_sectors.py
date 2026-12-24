"""Composite of one point (0 dB) with several selected sectors, some of them with little data. Each sector forms an image of
its own. Prints the level at the point and the highest one more than 0.45 m away from it."""
import os, sys, numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar
C = 299792458.
f = np.linspace(9e9, 11e9, 26)
def grid(az, missing, pt=(.15, -.1)):
    v = np.exp(-4j*np.pi*f/C*(pt[0]*np.sin(np.radians(az))+pt[1]*np.cos(np.radians(az)))[:, None])
    v[missing] = np.nan
    return RcsGrid(az, [0.], f/1e9, ['VV'], rcs=v[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
def show(name, az, chosen, missing, pt=(.15, -.1)):
    g = grid(az, missing)
    try:
        bands = form_isar(g, azimuth_indices=np.flatnonzero(chosen).tolist(), window='Hanning', reconstruction='fast')[0]
    except Exception as e:
        return print(f'{name}: {type(e).__name__}: {str(e)[:150]}')
    far = near = -999.
    for b in bands:
        m = 20*np.log10(np.maximum(np.nan_to_num(b['magnitude']), 1e-9)); d = np.hypot(b['x_range'][:, None]-pt[0], b['y_range'][None]-pt[1])
        far = max(far, m[d > .45].max()); near = max(near, m[d < .1].max())
    spans = [round(x['span_degrees'], 2) for q in bands for x in q.get('composite_sublooks', [])] or [0.]
    print(f"{name}: {len(bands)} image(s), at the point {near:.2f} dB, away {far:.1f} dB, looks {min(spans)}..{max(spans)} deg, {(bands[0].get('isar_metadata_notes') or [''])[0][:190]}")
az = np.arange(-90, 90.25, .5)
two = ((az >= -60) & (az <= -30)) | ((az >= 0) & (az <= 60))
show('all data', az, two, np.zeros(len(az), bool))
show('first sector empty', az, two, az < -20)
show('first sector has one azimuth', az, two, (az < -20) & (az != -40))
show('first sector has two azimuths', az, two, (az < -20) & (az != -40) & (az != -40.5))
show('first sector has three azimuths', az, two, (az < -20) & (np.abs(az + 40) > .6))
show('first sector has 2 degrees', az, two, (az < -20) & (np.abs(az + 40) > 1.1))
show('first sector has two stretches of 2 degrees', az, two, (az < -20) & (np.abs(az + 40) > 1.1) & (np.abs(az + 50) > 1.1))
show('single azimuth between gaps in the second', az, two, ((az > 20) & (az < 25)) | ((az > 25) & (az < 30)))
show('one sector only, one azimuth', az, (az >= -60) & (az <= -30), (az < -20) & (az != -40))
show('one narrow sector, 3 degrees', az, (az >= -3) & (az <= 0), np.zeros(len(az), bool))
show('narrow and wide sector, gap in the wide one', az, ((az >= -13) & (az <= -10)) | ((az >= 0) & (az <= 60)), (az > 20) & (az < 25))
