"""T4. Run the actual sector statistics, dataset tools and ISAR azimuth stage."""
import json
import warnings
from unittest.mock import patch

import numpy as np

from sweep import C, NAMES, STEPS, db, stats, write
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import regrid_axis, decimate_axis, medianize_azimuth
from GRIM_Backend.plotting.modes import sector_stats_mode as sm
from GRIM_Backend.plotting.modes import isar_mode as im

F = 1.e10
D = 10.
ANGLE = np.degrees(C / (2 * F * D))
HZ = C / (2 * D)
UNITS = dict(azimuth='deg', elevation='deg', frequency='Hz')


def grid(ax, t, z):
    az, f = (t, [F]) if ax == 'deg' else ([0.], t)
    return RcsGrid(az, [0.], f, ['VV'], rcs=z.reshape(len(az), 1, len(f), 1), units=UNITS)


def sector(ax, t, z):
    g = grid(ax, t, z)
    a, f = g.azimuths, g.frequencies
    cut = sm.SectorCut('T4', g, a, np.arange(len(a)), 0, np.arange(len(f)),
                       0, (), sm.common.Sector(-90, 180, 360), 'box')
    got = sm.cut_statistics(cut, 90)
    assert got['count'] == len(z)
    level = db(np.array([got[k] for k in ('mean', 'median', 'percentile', 'max')]))
    raw = stats(abs(z[None])**2)[0]
    np.testing.assert_allclose(level, raw, atol=1.e-5)
    return level, abs(level - raw).max()


def uniform_length(t, p):
    """Integrate linear-power segments, invert their mixture CDF by bisection."""
    widths = np.diff(t) / np.ptp(t)
    low = np.minimum(p[1:], p[:-1])
    high = np.maximum(p[1:], p[:-1])

    def quantile(frac):
        a, b = min(p), max(p)
        for _ in range(64):
            mid = (a+b) / 2
            part = np.divide(mid-low, high-low, out=(mid >= high).astype(float),
                             where=high != low)
            if widths @ np.clip(part, 0., 1.) >= frac:
                b = mid
            else:
                a = mid
        return b
    return db([widths @ ((low+high)/2), quantile(.5), quantile(.9), max(p)])


def pair(t):
    return np.exp(1j*np.pi*t) - .9*np.exp(-1j*np.pi*t)


def pair_study():
    exact = db(np.array([1.81, 1.81, 1.81+1.8*np.cos(np.pi*.1), 3.61]))
    rows, looks = [], []
    for axis in ('MHz', 'deg'):
        for q in STEPS:
            for origin in (0., .5):
                t = np.arange(int(8/q)+1)*q + origin*q
                if axis == 'MHz':
                    coord = F + HZ*t
                    z = pair(t)
                    truth = exact
                else:
                    coord = ANGLE*(t-4)
                    z = pair(np.sin(np.radians(coord))/np.radians(ANGLE))
                    dense_t = np.linspace(coord.min(), coord.max(), 2**19+1)
                    dense_p = abs(pair(np.sin(np.radians(dense_t))/np.radians(ANGLE)))**2
                    truth = stats(dense_p[None])[0]
                s, delta = sector(axis, coord, z)
                weighted = uniform_length(coord, abs(z)**2)
                for j, name in enumerate(NAMES):
                    rows.append(dict(axis=axis, q=q, shift_steps=origin, stat=name,
                                     truth_dB=truth[j], sector_dB=s[j], error_dB=s[j]-truth[j],
                                     uniform_error_dB=weighted[j]-truth[j], math_max_dB=delta))
                for x, v in zip(coord, z):
                    looks.append(dict(axis=axis, q=q, shift_steps=origin,
                                      coord=x if axis == 'deg' else x/1.e6,
                                      power_dB=db(abs(v)**2), phase_deg=np.angle(v, deg=True)))
    write('pairs.csv', rows)
    write('pair_looks.csv', looks)


def density():
    # One extra cluster of measured samples around a local minimum.
    rows = []
    for axis in ('MHz', 'deg'):
        for q in (1/64, 1/16, 1/8):
            for times in (1, 4, 16, 64):
                v = np.arange(-.5, .5+q/2, q)
                t = np.unique(np.r_[v, np.arange(-.125, .125, q/times)])
                u = np.linspace(-.5, .5, 2**19+1)
                if axis == 'MHz':
                    coord = F + HZ*t
                    z = pair(t)
                    ref = pair(u)
                else:
                    coord = ANGLE*t
                    z = pair(np.sin(np.radians(coord))/np.radians(ANGLE))
                    ref = pair(np.sin(np.radians(ANGLE*u))/np.radians(ANGLE))
                truth = stats((abs(ref)**2)[None])[0]
                s, delta = sector(axis, coord, z)
                weighted = uniform_length(coord, abs(z)**2)
                for j, name in enumerate(NAMES):
                    rows.append(dict(axis=axis, q=q, factor=times, n=len(t), stat=name,
                                     truth_dB=truth[j], sector_dB=s[j], error_dB=s[j]-truth[j],
                                     uniform_error_dB=weighted[j]-truth[j], math_max_dB=delta))
    write('density.csv', rows)


def field(name, coord):
    phase = np.pi*np.sin(np.radians(coord))/np.radians(ANGLE)
    return (np.exp(1j*phase) +
            dict(point=0., peak=.9, null=-.9)[name]*np.exp(-1j*phase))


def trace_az(source, targets, expected):
    """Read the actual middle channel before image formation, unchanged."""
    f = np.linspace(9.8e9, 10.2e9, 21)
    z = np.exp(2j*np.pi*D/C*f*np.sin(np.radians(source[:, None])))
    grid3 = RcsGrid(source, [0.], f, ['VV'], rcs=z[:, None, :, None], units=UNITS)
    original = im.resample_pair
    seen = []

    def trace(x, values, weights, y, **kw):
        out = original(x, values, weights, y, **kw)
        if kw['axis'] == 0:
            seen.append(out[0][:, 10].copy())
        return out

    with patch.object(im, 'resample_pair', trace):
        im.form_isar(grid3, aperture_mode='coherent', azimuth_target_degrees=targets)
    assert len(seen) == 1
    np.testing.assert_allclose(seen[0], expected, atol=1.e-5)


def tools():
    rows = []
    for name in ('point', 'peak', 'null'):
        for q in (.125, .25, .5, .75, 1.25):
            h = q*ANGLE
            # 64 source samples symmetric about a peak/null at broadside.
            source = (np.arange(64)-31.5)*h
            z = field(name, source)
            data = grid('deg', source, z)
            targets = (source[1:]+source[:-1])/2
            with warnings.catch_warnings(record=True):
                regrid = regrid_axis(data, 'azimuth', values=targets)
            np.testing.assert_allclose(regrid.rcs.ravel(), (z[:-1]+z[1:])/2, atol=1.e-6)
            support, _ = im._interpolation_support(source, targets)
            interp, w = im.resample_pair(source, z.astype('complex64')[:, None],
                                         np.ones((64, 1), 'float32'), targets,
                                         axis=0, support=support)
            np.testing.assert_allclose(w, 1)
            if name == "point":
                trace_az(source, targets, interp.ravel())
            tools = [('Regrid', targets, regrid.power.ravel(), regrid.rcs.ravel()),
                     ('InterpAz', targets, abs(interp.ravel())**2, interp.ravel())]
            for mode in ('coherent', 'power'):
                g = decimate_axis(data, axis='azimuth', factor=4, mode=mode)
                binned = z.reshape(-1, 4)
                expect = (abs(binned.mean(axis=1))**2 if mode == 'coherent'
                          else (abs(binned)**2).mean(axis=1))
                np.testing.assert_allclose(g.power.ravel(), expect, atol=1.e-6)
                if mode == 'power':
                    assert g.phase_coverage() == 'none'
                tools.append(('Decimate_'+mode, g.azimuths, g.power.ravel(),
                              g.rcs.ravel() if mode == 'coherent' else None))
            g = medianize_azimuth(data, window_degrees=3*h, slide_degrees=h)
            assert g.phase_coverage() == 'none'
            m = np.median(np.lib.stride_tricks.sliding_window_view(abs(z)**2, 4), axis=1)
            np.testing.assert_allclose(g.power.ravel(), m, atol=1.e-6)
            tools.append(('Medianize', g.azimuths, g.power.ravel(), None))
            for op, axis, power, iq in tools:
                ref = field(name, axis)
                for i, (a, p, b) in enumerate(zip(axis, power, ref)):
                    rows.append(dict(case=name, q=q, tool=op, az_deg=a, index=i,
                                     truth_dB=db(abs(b)**2), got_dB=db(p),
                                     delta_dB=db(p)-db(abs(b)**2),
                                     delta_phase_deg='' if iq is None or not p else
                                     np.angle(iq[i]*np.conj(b), deg=True)))
    write('tool_looks.csv', rows)


def warning():
    rows = []
    for q in (.25, .4, .5, .6, .8, .9):
        source = np.degrees(np.arcsin(np.radians(ANGLE)*np.array([-.5, .5])*q))
        for ratio in (.7, .9, 1.):
            z = np.exp(1j*np.pi*q/2)+ratio*np.exp(-1j*np.pi*q/2)
            data = grid('deg', source, np.array([z.conjugate(), z]))
            with warnings.catch_warnings(record=True):
                result = regrid_axis(data, 'azimuth', values=[0.])
            report = json.loads(result.extra['regrid_support_json'])
            true_loss = db(result.power.item()/(1+ratio)**2)
            np.testing.assert_allclose(true_loss, db(np.cos(np.pi*q/2)**2), atol=1.e-5)
            rows.append(dict(step_deg=2*source[1], q=q, ratio=ratio,
                             source_phase_deg=np.degrees(report['max_source_step_phase_rad']),
                             prediction_dB=report['predicted_worst_midpoint_loss_db'],
                             observed_dB=true_loss, warning=report.get('sampling_warning','')))
    write('warning.csv', rows)


if __name__ == '__main__':
    pair_study()
    density()
    tools()
    warning()
