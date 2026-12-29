"""My own reference numbers for the PPT plots. Nothing here comes from GRIM except the container RcsGrid."""
import sys, math
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import plot_data as pd
from GRIM_Backend.reports import statistics as st

DEG = {'deg': 1.0, 'rad': math.pi / 180}
GHZ = {'GHz': 1.0, 'MHz': 1e3, 'kHz': 1e6, 'Hz': 1e9}


def make(az, el=(0.,), f=(10.,), pol=('VV',), units=None, seed=0, level=None, log='dBsm', nan=()):
    """az, el in deg and f in GHz are written in the units asked for. Every sample has its own level."""
    units = dict(units or {})
    ua, uf = units.get('azimuth', 'deg'), units.get('frequency', 'GHz')
    ue = units.get('elevation', ua)
    az, el, f = (np.asarray(v, float) for v in (az, el, f))
    shape = (len(az), len(el), len(f), len(pol))
    n = int(np.prod(shape))
    if level is None:
        rng = np.random.default_rng(seed)
        level = (-60 + 100 * rng.permutation(n) / n).reshape(shape)
    level = np.asarray(level, float).reshape(shape)
    power = 10 ** (level / 10)
    for where in nan:
        power[where] = np.nan
    grid = RcsGrid(az * DEG[ua], el * DEG[ue], f * GHZ[uf], list(pol), rcs_power=power,
                   units={'azimuth': ua, 'elevation': ue, 'frequency': uf, 'rcs_log_unit': log})
    grid.my_az, grid.my_el, grid.my_f, grid.my_pol = az, el, f, list(pol)      # deg, deg, GHz
    grid.my_level = np.where(np.isfinite(power), level, np.nan)
    return grid


def turn(a):
    """Difference of directions, -180..180 deg."""
    return (np.asarray(a, float) + 180) % 360 - 180


def check_azimuth(spec, grids, ei, fi, pi, *, polar=False, numbered=True):
    """Compare every curve with the samples of its own file. Returns a list of faults."""
    faults = []
    first = grids[0].my_az
    lo, hi = first.min(), first.max()
    for k, (series, g) in enumerate(zip(spec.series, grids)):
        x, y = np.asarray(series.x, float), np.asarray(series.y, float)
        mine = g.my_level[:, ei[k], fi[k], pi[k]]
        drawn = np.zeros(len(mine), int)
        rows = np.full(len(x), -1)
        for j in np.flatnonzero(np.isfinite(y)):
            hit = np.flatnonzero(np.abs(mine - y[j]) < 1e-3)
            if len(hit) != 1:
                faults.append(('level is not in this cut', k, x[j], y[j])); continue
            i = hit[0]; rows[j] = i; drawn[i] += 1
            if abs(turn(g.my_az[i] - x[j])) > 2e-4:
                faults.append(('wrong direction', k, 'drawn at', x[j], 'stored at', g.my_az[i]))
        for i in np.flatnonzero(np.isfinite(mine) & (drawn == 0)):
            others = np.flatnonzero(np.abs(turn(g.my_az - g.my_az[i])) < 1e-4)
            faults.append(('look left out' + (' (repeat of a direction)' if len(others) > 1 else ''), k, g.my_az[i]))
        for i in np.flatnonzero(drawn > 1):
            faults.append(('look drawn twice', k, g.my_az[i]))
        if np.any(np.diff(x) < -1e-9):
            faults.append(('x goes back', k))
        # A line joins two points only if they are neighbors in the file's own sweep.
        gap = np.max(np.diff(np.sort(g.my_az))) if len(g.my_az) > 1 else 0
        for j in range(len(x) - 1):
            if np.isfinite(y[j]) and np.isfinite(y[j + 1]):
                if x[j + 1] - x[j] > gap + 1e-3:
                    faults.append(('line across a gap', k, x[j], x[j + 1]))
        # Lines missing between neighbors that are both drawn side by side.
        if numbered and not polar:
            for j in np.flatnonzero(np.isfinite(y)):
                here = x[j]
                if here < lo - 1e-3 or here > hi + 1e-3:
                    back = here - 360 * np.round((here - (lo + hi) / 2) / 360)
                    if lo - 1e-6 <= back <= hi + 1e-6 or any(lo - 1e-6 <= here + t <= hi + 1e-6 for t in (-720, -360, 360, 720)):
                        faults.append(('not in the numbers of the first file', k, here, 'range', lo, hi))
    return faults


def common_rows(grids, tol=1e-6 * 180 / math.pi):
    """Rows of the directions that every file has, brute force. Only for files of one turn or less without repeats."""
    out = []
    for i, a in enumerate(grids[0].my_az):
        rows = [i]
        for g in grids[1:]:
            d = np.abs(turn(g.my_az - a))
            j = int(np.argmin(d))
            if d[j] > tol: break
            rows.append(j)
        else:
            out.append(rows)
    return np.array(out).T if out else None
