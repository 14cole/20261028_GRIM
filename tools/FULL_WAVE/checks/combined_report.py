"""End-to-end comparison of isolated algebra and assembly changes on the rocket."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from .combined import cfg
from .large_pec import collect, load
from .rocket_report import read
from .rocket_suite import detail

DATA = Path('results/combined.jsonl')
FIELDS = 'combined_fields.csv'


def key(r):
    return r['kind'], r['quality'], r['ghz']


def repeat(r):
    v = r['changes']
    return (f"  python -m checks.combined {r['kind']} {v['variant']} --ghz {r['ghz']:g} "
            f"--quality {r['quality']} --kernel {v['kernel']} --tile {v['tile']} || exit")


def render(rows):
    first = {key(r):r for r in rows if r['changes']['variant']=='plain'}
    assert len(first)==sum(r['changes']['variant']=='plain' for r in rows)
    cpu, = {r['cpu'] for r in rows}
    lines = ['# Combining the CPU changes in a complete sweep', '',
        f'Linux x64 on {cpu}, four-core quota and four native and BLAS workers. '
        'Sweep all polarizations on the equatorial 360-look cut of the 100 inch rocket. '
        'Wall and process CPU seconds cover meshing, assembly, solution, far fields and '
        'built-in checks. Peak RSS in MiB is through scoring. Each case runs in its own '
        'process. Neither compiler invocation nor loading external controls is timed. '
        'Low-priority geometry checks and smaller calculations shared the same host. '
        'In particular, the last comparisons overlapped GHOST and CPU emulation checks. '
        'Single elapsed times are sensitive to contention even for identical matrices.', '',
        'Use the [public remeshing order](CURRENT.md) for PEC. Skin is the historical '
        '[4 GHz impedance mesh](INVERSE.md) with a 100 + 15j Ω boundary, the '
        'corrected inverse and packed disk storage. The PEC control is the saved axial '
        'solve. Skin uses the same-mesh double factor. **The physical error is unknown.** '
        'Split the VV and HH channels at −40 dB from their control peak. ΔF is the largest '
        'complex change divided by that peak, and cross measures nominal symmetry zeros. '
        'See the [fields](combined_fields.csv) and [raw records](combined.jsonl).', '',
        '* Plain retains the original operator and projection.',
        '* Maps adds column-oriented selection and reuses the last source map.',
        '* Orbits projects all signed maps in one dispatch, including exact checking rows.',
        '* Twins also derives nonlocal magnetic test rows from their electric partners. '
        'Cluster reorders the retained rows by a spatial tree.',
        '* Combined uses maps and orbits, plus twins on skin. Short also tries the '
        'smaller coordinate system for split interactions. The suffix is the '
        '[far-pair kernel](SCATTER.md) and its orbit tile size. Zero selects the full width.', '',
        '| Label | DOF | Wall s | CPU s | MiB | Speed | Band dB | Weak dB | ΔF | Cross m | Residual | Interior |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    stages, changes, alerts, parity = [], [], [], []
    for r in rows:
        name, d, v = r['label'], r['details'], r['changes']
        ref = first[key(r)]
        assert r['system']=='linux' and r['threads']==4 and d['dof']==ref['details']['dof']
        assert r['options']==ref['options']
        x, base = load(name,FIELDS), load(ref['label'],FIELDS)
        assert x.shape==base.shape==(360,4)
        settings, control = cfg(*key(r))
        assert settings==r['options']
        err = detail(x,control)
        diff = detail(x,base)
        for k in ('worst_dB','weak_worst_dB','relative_complex_peak'):
            np.testing.assert_allclose(r[k],err[k],atol=2e-11,rtol=1e-8)
        ratio = ref['wall_s']/r['wall_s']
        lines.append(f"| {name} | {d['dof']:,} | {r['wall_s']:.2f} | {r['cpu_s']:.2f} | "
                     f"{r['peak_MiB']:.1f} | {ratio:.3f}× | {err['worst_dB']:.4g} | "
                     f"{err['weak_worst_dB']:.4g} | {err['relative_complex_peak']:.4g} | "
                     f"{abs(x[:,2:]).max():.3g} | {d['relative_residual']:.3g} | "
                     f"{d['interior']['max_field']:.4g} |")
        t = d['times']
        times = ' | '.join(f"{t.get(k,0.):.3f}" for k in
                           ('assembly','reduction','compression','interpolation','expand','factor','solve'))
        stages.append(f'| {name} | {times} |')
        red = 1.-v['integrated']/v['original'] if v.get('original') else 0.
        changes.append(f"| {name} | {v['source_calls']} | {v['test_calls']} | "
                       f"{v['shortcut']}/{v['rectangles']} | {100*red:.3f}% | "
                       f"{diff['worst_dB']:.5g} | {diff['weak_worst_dB']:.5g} | {abs(x-base).max():.4g} |")
        if 'parity' in v:
            p = v['parity']
            parity.append(f"| {name} | {p['pairs']} | {p['attempts']} | {p['accepted']} | "
                          f"{p['held']} | {p['locked']} | {p['width']} | {p['bound']:.4g} | "
                          f"{p['aligned_s']:.3f} | {p['seconds']:.3f} |")
        alerts.extend(f"* {name}. {alert}" for alert in d['alerts'])
    lines.extend(['', '## Selected phases in seconds', '',
        '| Label | Integrate | Project | Compress | Interpolate | Expand | Factor | Solve |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|', *stages, '',
        '## Work and changes from plain', '',
        'Maps counts selector calls, including cache hits. Pairs gives the rectangles '
        'using signed reuse divided by those using the new projection. Saved entries '
        'covers direct rectangles only and charges supplementary source partners. The '
        'last three columns compare to plain, with absolute meters for the largest '
        'complex change in any channel.', '',
        '| Label | Source maps | Test maps | Pairs | Saved entries | Band dB | Weak dB | Max m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|', *changes,
        *( ['', '## Sharing direct off-diagonal ranges between symmetry sectors', '',
            'All these cases start with Combined. Ordered then changes the permutation '
            'to align electric and magnetic currents and cuts between pairs. '
            'Mates reuses a range between two sectors related by a signed permutation. '
            'Self rotates the paired rows of one sector into sums and differences. '
            'Paired tries both. Energy sorts the smooth right-factor rows by energy '
            'before the coarse inverse chooses a prefix. The accurate operator retains '
            'all rows. Only direct rectangles, including expanded intervals, use this '
            'trial. See the [matrix checks](PARITY.md).', '',
            'Held counts rank or workspace skips. Locked counts exceptional rows '
            'stored directly. Width includes them. Bound is the largest estimated '
            'relative approximation error among accepted trials before disk encoding. '
            'Time the layout and attempted compressions separately. The latter '
            'includes writing accepted pieces. The total cost, including failed '
            'attempts, remaining strips and effects on later factors, is above.', '',
            '| Label | Pairs | Tried | Used | Held | Locked | Width | Bound | Layout s | Trial s |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|', *parity] if parity else []),
        '', '## Alerts', '', *(alerts or ['None.']), '', '## Repeat', '',
        'Use solver and experiment code at `057694d`, Zig 0.13.0 and the full Git checkout. '
        'This revision predates integrating the new selectors and projections. '
        'The isolated pair experiment reads '
        'the earlier kernel version in [SCATTER](SCATTER.md). Omit `--collect` from the '
        'last command for an offline replay.', '',
        '~~~bash', 'export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python -m checks.pair_kernel', '(', *map(repeat, rows), ') >'+str(DATA),
        'python -m checks.combined_report --collect', '~~~', ''])
    return '\n'.join(lines)


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    rows = read(DATA)
    cases = {r['label']:r for r in rows}
    assert len(cases)==len(rows)
    if p.parse_args().collect:
        collect(cases,FIELDS)
    (DATA.parent/'COMBINED.md').write_text(render(rows),encoding='utf8')
