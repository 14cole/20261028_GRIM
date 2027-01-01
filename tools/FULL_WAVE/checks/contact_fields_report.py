"""Re-score all orderings of partially shared faces."""
from pathlib import Path

import numpy as np

from .contact_fields import TAGS
from .metrics import score
from .nonmatching import MODES
from .rocket_report import read


ROOT = Path('results')


def fields(r):
    z = np.array(r['field']).view(complex)
    assert z.shape==(48,4) and np.isfinite(z).all()
    return z


def main():
    raw = read(ROOT/'contact_fields_raw.jsonl')
    cpu, = {q['cpu'] for q in raw}
    assert len(raw)==len(TAGS)*2*3
    assert all(r['case']=='fields' and r['system']=='linux' and r['threads']==1
               and r['ghz']==.83 and r['minimum']==320 for r in raw)
    out = ['# Does partial contact recovery preserve the computed field?','',
           'Use [the box assemblies](NONMATCHING.md) at 0.83 GHz in two oblique orientations. '
           'The input modes are ordered anonymous solids, labeled shuffled faces, and anonymous '
           'shuffled faces, in that order. Randomly reverse the winding in both shuffles. '
           'Report recovered triangle counts before remeshing and the number of distinct '
           'bitwise geometry digests after ignoring labels. This test does not require '
           'the same triangulation when one solid covers another.','',
           f'Linux x64 on {cpu}, one low-priority worker on a shared four-core quota. '
           'Table seconds sum three complete calls to the standalone solver. MiB includes '
           'earlier tests in the same process. Sample all four fields at 24 azimuths in '
           '15° steps starting at zero, elevations 11° and 38°. Calculate maximum changes '
           'from the ordered solution at each seed, in meters and dB on either side of '
           '−40 dB relative to the peak over all 192 samples. The floor in the logarithm '
           'is −300 dB. This is an input permutation check only. The deliberately low '
           'minimum of 320 is a coarse setting. Read the [alerts and all fields](contact_fields_raw.jsonl), '
           'including for the narrow notch.','',
           '| Geometry | Seed | CAD triangles after joining | Digests | DOF | s | MiB | Alerts | Max ΔF m | Band dB | Weak dB |',
           '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for tag in TAGS:
        for seed in [209,211]:
            q = [r for r in raw if r['name']==tag and r['seed']==seed]
            assert [a['mode'] for a in q]==MODES
            dof, = {r['dof'] for r in q}
            ref = fields(q[0])
            scores = [score(fields(r),ref) for r in q[1:]]
            diff = max(abs(fields(r)-ref).max() for r in q[1:])
            counts = ', '.join(str(z['initial']['panels']) for z in q)
            digests = len({r['initial']['ordered_sha256'] for r in q})
            out.append(f"| {tag} | {seed} | {counts} | {digests} | {dof} | "
                       f"{sum(z['seconds'] for z in q):.4f} | {max(z['peak_MiB'] for z in q):.2f} | "
                       f"{sum(bool(z['alerts']) for z in q)} | {diff:.6g} | "
                       f"{max(s['worst_dB'] for s in scores):.6g} | {max(s['weak_worst_dB'] for s in scores):.6g} |")
    out += ['','## Repeat in tools/FULL_WAVE','',
            '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
            'nice -n 19 python -m checks.contact_fields >results/contact_fields_raw.jsonl',
            'python -m checks.contact_fields_report','~~~','']
    (ROOT/'CONTACT_FIELDS.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    main()
