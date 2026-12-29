"""T8 synthetic, repeatable round trips and random physics-preserving transforms."""
from collections import Counter
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import warnings

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets import transforms
from GRIM_Backend.io.csv import write_flat_csv
from GRIM_Backend.io.loaders import load_dataset
from GRIM_Backend.scripting.recorder import DatasetReference, PythonScriptRecorder

OUT = Path(__file__).resolve().parent
C = 299792458.
UP = 'grim_conic_spherical_vh_v1'
DOWN = 'earth v/h'
SCALE = dict(Hz=1., kHz=1.e3, MHz=1.e6, GHz=1.e9)
FORMATS = ('grim', 'csv', 'simple', 'ptm', 'pio')
SIGN_FIELDS = ('time_convention', 'phase_reference', 'amplitude_convention')
OPS = ('translate_phase_center', 'offset_db', 'shift_dataset', 'flip_phase',
       'wrap_phase', 'duplicate_dataset', 'wrap_azimuth', 'convert_axis_units',
       'crop_dataset', 'regrid_axis', 'decimate_axis')


def save(name, rows):
    with (OUT/name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def factor(a, el, freq, xyz, sign):
    t = np.deg2rad(a[:, None])
    u = np.deg2rad(el[None])
    x, y, z = xyz
    proj = (np.cos(t)*x+np.sin(t)*y)*np.cos(u)+np.sin(u)*z
    return np.exp(sign*(4j*np.pi/C)*proj[:, :, None]*freq)[..., None]


def timesign(g):
    return -1 if any('-jwt' in str(store.get(key)) for store in
                     (g.extra, g.units) for key in SIGN_FIELDS) else 1


def write(g, folder, fmt, rng):
    suffix = 'csv' if fmt == 'simple' else fmt
    path = Path(folder)/('synthetic.'+suffix)
    if fmt == 'grim':
        g.save(str(path))
    elif fmt in ('csv', 'simple'):
        write_flat_csv(g, path, scale=str(rng.choice(['dbsm', 'linear'])),
                       simple=fmt == 'simple', include_phase=True)
        head, *body = path.read_text().splitlines()
        rng.shuffle(body)
        path.write_text('\n'.join([head]+body)+'\n')
    elif fmt == 'ptm':
        g.save_ptm(str(path))
    elif fmt == 'pio':
        g.save_pio(str(path), precision=str(rng.choice(['single', 'double'])))
    return str(path)


def axes(g):
    return (np.asarray(g.azimuths) * (180/np.pi if g.units['azimuth']=='rad' else 1),
            np.asarray(g.elevations) * (180/np.pi if g.units['elevation']=='rad' else 1),
            np.asarray(g.frequencies)*SCALE[g.units['frequency']])


def calc(draw, folder, details=None):
    rng = np.random.default_rng(802300+draw)
    fmt = FORMATS[draw % len(FORMATS)]
    sign = -1 if (draw//5)%2 else 1
    basis = DOWN if (draw//10)%2 else UP
    claim = SIGN_FIELDS[draw//20%3]
    single = fmt in ('pio', 'ptm')
    count = int(rng.choice([8, 12, 16]))
    start = int(rng.choice([-180, 0]))
    closed = bool(rng.integers(2)) and fmt != 'ptm'
    a = np.linspace(start, start+360, count+int(closed), endpoint=closed)
    e = np.array([10.]) if single else np.array([-5., 10.])
    freq = np.linspace(9.5, 10.5, 65 if fmt == 'ptm' else 9)*1.e9
    pol = rng.permutation(['VV', 'VH', 'HV', 'HH'])[:1 if single else 4]
    s = np.array([-1 if p in ['VH', 'HV'] and basis == DOWN else 1 for p in pol])
    raw = 0.
    for m in (1., .26, .11):
        amp = m*np.exp(1j*rng.uniform(-np.pi,np.pi,len(pol)))
        raw += factor(a, e, freq, rng.uniform(-.1,.1,3), 1)*amp
    iq = (raw if sign == 1 else raw.conj())*s
    u = dict(azimuth=str(rng.choice(['deg','rad'])), elevation=str(rng.choice(['deg','rad'])),
             frequency=str(rng.choice(list(SCALE))))
    extra = {'polarization_basis':basis, claim:'exp(+jwt)' if sign > 0 else 'exp(-jwt)'}
    grid = RcsGrid(a if u['azimuth']=='deg' else np.radians(a),
                   e if u['elevation']=='deg' else np.radians(e),freq/SCALE[u['frequency']],
                   pol,rcs=iq,units=u,extra=extra)
    path = write(grid, folder, fmt, rng)
    g = load_dataset(path)
    if single:
        if sign < 0:
            iq = iq.conj()
        sign = 1
        if fmt == 'ptm':
            a = (a+180)%360-180
            order = np.argsort(a)
            a, iq = a[order], iq[order]
        if closed and fmt == 'pio':
            a, iq = a[:-1], iq[:-1]
    labels = list(g.polarizations)
    assert sorted(pol) == sorted(labels)
    iq = iq[..., [list(pol).index(v) for v in labels]]
    record = PythonScriptRecorder()
    ref = DatasetReference('input','synthetic',path)
    record.bind_loaded(ref)
    stages = []
    first_lost_sign = ''
    first_lost_v = ''
    max_db = max_phase = max_coord = 0.

    def check(stage):
        nonlocal first_lost_sign, first_lost_v, max_db, max_phase, max_coord
        for actual, value, tol in zip(axes(g), (a, e, freq), (1.e-4, 1.e-4, 2000)):
            np.testing.assert_allclose(actual, value, atol=tol, rtol=0.)
        max_coord = max(max_coord, abs(axes(g)[2]-freq).max())
        if sign != timesign(g) and not first_lost_sign:
            first_lost_sign = stage
        pol_basis = g.units.get('polarization_basis') or g.extra.get('polarization_basis')
        if pol_basis != basis and any(p in labels for p in ['VH','HV']) and not first_lost_v:
            first_lost_v = stage
        vals = np.asarray(g.rcs)
        assert vals.shape == iq.shape and np.isfinite(vals).all() and min(abs(iq).flat) > 0
        err = 20*np.log10(abs(vals/iq))
        if details is not None and abs(err).max() > max(.1, max_db):
            # Keep the whole azimuth-frequency slice through the worst sample.
            ai, ei, fi, pi = np.unravel_index(abs(err).argmax(), err.shape)
            details.clear()
            for i in range(len(a)):
                for j in range(len(freq)):
                    cell = (i,ei,j,pi)
                    details.append(dict(case=draw, step=len(stages), method=stage,
                                        az_deg=a[i], el_deg=e[ei], frequency_Hz=freq[j],
                                        channel=labels[pi], max_here=int((ai,fi)==(i,j)),
                                        truth_dB=f'{20*np.log10(abs(iq[cell])):.7g}',
                                        actual_dB=f'{20*np.log10(abs(vals[cell])):.7g}',
                                        error_dB=f'{err[cell]:.7g}',
                                        error_deg=f'{np.angle(vals[cell]/iq[cell],deg=True):.7g}'))
        max_db = max(max_db, abs(err).max())
        max_phase = max(max_phase, abs(np.angle(vals/iq,deg=True)).max())

    check('load')
    for i in range(int(rng.integers(4, 9))):
        method = str(rng.choice(OPS))
        if method in ('decimate_axis','regrid_axis','crop_dataset') and len(freq) < 3:
            method = 'offset_db'
        args = {}
        if method == 'translate_phase_center':
            v = rng.uniform(-.1, .1, 3)
            args = dict(zip(('x_m','y_m','z_m'), v))
            iq = iq*factor(a, e, freq, v, -sign)
        elif method == 'offset_db':
            args['value_db'] = rng.uniform(-9., 9.)
            iq = iq*10**(args['value_db']/20)
        elif method == 'shift_dataset':
            args['phase_degrees'] = rng.uniform(-360,360)
            iq = iq*np.exp(1j*np.radians(args['phase_degrees']))
        elif method == 'flip_phase':
            iq = iq.conj()
        elif method == 'wrap_phase':
            args['mode'] = str(rng.choice(['0_360', '-180_180']))
        elif method == 'wrap_azimuth':
            base = int(rng.choice([-180,0]))
            args['mode'] = '0_360' if base == 0 else '-180_180'
            a, ind = np.unique((a-base)%360+base, return_index=True)
            iq = iq[ind]
        elif method == 'convert_axis_units':
            args = dict(azimuth=str(rng.choice(['deg','rad'])),
                        elevation=str(rng.choice(['deg','rad'])),
                        frequency=str(rng.choice(list(SCALE))))
        elif method == 'crop_dataset':
            args = dict(frequency_stride=2)
            freq, iq = freq[::2], iq[:, :, ::2]
        elif method == 'regrid_axis':
            native = np.asarray(g.frequencies)
            args = dict(axis='frequency', values=(native[1:]+native[:-1])/2)
            freq = (freq[1:]+freq[:-1])/2
            iq = (iq[:, :, 1:]+iq[:, :, :-1])/2
        elif method == 'decimate_axis':
            args = dict(axis='frequency', factor=2, mode='coherent', partial='drop')
            freq = (freq[1::2]+freq[:-1:2])/2
            iq = (iq[:, :, 1::2]+iq[:, :, :-1:2])/2
        output = DatasetReference(str(i),'stage')
        if method in ('wrap_azimuth','convert_axis_units'):
            g = getattr(g,method)(**args)
            var = record.record_method(output,ref,method,kwargs=args)
        else:
            g = getattr(transforms,method)(g,**args)
            var = record.record_function(output,method,[ref],kwargs=args)
        ref = output
        stages.append(method)
        check(method)
    namespace = {'__file__': str(Path(folder)/'recorded.py')}
    exec(compile(record.script, 'synthetic_replay', 'exec'),namespace)
    replay = namespace[var]
    for arr, expected in zip((*axes(replay), replay.rcs), (*axes(g), g.rcs)):
        np.testing.assert_array_equal(arr, expected)
    assert timesign(g) == timesign(replay)
    return dict(case=draw, format=fmt, input_sign='-' if (draw//5)%2 else '+',
                declaration=claim, basis='down' if basis==DOWN else 'up',
                closed=int(closed), start=start, units='/'.join(u.values()),
                pol=' '.join(pol), chain=' '.join(stages),
                lost_negative=first_lost_sign, lost_basis=first_lost_v,
                max_dB=f'{max_db:.7g}', max_deg=f'{max_phase:.7g}',
                max_df_Hz=f'{max_coord:.7g}', replay_equal=1)


def run(n):
    with TemporaryDirectory() as folder, warnings.catch_warnings():
        warnings.simplefilter('ignore')
        rows = []
        for case in range(n):
            if case%100 == 0:
                print(case,flush=True)
            try:
                rows.append(calc(case, folder))
            except Exception:
                print('failure', case)
                raise
    for fmt in FORMATS:
        group = [r for r in rows if r['format']==fmt]
        print(fmt,len(group),Counter(r['lost_negative'] for r in group),
              Counter(r['lost_basis'] for r in group),
              'max dB',max(float(r['max_dB']) for r in group),
              'phase > .1',sum(float(r['max_deg'])>.1 for r in group))
    if n >= 2000:
        save('chains.csv',rows)


if __name__ == '__main__':
    run(int(sys.argv[1]) if len(sys.argv)>1 else 2400)
