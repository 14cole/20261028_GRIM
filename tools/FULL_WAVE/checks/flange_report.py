"""Report mixed sheet junctions, their limits and independent checks."""
from argparse import ArgumentParser
import json
from pathlib import Path
import numpy as np

from .compact_report import collect
from .metrics import score
from .ghost_compare import misses


def scores(rows,ref):
    def read(name):
        with np.load(Path('scratch')/(name+'.npz')) as a:
            return a['truth'],a['theta']
    with Path('results/flange_scores.jsonl').open('w',encoding='utf8') as fp:
        def emit(data):
            print(json.dumps(data,allow_nan=False),file=fp)
        for row in rows:
            assert row['case']=='flange'
            key = row['name']
            x,theta = read('flange-'+row['tag']+'-'+key+'-1.2-0')
            exact,a = read('ring-'+key+'-tight')
            np.testing.assert_array_equal(theta,a)
            emit(dict(tag=row['tag'],name=key,misses=misses(x,exact,theta),**score(x,exact)))
        exact,theta = read('ring-loaded-tight')
        for row in ref:
            if row['case']=='ghost_flange':
                width = row['width']
                x,a = read(f'flange-loaded-1.2-{width:g}')
                np.testing.assert_array_equal(theta,a)
                emit(dict(tag='width',width=width,misses=misses(x,exact,theta),**score(x,exact)))


def main():
    p = ArgumentParser()
    p.add_argument('--score',action='store_true')
    args = p.parse_args()
    ref = collect('flange_reference')
    rows = collect('flange_pilot')+collect('flange_joins')+collect('flange_accepted')
    assert len(rows)==15 and len(ref)==6
    if args.score:
        scores(rows,ref)
    stats = collect('flange_scores')
    dense = collect('mixed_reference')+collect('mixed_reference9')
    cpu = rows[0]['cpu']
    assert len(dense)==24
    assert all(r['threads']==1 and r['cpu']==cpu and r['system']=='linux' for r in ref+rows+dense)
    text = ['# A sheet meeting an impedance cylinder','',
        f"Linux x64, {cpu}, one CPU thread per process on a four-core quota. Wall seconds "
        "and peak RSS include other work in each process. Other jobs were sharing the "
        "processor. These are error experiments. Use the timing data only as an indication "
        "of cost. See [RINGS.md](RINGS.md) for the independent reference and checks on it.",'',
        '## Rotational triangle solver versus an independent meridian calculation','',
        'An annular flange extends from radius 45 mm to 93 mm in the plane of symmetry of '
        'a cylinder 110 mm long. The sheet contacts the two cylinder bands along the same '
        'circle. At 1.2 GHz, measure 73 polar angles from 0° to 180° in both VV and HH. '
        'Short is all PEC. Sheet puts 85 + 15j ohms on the flange. Loaded applies 70 + 35j '
        'ohms on the cylinder only. Both uses both surface laws. The 3-D solve revolves '
        'the input into 64 sectors of flat triangles. The reference resolves the ring and '
        'azimuthal harmonics separately at the tight setting. The pilot uses minimum 420. '
        'The bridge experiment lets magnetic current cross a shorted junction. '
        'Normal is a repeated standard run without the bridge.', '',
        'The dB and complex values below are against the tight reference. Several raw logs '
        'use an earlier comparison against a finite flange or the fine ring check. '
        'See flange_scores.jsonl for every look differing by more than 1 dB against tight. '
        'Weak means more than 40 dB below the joint reference peak. Cross is maximum '
        'cross-polar leakage in meters. Rotational and reflection symmetry require zero '
        'cross polarization in this cut. Complex is maximum copolar field error divided by '
        'the reference peak.', '',
        '| Law | Mesh | Currents | Wall s | MiB | Within 1 dB | Worst dB | Weak | Weak worst dB | Complex | Cross m |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    labels = {'onward':'pilot bridge','standard':'standard bridge','normal':'normal'}
    for r,e in zip(rows,stats):
        assert r['name']==e['name'] and r['tag']==e['tag']
        tag = labels.get(r['tag'],r['tag'].removeprefix('result-'))
        text.append(f"| {r['name']} | {tag} | {r['details']['dof']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} "
                    f"| {e['pct_1dB']:.2f}% | {e['worst_dB']:.5g} | {e['looks']-e['above_floor']} "
                    f"| {e['weak_worst_dB']:.4g} | {e['relative_complex_peak']:.4g} | {r['leakage_m']:.4g} |")
    text.extend(['','The two bridge choices are almost indistinguishable here. Retain zero '
        'line voltage at a perfect junction, and continuity between the two skin faces '
        'for a resistive branch. These examples cannot determine whether a different '
        'microscopic contact with a finite bonding resistance would give the same answer. '
        'There is no lumped contact resistance in the model.','',
        '## Limits of the GHOST comparison','',
        'GHOST refused the direct zero-thickness comparisons. Its round-body reader '
        'requires a single chain for PEC and sheets. It also refuses a sheet with an '
        'opaque skin. The exact reasons are in flange_reference.jsonl. Instead give '
        'GHOST a resolved, perfect metal flange and keep the cylinder impedance. '
        'The difference between 14 and 28 panels per requested segment checks its '
        'internal stability. The last two columns compare the 28-panel response '
        'to the zero-thickness tight Fourier result. This is a change in geometry. '
        'It should be interpreted as a limiting trend.','',
        '| Flange mm | Wall s | MiB | GHOST change dB | Worst dB | Complex |',
        '|---:|---:|---:|---:|---:|---:|'])
    widths = [r for r in ref if r['case']=='ghost_flange']
    assert len(widths)==3
    for r,e in zip(widths,stats[len(rows):],strict=True):
        assert r['width']==e['width']
        text.append(f"| {r['width']*1000:g} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} "
                    f"| {max(r['worst_dB'],r['weak_worst_dB']):.4g} | {max(e['worst_dB'],e['weak_worst_dB']):.4g} "
                    f"| {e['relative_complex_peak']:.4g} |")
    text.extend(['','## Independent double assembly of skew junctions','',
        'Randomly perturb a tetrahedron and a two-triangle fin, shuffle the faces and '
        'test all four complex polarizations at 13 oblique directions. For each seed '
        'use both sheet types, with and without a separate bare patch. The reference '
        'embeds a separately enumerated magnetic map in an electric test space and '
        'integrates the surface mass by quadrature. It uses static potential subtraction '
        'and a direct remainder. Both calculations use the same input triangles. '
        'This tests basis construction, integration, signs and field assembly, leaving '
        'discretization error unmeasured. The following costs sum the 12 runs per order. '
        'MiB includes both methods. Errors are maxima.','',
        '| Quadrature order | Reference s | Native s | MiB | Worst dB | Weak worst dB | Complex |',
        '|---:|---:|---:|---:|---:|---:|---:|'])
    for order in (7,9):
        subset = [r for r in dense if r['order']==order]
        assert len(subset)==12
        text.append(f"| {order} | {sum(r['reference_s'] for r in subset):.3f} "
                    f"| {sum(r['seconds'] for r in subset):.3f} | {max(r['peak_MiB'] for r in subset):.1f} "
                    f"| {max(r['worst_dB'] for r in subset):.5g} | {max(r['weak_worst_dB'] for r in subset):.5g} "
                    f"| {max(r['relative_complex_peak'] for r in subset):.4g} |")
    text.extend(['','## Reproduce from tools/FULL_WAVE','',
        'Generate the GHOST controls first. Its three direct refusals are expected.','',
        '```bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'for row in short sheet loaded "loaded --width .001" "loaded --width .0005" "loaded --width .00025"; do',
        '  nice -n 15 python -m checks.flange $row --prepare || exit',
        'done >results/flange_reference.jsonl','```','',
        'Run the reproduction block in [RINGS.md](RINGS.md), then the triangle cases below. '
        'The GHOST commands require the checkout. All timing records use one worker.', '',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        """pilot='{"threads":1,"minimum":420}'""",
        'for test in loaded both short sheet; do',
        '  nice -n 15 python -m checks.flange "$test" --tag pilot --options "$pilot" || exit',
        'done >results/flange_pilot.jsonl',
        'for test in "onward --bridge" "normal" "standard --bridge"; do',
        """  opts='{"threads":1}'""",
        '  if test "${test%% *}" = onward; then opts=$pilot; fi',
        '  nice -n 15 python -m checks.flange loaded --tag $test --options "$opts" --compare flange-loaded-1.2-0.001.npz || exit',
        'done >results/flange_joins.jsonl',
        'for quality in standard fine; do',
        '  for test in short sheet loaded both; do',
        r'    nice -n 15 python -m checks.flange "$test" --tag "result-$quality" --options "{\"threads\":1,\"quality\":\"$quality\"}" --compare "ring-$test-fine.npz" || exit',
        '  done',
        'done >results/flange_accepted.jsonl',
        'nice -n 15 python -m checks.mixed_reference >results/mixed_reference.jsonl',
        'nice -n 15 python -m checks.mixed_reference --order 9 >results/mixed_reference9.jsonl',
        'python -m checks.flange_report --score',
        'python -m unittest checks.test_mixed_surface',
        '```',''])
    Path('results/FLANGE.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
