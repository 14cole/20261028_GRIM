"""odd_sweeps.py CHECKOUT: ISAR and Composite of very small, very coarse and very sparse sweeps, with every method. Does each one give an image or a clear text?
Prints one line per sweep and way: size of the image, share of blank pixels, level of a target at the origin, or the text or exception."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np
tree = sys.argv[1]; sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.geometry import blank_unsupported
from GRIM_Backend.plotting.modes.isar_mode import form_isar
def grid(az, f, keep=None):
    z = np.ones((len(az), 1, len(f), 1), np.complex64)
    if keep is not None: z[~keep] = np.nan
    return RcsGrid(np.asarray(az, float), np.zeros(1), np.asarray(f, float), ['HH'], z, units=dict(azimuth='deg', elevation='deg', frequency='GHz'), extra=dict(time_convention='exp(+jwt)'))
f61, a61 = np.linspace(8, 12, 61), np.linspace(-10, 10, 61); some = lambda rows, columns, n=61, m=61: np.isin(np.arange(n), rows)[:, None, None, None] & np.isin(np.arange(m), columns)[None, None, :, None]
def mask(rows, columns): k = np.zeros((61, 1, 61, 1), bool); k[np.ix_(rows, [0], columns, [0])] = True; return k
everything = list(range(61)); sweeps = {f'{n} azimuths, {m} frequencies': (np.linspace(-n/4, n/4, n), np.linspace(9, 10, m), None) for n in (2, 3, 4, 5, 9) for m in (2, 3, 5)}
sweeps |= {f'azimuth steps of {s} degrees, {n} of them': (np.arange(n+1)*float(s), f61, None) for s, n in ((5, 4), (5, 72), (10, 6), (10, 36), (20, 5), (30, 4), (45, 3), (45, 8), (60, 3), (90, 2), (90, 4), (120, 2))}
sweeps |= {'samples at one frequency only': (a61, f61, mask(everything, [30])), 'samples at one azimuth only': (a61, f61, mask([30], everything)), 'one sample': (a61, f61, mask([30], [30])),
    'samples at two frequencies far apart': (a61, f61, mask(everything, [3, 50])), 'samples at two azimuths far apart': (a61, f61, mask([3, 50], everything)), 'two frequencies side by side': (a61, f61, mask(everything, [3, 4])),
    'every look another frequency': (a61, f61, np.eye(61, dtype=bool)[:, None, :, None]), 'tiny steps': (np.arange(61)*1e-3, f61, None), 'narrow band': (a61, 10+np.arange(61)*1e-6, None), 'zero frequency': (a61, np.linspace(0, 4, 61), None)}
for name, (az, f, keep) in sweeps.items():
    said = []
    for mode in ('coherent', 'composite'):
        for way in ('auto', 'accurate', 'fast'):
            try:
                out = form_isar(grid(az, f, keep), aperture_mode=mode, reconstruction=way, composite_side=128)
                if isinstance(out, str): said.append(f'{mode[:4]} {way}: TEXT {out[:70]}'); continue
                parts = []
                for b in out[0]:
                    m = np.array(b['magnitude'], float); m = m if m.shape == (len(b['x_range']), len(b['y_range'])) else m.T; shown = blank_unsupported(b, m.copy()); i, j = (int(np.argmin(abs(np.asarray(b[k])))) for k in ('x_range', 'y_range'))
                    parts.append(f"{m.shape[0]}x{m.shape[1]} {b['supported_half_extent'][0]:.3g}/{b['supported_half_extent'][1]:.3g} m, blank {np.isnan(shown).mean():.0%}, {20*np.log10(max(shown[i, j], 1e-9)):.1f} dB")
                said.append(f"{mode[:4]} {way}: {len(out[0])} image(s) " + ' / '.join(parts[:2]))
            except Exception as e: said.append(f'{mode[:4]} {way}: {type(e).__name__}: {str(e)[:90]!r}')
    print(name, *('   '+s for s in said), sep='\n', flush=True)
