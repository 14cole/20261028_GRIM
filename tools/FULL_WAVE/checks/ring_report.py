"""Report the accuracy of the Fourier meridian check independently of RWG."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
from .compact_report import collect
from .metrics import score


def make_score(rows):
    with Path('results/ring_error.jsonl').open('w',encoding='utf8') as fp:
        for r in rows:
            level = r['level']
            case = r['name']
            if case in ('opaque','inductive'):
                target = f"scratch/ghost-{case}-{r['ghz']:g}-2.5-32.npz"
            else:
                ref = 'tight' if level!='tight' else 'fine'
                target = f'scratch/ring-{case}-{ref}.npz'
            with np.load(r['path']) as a,np.load(target) as b:
                np.testing.assert_array_equal(a['theta'],b['theta'])
                metrics = score(a['truth'],b['truth'])
            print(json.dumps(dict(path=r['path'],target=target,**metrics),allow_nan=False),file=fp)


def main():
    p = ArgumentParser()
    p.add_argument('--score',action='store_true')
    args = p.parse_args()
    rows = collect('ring_joins')+collect('ring_tight')
    spheres = collect('ring_spheres')
    assert len(rows)==27 and len(spheres)==9
    if args.score:
        make_score(rows)
    errors = {r['path']:r for r in collect('ring_error')}
    f = rows[0]
    for r in rows+spheres:
        assert r['threads']==1 and r['cpu']==f['cpu'] and r['system']=='linux'
    text = ['# Independent Fourier check of round surfaces','',
        f"Linux x64, {f['cpu']}, one BLAS thread per fresh process on a shared four-core quota. "
        "Wall times overlap a larger sweep. Memory is peak RSS. This is a separate "
        "slow meridian Galerkin implementation in checks/ring_trace.py. It uses the "
        "same electromagnetic boundary conditions as the triangle solver. It has its "
        "own basis, quadrature, system assembly and field recovery. It is limited to "
        "straight meridian segments and modest electrical sizes. Use the last harmonic "
        "and changes of discretization as checks, with no rigorous error certificate.",'',
        '## Spheres against analytic series','',
        'Approximate a radius 0.1 m semicircle with the indicated number of equal chords. '
        'Revolve those chords exactly. Use 1.2 GHz and 37 aspects from 0° to 180°. '
        'Loaded means 70 + 35j ohms and inductive means 1 + 310j ohms for this sphere '
        'study. Compare with the PEC or Leontovich series on the smooth sphere. Both '
        'polarizations have the same exact magnitude at all aspects. The complex column '
        'is the largest field difference divided by the peak exact magnitude.', '',
        '| Surface | Chords | Elements | Currents per mode | Wall s | MiB | Worst dB | Complex | Final mode / peak |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in spheres:
        text.append(f"| {r['name']} | {r['segments']} | {r['elements']} | {r['rank']} | "
                    f"{r['seconds']:.3f} | {r['peak_MiB']:.1f} | {r['worst_dB']:.5g} | "
                    f"{r['relative_complex_peak']:.4g} | {r['last_relative']:.3g} |")
    text.extend(['','## Cylinders and branching rings','',
        'At 1.4 GHz compare the plain cylinder with [the GHOST controls](MERIDIANS.md) '
        'for 70 + 35j (opaque) and 5 + 245j (inductive) ohms. The four 1.2 GHz junctions '
        'use a different cylinder with radius 45 mm, length 110 mm and an annulus '
        'extending to radius 93 mm in the equatorial plane. Short means PEC on both '
        'surfaces. Sheet adds 85 + 15j ohms to the annulus only. Loaded uses an opaque '
        '70 + 35j ohm cylinder with a perfect annulus. Both applies the two finite laws. '
        'Bridge permits magnetic current to cross the contact with the perfect annulus. '
        'The default terminates that current there. Compare 73 aspects in both channels. '
        'The junction reference is the tight calculation. For that row only, report its '
        'change from fine. The floor separates looks at 40 dB down from the joint '
        'reference peak. A zero weak error can mean that there are no weak samples.', '',
        '| Level | Panels / λ | End splits | Modes | Regular order | Self / adjacent order | Angular order |',
        '|:---|---:|---:|---:|---:|---:|---:|'])
    for level in ('coarse','medium','fine','tight'):
        v = next(r['settings'] for r in rows if r['level']==level)
        text.append(f"| {level} | {v['per_wave']} | {v['grading']} | {v['modes']} | {v['order']} "
                    f"| {v['near']} | {v['angular']} |")
    text.extend(['','| Surface | Level | Elements | Currents per mode | Wall s | MiB | Worst dB | Weak | Weak worst dB | Complex | Final mode / peak |',
                 '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in sorted(rows,key=lambda x:(x['name'],x['bridge'],x['elements'])):
        e = errors[r['path']]
        name = r['name']+(' bridge' if r['bridge'] else '')
        text.append(f"| {name} | {r['level']} | {r['elements']} | {r['rank']} | "
                    f"{r['seconds']:.3f} | {r['peak_MiB']:.1f} | {e['worst_dB']:.4g} "
                    f"| {e['looks']-e['above_floor']} | {e['weak_worst_dB']:.4g} "
                    f"| {e['relative_complex_peak']:.4g} | {r['last_relative']:.3g} |")
    text.extend(['','## Reproduce from tools/FULL_WAVE','',
        'First build the three finite flange references as shown in [FLANGE.md](FLANGE.md). '
        'The loaded comparison rows also check them. The direct GHOST references need the '
        'GRIM checkout. The other numerical methods run from this folder alone.','',
        '```bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'for test in opaque inductive; do',
        '  python -m checks.ghost_compare "$test" --prepare',
        'done',
        'for count in 16 32 64; do',
        '  for test in pec loaded inductive; do',
        '    nice -n 15 python -m checks.ring_spheres "$count" "$test" || exit',
        '  done',
        'done >results/ring_spheres.jsonl',
        'for level in coarse medium fine; do',
        '  for test in opaque loaded both short sheet inductive; do',
        '    nice -n 15 python -m checks.ring_runs "$test" "$level" || exit',
        '  done',
        '  nice -n 15 python -m checks.ring_runs loaded "$level" --bridge || exit',
        'done >results/ring_joins.jsonl',
        'for test in loaded both short sheet opaque inductive; do',
        '  nice -n 15 python -m checks.ring_runs "$test" tight || exit',
        'done >results/ring_tight.jsonl',
        'python -m checks.ring_report --score',
        'python -m unittest checks.test_ring_trace',
        '```',''])
    Path('results/RINGS.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
