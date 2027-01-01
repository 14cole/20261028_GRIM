"""Recheck explicit bicone sampling against the retained meridian solutions."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .bevel_report import keep, lookup, compare, table
from .rocket_report import read

ROOT = Path('results')
DATA = ROOT / 'wedge.jsonl'
ARCHIVE = ROOT / 'wedge_fields.csv'


def command(r):
    options = r['options']
    text = (f"python -m checks.wedge {r['name']} {r['method']} --sides {r['sides']} "
            f"--threads {r['threads']} --quality {options['quality']}")
    for key, tag in [('grading', 'grading'), ('near_tolerance', 'near')]:
        if options[key] is not None:
            text += f' --{tag} {options[key]:g}'
    return text


def write(collect):
    rows = read(DATA)
    assert len({r['label'] for r in rows}) == len(rows)
    cpu, = {r['cpu'] for r in rows}
    assert all(r['ghz'] == 1.7 and r['system'] == 'linux' and r['threads'] == 4 for r in rows)
    if collect:
        keep(rows, ARCHIVE)
    controls = {name:lookup(name + '-G64') for name in ['flat','point']}
    lines = ['# Resolving the coating near a buried ridge', '',
        f'Linux x64 on {cpu}, four-core quota, four native and BLAS workers. A fresh process '
        'per case with some brief low-priority development work on the same host. Wall time '
        'from the 3-D solve through scoring and saving fields, process peak RSS in MiB.', '',
        'Use the explicitly drawn two-interface [coated bicone](BEVEL.md) at 1.7 GHz. '
        'Keep the piecewise planar surfaces, mirror-plane subdivision and ordinary '
        'two-current transmission law. Supply 72 or 144 input sides. The plain variant '
        'uses ordinary ring meshing. Project adds a break where a vertex on a second '
        'material boundary is less than 0.85 target spacings from the middle of the strip, '
        'at least a quarter spacing from either end. Flanks tries two more rings at '
        'the distance to that vertex on either side, clamped to 0.12–0.5 spacing. Both '
        'skip new rings when closer than 0.1 spacing to a preserved ring. This '
        '[experimental mesher](../checks/wedge.py) runs inside the normal solve. '
        'In a label, g gives the optional grading and q the optional near tolerance. '
        'None selects the ordinary profile.', '',
        '| Run | Added breaks | Currents | Wall s | MiB | Residual | Interior maximum | Cross m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|']
    errors, notes = [], []
    with (ROOT / 'wedge_misses.csv').open('w', encoding='ascii', newline='') as stream:
        w = csv.writer(stream, lineterminator='\n')
        w.writerow(['test','reference','polar_deg','channel','signed_dB','weak','complex_change_m'])
        for r in rows:
            label = r['label']
            cost = f"{r['seconds']:.3f} | {r['peak_MiB']:.1f}"
            if r['case'] == 'refused':
                notes.append(f"* {label}. {r['reason']}")
                lines.append(f"| {label} | – | refused | {cost} | – | – | – |")
                continue
            assert r['case'] == 'wedge' and len(r['added']) == 1
            d = r['details']
            x = lookup(label, ARCHIVE)
            np.testing.assert_allclose(abs(x[:, 2:]).max(), r['cross_m'])
            lines.append(f"| {label} | {r['added'][0]} | {d['dof']:,} | {cost} | "
                         f"{d['relative_residual']:.4g} | {d['interior']['max_field']:.4g} | "
                         f"{r['cross_m']:.3g} |")
            errors.append(compare(w, label, r['name']+'-G64', x, controls[r['name']], r))
            notes.extend(f'* {label}. {msg}' for msg in d['alerts'])
    lines += ['', '## Every look', '',
        'Polar angles from 0° through 180° in 1° steps. Compare each VV and HH sample '
        'with the finer meridian reference. The floor is −40 dB relative to the joint '
        'reference peak. ΔF is the largest complex error divided by peak. Cross gives '
        'the largest nominally zero amplitude. Inspect the [full fields](wedge_fields.csv) '
        'and [each difference above 1 dB](wedge_misses.csv).', '',
        *table(), *errors, '', '## Alerts and refusals', '', *(notes or ['None.']), '',
        '## Repeat', '', 'In the GRIM checkout, omit `--collect` to rescore the saved fields.', '',
        '~~~bash', 'export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        '(', *['  ' + command(r) + ' || exit' for r in rows], ') >' + str(DATA),
        'python -m checks.wedge_report --collect', '~~~', '']
    (ROOT / 'WEDGE.md').write_text('\n'.join(lines), encoding='utf8')


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
