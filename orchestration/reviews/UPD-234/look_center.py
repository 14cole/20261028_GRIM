"""look_center.py CHECKOUT: one target 2 m from the center in sweeps whose azimuth step changes. Its place, level and width in ISAR and Composite with every method; the exact place and the width of the even sweep stand beside it."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np
tree = sys.argv[1]; sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar
C = 299_792_458.; f = np.linspace(9., 11., 101)
SWEEPS = {'even, 0.1 deg': np.arange(-50, 51)/10, '0.05 then 0.4 deg, change at 0': np.r_[np.arange(-100, 0)*.05, np.arange(0, 13)*.4], '0.1 then 0.4 deg, change at 0': np.r_[np.arange(-50, 0)*.1, np.arange(0, 13)*.4],
          '0.1 then 0.2 deg, change at 0': np.r_[np.arange(-50, 0)*.1, np.arange(0, 26)*.2], '-20 to 20, 0.1 then 0.4 deg at 3 deg': np.r_[np.arange(-200, 30)*.1, 3+np.arange(0, 43)*.4]}
for name, az in SWEEPS.items():
    print(name)
    for at in ((0., 1.2), (1.2, 0.), (.9, -.9)):
        t = np.radians(az)[:, None]; z = np.exp(-4j*np.pi*1e9*f/C*(at[0]*np.sin(t)+at[1]*np.cos(t)))
        g = RcsGrid(az, np.zeros(1), f, ['HH'], z[:, None, :, None].astype(np.complex64), units=dict(azimuth='deg', elevation='deg', frequency='GHz'), extra=dict(time_convention='exp(+jwt)')); said = []
        for mode in ('coherent', 'composite'):
            for way in ('auto', 'accurate', 'fast'):
                b = form_isar(g, aperture_mode=mode, reconstruction=way, composite_side=512, **(dict(aperture_center_degrees=0.) if mode == 'coherent' else {}))[0][0]
                m, x, y = np.nan_to_num(np.asarray(b['magnitude'], float)), np.asarray(b['x_range']), np.asarray(b['y_range']); i, j = np.unravel_index(m.argmax(), m.shape); half = m >= m.max()/2**.5
                size = lambda v, k, line: (np.flatnonzero(~line[k:])[0] if (~line[k:]).any() else len(line)-k)+(np.flatnonzero(~line[:k+1][::-1])[0] if (~line[:k+1]).any() else k)
                wide = size(x, i, half[:, j])*(x[1]-x[0]); deep = size(y, j, half[i])*(y[1]-y[0])
                said.append(f'{mode[:4]} {way[:4]} off by {np.hypot(x[i]-at[0], y[j]-at[1]):.3f} m, {20*np.log10(m.max()):+5.2f} dB, {wide:.2f} x {deep:.2f} m')
        print(f'   target {at}: ' + '; '.join(said), flush=True)
