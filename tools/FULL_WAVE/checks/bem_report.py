"""Audit independent three-dimensional Bempp-cl fields and mesh changes."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np

from .bem_shapes import AZ, EL, GHZ, KINDS, RESISTANCE, WALL, EPS, MU
from .metrics import score


ROOT = Path('results')
FIELDS = ROOT/'bem_fields.csv'
MISSES = ROOT/'bem_misses.csv'
N = len(AZ)*len(EL)
POLS = ('VV', 'HH', 'VH', 'HV')
MODES = ('mono', 'bi')
SHAPE = (2, N, 4)
SCAN = ['case', 'run', 'cut', 'az_deg', 'el_deg']
BEM = ['bem-2-4', 'bem-2-6', 'bem-3-4', 'bem-3-6']
FW = ['fw-2-normal', 'fw-2-high', 'fw-3-normal', 'fw-3-high', 'standard', 'fine']
INSTALL = 'python -m pip install --target scratch/bemlib --disable-pip-version-check --no-compile --no-cache-dir --only-binary=:all: --no-deps bempp-cl==0.4.2 numba==0.63.1 llvmlite==0.46.0 meshio==5.3.5 rich==14.2.0 markdown-it-py==4.0.0 mdurl==0.1.2 pygments==2.19.2'
COMMAND = 'PYTHONPATH=scratch/bemlib NUMBA_CACHE_DIR="$PWD/scratch/bemcache" NUMBA_NUM_THREADS=4 python -m checks.bem_trial'
LOCAL = """for kind in metal fold film wall bulk; do
  python -m checks.bem_compare --kinds "$kind" --public || exit
  for mode in standard fine; do
    python -m checks.bem_compare --kinds "$kind" --levels --public "$mode" || exit
  done
done"""


def read():
    data = {}
    for path in ['bempp.jsonl', 'bem_compare.jsonl']:
        for line in (ROOT/path).read_text(encoding='utf8').splitlines():
            r = json.loads(line)
            if r['case'] == 'bempp-cl':
                label = f"bem-{r['level']}-{r['regular']}"
                assert r['bempp'] == '0.4.2' and r['far_error'] < 1.e-8
            else:
                assert r['case'] == 'bem-fullwave' and r['fixed_tx_check'] < .00005
                label = (f"fw-{r['level']}-{r['mode']}" if r['level'] else r['mode'])
            assert (r['kind'], label) not in data and r['ghz'] == GHZ
            data[r['kind'], label] = r
    assert set(data) == {(kind, label) for kind in KINDS for label in BEM + FW}
    for kind in KINDS:
        for level in (2, 3):
            group = [v for (k, _), v in data.items() if k == kind and v['level'] == level]
            assert len({(r['faces'], r['unknowns']) for r in group}) == 1
    return data


def scan(i, j):
    return (MODES[i], int(AZ[j//len(EL)]), int(EL[j%len(EL)]))


def collect(data):
    with FIELDS.open('w', encoding='ascii', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(SCAN + [f'{x}_{y}_m' for x in POLS for y in ['real', 'imag']])
        for kind in KINDS:
            for label in BEM + FW:
                a = np.ascontiguousarray(np.load(data[kind, label]['path']))
                assert a.dtype == np.complex128 and a.shape == SHAPE
                for i, j in np.ndindex(a.shape[:2]):
                    writer.writerow([kind, label, *scan(i, j), *a[i, j].view(float)])


def restore(data):
    values = {key: np.full(SHAPE, np.nan, complex) for key in data}
    with FIELDS.open(encoding='ascii') as f:
        reader = csv.reader(f)
        next(reader)
        for kind, label, mode, a, e, *field in reader:
            dst = values[kind, label]
            j = AZ.tolist().index(int(a))*len(EL)+EL.tolist().index(int(e))
            i = MODES.index(mode)
            assert np.isnan(dst[i, j]).all() and len(field) == 8
            dst[i, j] = np.array(field, float).view(complex)
    for key, array in values.items():
        assert np.isfinite(array).all()
        tx_check = abs(array[0, 0]-array[1, 0]).max()/abs(array).max()
        assert tx_check < .00005
        rec = abs(array[0, :, 2]-array[0, :, 3]).max()/abs(array[0]).max()
        np.testing.assert_allclose(rec, data[key]['reciprocity'], atol=2.e-13)
    return values


def scores(data, values):
    pairs = []
    for kind in KINDS:
        for level in (2, 3):
            for label in [f'bem-{level}-4', f'fw-{level}-normal', f'fw-{level}-high']:
                pairs.append((kind, label, f'bem-{level}-6'))
        for label in ['bem-2-6', 'standard', 'fine']:
            pairs.append((kind, label, 'bem-3-6'))
        pairs.append((kind, 'standard', 'fine'))
    scores = {}
    with MISSES.open('w', encoding='ascii', newline='') as out:
        w = csv.writer(out, lineterminator='\n')
        w.writerow(SCAN+['ref', 'pol', 'ref_dB_below_peak', 'test_minus_ref_dB',
                         'weak', 'abs_error_m', 'phase_difference_deg'])
        for kind, label, ref in pairs:
            x, y = values[kind, label], values[kind, ref]
            for i, cut in enumerate(MODES):
                scores[kind, label, ref, cut] = score(x[i], y[i])
                peak = abs(y[i]).max()
                below = -20*np.log10(np.maximum(abs(y[i])/peak, 1.e-15))
                delta = 20*np.log10(np.maximum(abs(x[i])/peak, 1.e-15))+below
                phase = np.angle(x[i]*y[i].conj(), deg=True)
                for j, k in np.argwhere(abs(delta)>1.):
                    w.writerow([kind, label, *scan(i, j), ref, POLS[k], below[j, k], delta[j, k],
                                int(below[j, k]>40.), abs(x[i, j, k]-y[i, j, k]), phase[j, k]])
    return scores


def tables(data, scores):
    rows = list(data.values())
    assert len({(r['cpu'], r['system'], r['workers'], r['threads']) for r in rows}) == 1
    cpu = rows[0]['cpu']
    n = rows[0]['threads']
    assert n == rows[0]['workers'] == 4
    assert rows[0]['system'] == 'linux'
    title = [
        '# Cross-check with Bempp-cl', '',
        f'At {GHZ:g} GHz, compare all four complex channels at {N} directions on an asymmetric '
        'skewed brick and an open folded sheet. Include monostatic scattering and a bistatic '
        f'cut at fixed transmit azimuth {AZ[0]:g}° and elevation {EL[0]:g}°. '
        'Use the same input geometry throughout. Each red split replaces every planar '
        'triangle with four children. No shape approximation changes in that sequence.', '',
        'The external route in [bem_trial.py](../checks/bem_trial.py) uses '
        '[Bempp-cl 0.4.2](https://github.com/bempp/bempp-cl) (MIT license) for mesh topology, RWGs, '
        'singular and regular quadrature, traces and radiation. It imports no solver code. '
        'Dense complex double solve by SciPy. Project the incoming n × E onto SNC tests, '
        'use negative wavenumbers for exp(+jωt) and independently form the bistatic '
        'far field and the transpose reaction. The formulas for the local wall terms and '
        'the transmission block coupling are shared with FULL_WAVE. Those choices and the '
        'common linear basis can give the two programs a common bias.', '',
        f'* metal and fold use the electric field equation for a closed PEC and an open PEC. '
        f'Film uses the fold with {RESISTANCE} Ω across the current jump.',
        f'* wall uses the brick with an opaque impedance of {WALL} Ω. '
        f'Bulk uses εᵣ = {EPS}, μᵣ = {MU} inside the brick.', '',
        'bem-L-Q uses L red splits, regular degree Q and singular order Q+1. '
        'fw-L-normal and fw-L-high use the same triangles and both production integration '
        'settings with double factors and one excitation per incident polarization. '
        'Standard and fine call the public API independently for each cut. These calls '
        'include automatic remeshing, all defaults for that quality and the usual '
        'combined equation on closed PEC.', '',
        'The finer of two Bempp meshes supplies an independent calculation. Absolute '
        'physical errors remain unknown. Verify changes within the external calculation '
        'as well. The tables retain [every amplitude](bem_fields.csv) and '
        '[every change over 1 dB](bem_misses.csv). Use the reference peak within each '
        'cut and case, over all four polarizations. Separate weak samples below −40 dB '
        'from samples through the floor. ΔF is maximum absolute complex error divided '
        'by that peak.', '']
    for public, heading in [(True, 'Independent mesh checks'), (False, 'Same triangles')]:
        title += ['## '+heading, '',
            '| Case | Run | Reference | Cut | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF |',
            '|:---|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for (kind, name, ref, mode), s in scores.items():
            if public != (name in ('standard', 'fine') or name == 'bem-2-6'):
                continue
            title.append(f"| {kind} | {name} | {ref} | {mode} | {s['above_floor']} | "
                         f"{s['pct_1dB']:.2f}% | {s['over_3dB']} | {s['worst_dB']:.5g} | "
                         f"{s['looks']-s['above_floor']} | {s['weak_over_3dB']} | "
                         f"{s['weak_worst_dB']:.5g} | {s['relative_complex_peak']:.4g} |")
        title.append('')
    title += ['## Computational checks', '',
        f'{cpu}, Linux x64, four-core quota, {n} BLAS and kernel workers. '
        'Elapsed time includes all projections, the two cuts and the field save. '
        'The external route runs in a single process. Early calls include Numba '
        'compilation. Fixed meshes share one process per shape and public runs have '
        'one process per call pair. RSS is the process high-water mark including earlier '
        'calculations in that process. Residual is a relative linear-system check, '
        'reciprocity is monostatic cross-channel discrepancy relative to the peak. '
        'Far is the disagreement between direct radiation and receive projections in '
        'Bempp, relative to bistatic peak. These timings have different work per case.', '',
        '| Case | Run | Unknowns | Wall s | CPU s | MiB | Residual | Reciprocity | Far |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    alerts = []
    for kind in KINDS:
        for label in BEM + FW:
            r = data[kind, label]
            diff = f"{r['far_error']:.4g}" if 'far_error' in r else '–'
            title.append(f"| {kind} | {label} | {r['unknowns']:,} | {r['seconds']:.3f} | "
                         f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {r['residual']:.4g} | "
                         f"{r['reciprocity']:.4g} | {diff} |")
            alerts.extend(f'* {kind} {label} — {a}' for a in r.get('alerts', []))
    return title+['', '## Alerts', '', *(alerts or ['None.']), '',
        '## Repeat in tools/FULL_WAVE', '',
        'Use the test environment in [bempp.jsonl](bempp.jsonl) and '
        '[bem_compare.jsonl](bem_compare.jsonl). The first command installs optional '
        'test dependencies under scratch only. For a report from archived fields, '
        'run only the last command without `--collect`.', '', '~~~bash', INSTALL,
        'export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        COMMAND+' >results/bempp.jsonl', '(', LOCAL, ') >results/bem_compare.jsonl',
        'python -m checks.bem_report --collect', '~~~', '']


def smoke():
    """Small sanity check before the full run. No solver imports required."""
    from .bem_shapes import STORE
    for kind in KINDS:
        control = np.load(STORE/f'probe-{kind}-1-4.npy', allow_pickle=False)
        trial = np.load(STORE/f'fw-{kind}-1-high.npy', allow_pickle=False)
        assert trial.shape == control.shape == SHAPE
        result = score(trial, control)
        print(kind, result)
        assert result['relative_complex_peak'] < .001
        assert result['worst_dB'] < .25


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--collect', action='store_true')
    p.add_argument('--smoke', action='store_true',
                   help='Check bem_trial --levels 1 --regular 4 --label probe '
                        'against bem_compare --levels 1 --public')
    args = p.parse_args()
    if args.smoke:
        return smoke()
    data = read()
    if args.collect:
        collect(data)
    fields = restore(data)
    output = tables(data, scores(data, fields))
    (ROOT/'BEMPP.md').write_text('\n'.join(output), encoding='utf8')


if __name__ == '__main__':
    main()
