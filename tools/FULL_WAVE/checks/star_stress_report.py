"""Recheck the continuous rotation and expansion identities, independently of MoM."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np

from .audit import require
from .repeated import field,package
from .star_cases import CASES
from .star_reference import ROOT
from .star_stress import rotate


STORE = ROOT/'star_stress.npz'


def run(collect):
    rows,v = [],{}
    for m in [9,16]:
        batch = [json.loads(s) for s in (ROOT/f'star_stress{m}.jsonl').read_text(encoding='utf8').splitlines()]
        require([x['name'] for x in batch]==(['film'] if m==9 else list(CASES)),'Missing cases')
        for r in batch:
            require(r['degree']==m and r['threads']==1 and r['system']=='linux','Wrong experiment')
            tag = f"{r['name']}-{m}"
            rows.append((tag,r))
            if collect:
                with np.load(Path('scratch')/f'stress-{tag}.npz') as a:
                    v.update({tag+'_'+k:a[k] for k in a.files})
    cpu, = {r['cpu'] for _,r in rows}
    if collect:
        package(STORE,v)
    trial = []
    with np.load(STORE) as data:
        for tag,r in rows:
            def value(k):
                return field(data,tag+'_'+k)
            f = value('field')
            ds = (value('up')-value('down'))/(2*r['step'])
            dr = rotate(f)
            series = []
            for k in ['torque','rotation_flat','rotation','dilation_flat','dilation']:
                ref = ds if k.startswith('dilation') else dr
                error = abs(value(k)-ref).max()/abs(ref).max()
                np.testing.assert_allclose(error,r['errors'][k],rtol=1.e-8,atol=1.e-12)
                series.append(f"{error:.5g}")
            trial.append(f"| {tag} | {r['ghz']:g} | {r['seconds']:.3f} | {r['cpu_s']:.3f} | "
                         f"{r['peak_MiB']:.1f} | {r['residual']['max_trace']:.4g} | "
                         +' | '.join(series)+' |')
    print('\n'.join(trial))
    lines = [
        '# Rotation, scale and the curvature of a loaded surface','',
        'Test [the analytical shape formulas](RADIUS.md) before applying them',
        'to flat triangles. The [Maxwell expansions](STAR_REFERENCE.md) give',
        'the full exterior traces. No triangle current or fitted curvature enters',
        'this test. Use the peak of each derivative over all tested directions',
        'and polarizations as its own amplitude scale.',
        '',
        '## Two changes with independent predictions','',
        'For rotation about the monostatic look r through the center c, take',
        'w = r × (x − c). The radar direction does not change. The incident',
        'and receiving polarizations in the body frame rotate through the',
        'opposite angle. The derivatives of V and H are −H and V. Hence',
        '',
        '~~~text',
        'D = [ 0  1 ; −1  0 ]',
        'F′ = Dᵀ F + F D',
        '   = k² ∫ w·T_air n dS / (4π).',
        '~~~','',
        'The full stress gives the torque column. Its symmetry makes its angular',
        'momentum flux conserved. For dilation take w = x − c. Independently',
        'rerun both boundary problems at fractional size changes ±2e−5 and form',
        'a centered difference. Wavenumber, center, constitutive properties and',
        'incident amplitude stay fixed.',
        '',
        'For each motion the normal formula uses (w·n) times the jump in normal',
        'stress. On a scalar impedance boundary with normalized impedance z add',
        'j z Jᵦ·(2S − tr(S) I) Jₐ / k to the exterior normal stress, where S is',
        'the surface derivative of the normal. Evaluate S by two centered',
        'differences of the analytic normal and position. The flat columns omit',
        'this term, which vanishes for a sphere, PEC and transmission media.',
        '',
        '## Results','',
        f'{cpu}, Linux x64 under shared load, one low-priority thread per process.',
        'Wall and CPU seconds include all three expansion solves, moment',
        'evaluation and saving the fields. MiB is peak RSS. Suffix is degree.',
        'Trace is maximum boundary discrepancy in units of incident field.',
        'Every derivative error is the largest absolute complex difference',
        'divided by the independent derivative peak. This is a test of the',
        'formula on smooth bodies. It gives no error bound near a corner.',
        '',
        '| Case | GHz | Wall s | CPU s | MiB | Trace | Torque | Rotation flat | Rotation | Dilation flat | Dilation |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*trial,'',
        '## Reproduce','',
        '[Pilot](star_stress9.jsonl), [full study](star_stress16.jsonl),',
        '[fields and derivatives](star_stress.npz). Run `python -m checks.star_stress_report`',
        'to rescore offline. From tools/FULL_WAVE use',
        '',
        '~~~bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch',
        'python -m unittest checks.test_star_stress',
        'nice -n 19 python -m checks.star_stress film --degree 9 >results/star_stress9.jsonl',
        '(',
        '  for name in '+' '.join(CASES)+'; do',
        '    nice -n 19 python -m checks.star_stress "$name" --degree 16 || exit',
        '  done',
        ') >results/star_stress16.jsonl',
        'python -m checks.star_stress_report --collect',
        '~~~','',
    ]
    (ROOT/'STAR_STRESS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    run(**vars(p.parse_args()))
