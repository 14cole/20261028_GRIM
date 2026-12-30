"""b1.py: odd shapes in Azimuth vs. Downrange and ISAR: what is drawn or refused?"""
import numpy as np
from rv import *
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range


def panel(g, na=None, nf=None, window='Hanning', **o):
    na = range(len(g.azimuths)) if na is None else na; nf = range(len(g.frequencies)) if nf is None else nf
    return prepare_azimuth_range(PlotRequest('az_vs_range', g, (PlotPlan('a', g, (na, [0], nf, [0])),), options=dict(dict(window=window, unit_name='m', unit_scale=1.), **o))).items[0]


def tell(name, g, at=None, **o):
    try: p = panel(g, **o)
    except Exception as e: print(f'{tree()} {name}: {type(e).__name__}: {e}'); return
    x, d = np.asarray(p['range_axis']), np.asarray(p['display'], float); s = ''
    if at is not None:
        near = abs(x - at) < .1; s = ', level by row ' + str(np.round([np.nanmax(r[near]) if np.isfinite(r[near]).any() else np.nan for r in d], 2)[:12].tolist()) + ', far ' + str(np.round([np.nanmax(r[~near & (abs(x - at) > .3)]) if np.isfinite(r[~near & (abs(x - at) > .3)]).any() else np.nan for r in d], 1)[:12].tolist())
    print(f"{tree()} {name}: shape {d.shape}, {np.isfinite(d).mean():.2f} finite, range {x[0]:.2f} to {x[-1]:.2f}{s}; {p['metadata_notes']}")


def image(name, g, at=None, **o):
    try: bands = isar(g, **o)
    except Exception as e: print(f'{tree()} ISAR {name}: {type(e).__name__}: {str(e)[:200]}'); return
    for b in bands:
        m = shown(b); s = ''
        if at is not None: s = f', level {level_at(b, at, .1, m)[0]:.2f}, false {false_return(b, [at], (.3, .3), m)[0]:.1f}'
        print(f"{tree()} ISAR {name}: {m.shape}, {np.isfinite(m).mean():.2f} shown, half extent {np.round(b['supported_half_extent'], 2)}{s}; {b['isar_metadata_notes']}")


a = np.arange(-10., 10.01, 1.); f = np.arange(8., 12.001, .05); at = (.2, .4); z = field(a, f * 1e9, [(*at, 1.)])
tell('whole', grid(a, f, z)); image('whole', grid(a, f, z), at)
n = z.copy(); n[:, 1:] = np.nan; tell('one frequency with data', grid(a, f, n)); image('one frequency with data', grid(a, f, n), at)
n = z.copy(); n[:, 2:] = np.nan; tell('two frequencies with data', grid(a, f, n)); image('two frequencies with data', grid(a, f, n), at)
n = z.copy(); n[:, 3:] = np.nan; n[:, 1] = np.nan; tell('two frequencies with a gap between them', grid(a, f, n)); image('two frequencies with a gap', grid(a, f, n), at)
n = z.copy(); n[5, 1:] = np.nan; tell('one look with one frequency, others whole', grid(a, f, n)); image('one look with one frequency', grid(a, f, n), at)
n = z.copy(); n[5, 2:] = np.nan; tell('one look with two frequencies, others whole', grid(a, f, n)); image('one look with two frequencies', grid(a, f, n), at)
n = z.copy(); n[5, 1:-1] = np.nan; tell('one look with first and last frequency only', grid(a, f, n)); image('one look with first and last', grid(a, f, n), at)
n = z.copy(); n[5] = np.nan; tell('one look empty', grid(a, f, n)); image('one look empty', grid(a, f, n), at)
n = z.copy(); n[:] = np.nan; tell('no data', grid(a, f, n)); image('no data', grid(a, f, n), at)
n = z.copy(); n[1:] = np.nan; tell('one look with data', grid(a, f, n)); image('one look with data', grid(a, f, n), at)
n = z.copy(); n[np.arange(len(a)) != 5, 1:] = np.nan; tell('one look whole, others with one frequency', grid(a, f, n)); image('one look whole', grid(a, f, n), at)
tell('two frequencies', grid(a, f[:2], z[:, :2])); image('two frequencies', grid(a, f[:2], z[:, :2]), at)
tell('three frequencies', grid(a, f[:3], z[:, :3])); image('three frequencies', grid(a, f[:3], z[:, :3]), at)
tell('one frequency', grid(a, f[:1], z[:, :1])); image('one frequency', grid(a, f[:1], z[:, :1]), at)
tell('one frequency selected', grid(a, f, z), nf=[4]); image('one frequency selected', grid(a, f, z), at, m=1)
tell('two looks', grid(a[:2], f, z[:2])); image('two looks', grid(a[:2], f, z[:2]), at)
tell('one look', grid(a[:1], f, z[:1])); image('one look', grid(a[:1], f, z[:1]), at)
tell('one look selected', grid(a, f, z), na=[3]); image('one look selected', grid(a, f, z), at, n=1)
tell('zero samples (all 0)', grid(a, f, z * 0)); image('zero samples (all 0)', grid(a, f, z * 0), at)
tell('downward frequencies', grid(a, f[::-1], z[:, ::-1])); image('downward frequencies', grid(a, f[::-1], z[:, ::-1]), at)
tell('downward azimuths', grid(a[::-1], f, z[::-1])); image('downward azimuths', grid(a[::-1], f, z[::-1]), at)
