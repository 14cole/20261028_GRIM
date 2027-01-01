"""Rank and elapsed cost of the direct and interpolated physical strip branches."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median

import numpy as np

from .large_pec import collect, load
from .inverse_report import command
from .rocket_report import read
from .rocket_suite import detail
from .strip_basis import METHODS

ROOT = Path('results')
CSV = 'strip_fields.csv'
BATCH = ROOT/'strip_profile.jsonl'
TESTS = ROOT/'strip_replay.jsonl'


def key(r):
    return Path(r['save'] or r['archive']).stem.split('-rocket-')[0]


def repeat(r):
    flags = '--old ' if r['old'] else ''
    if r['archive']:
        flags += '--save-panels '+r['archive']+' '
    flags += '--compressor '+r['compressor']+' '
    return command(r).replace('checks.legacy_measure ', 'checks.strip_profile '+flags)


def profiles(jobs, store):
    first = jobs[0]
    records = {key(r): r for r in jobs if r['case'] == 'production'}
    assert len(records) == len(jobs)
    assert all((r['system'], r['cpu'], r['threads'], r['ghz']) ==
               ('linux', first['cpu'], 4, 4.) for r in jobs)
    retained = {k:r for k,r in records.items() if r['save']}
    if store and retained:
        collect(retained, CSV)
    text = ['# Cost of compressing individual strips', '',
            f'Linux on {first["cpu"]} with four active cores, four BLAS and native workers. '
            'The 100 inch finned target at 4 GHz and 360 equatorial azimuths. '
            'PEC has a combined-field boundary on the current survey mesh. '
            'The 100 + 15j Ω skin uses the historical survey mesh, both currents and '
            'a 0.03 inverse with full current correction. Compare complex amplitudes '
            'to [the same mesh PEC solution](CURRENT.md) or '
            '[the same mesh impedance solution by dense LU](INVERSE.md). '
            'These differences do not measure physical error. '
            'Score VV and HH separately at every angle using their joint peak and '
            'a −40 dB floor, with ΔF divided by peak. '
            'The first two profiling runs retained the input matrices and the '
            'measured co-polarized error summaries. Their option parser consumed '
            'the field filename as a directory for the panels. They have no saved '
            'cross-polarized values. The repeat commands give that directory '
            'explicitly and the parser now requires whole option names.'+
            (' Check [all channels in the separate replays](strip_fields.csv), '
             'including symmetry zeros.' if retained else ''), '',
            'Fresh process per sweep. End-to-end wall time includes the extra copies '
            'to archive the matrix inputs in the first run of each type. '
            'Peak RSS covers the whole process. Use the wall time of rank selection '
            'itself to study the cost of each branch.', '',
            '| Job | Solver | Currents | Wall s | MiB | Search s | Factor s | Worst dB | Weak dB | ΔF | Cross m |',
            '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    profiles = []
    for name, r in records.items():
        cross = '–'
        if name in retained:
            values = load(name, CSV)
            if r['model']:
                control = load('disk-4', 'inverse_fields.csv')
            else:
                control = load('coarse-4', 'current_fields.csv')
            score = detail(values[:, :2], control[:, :2])
            for k in ('worst_dB', 'weak_worst_dB', 'relative_complex_peak'):
                np.testing.assert_allclose(score[k], r[k], atol=1.e-12)
            cross = f"{abs(values[:, 2:]).max():.3g}"
        panels = r['panels']
        time = sum(p['wall_s'] for p in panels)
        d = r['details']
        text.append(f"| {name} | {r['compressor']} | {d['dof']:,} | {r['seconds']:.2f} | "
                    f"{r['peak_MiB']:.1f} | {time:.2f} | {d['times']['factor']:.2f} | "
                    f"{r['worst_dB']:.5g} | {r['weak_worst_dB']:.5g} | "
                    f"{r['relative_complex_peak']:.4g} | {cross} |")
        for stage in ('exact', 'folded'):
            for decision, pred in [('kept', lambda k: k > 0), ('failed', lambda k: k == 0),
                                   ('skipped', lambda k: k < 0)]:
                group = [p for p in panels if p['stage'] == stage and pred(p['rank'])]
                if not group:
                    continue
                def total(metric):
                    return sum(p[metric] for p in group)
                size = sum(p['cols']*p['lifted']*8 for p in group)
                profiles.append(f"| {name} | {stage} | {decision} | {len(group)} | "
                                f"{size/1.e6:.2f} | {total('bytes')/1.e6:.2f} | {total('stored')/1.e6:.2f} | "
                                f"{total('wall_s'):.3f} | {total('cpu_s'):.3f} | "
                                f"{max(p['bound'] for p in group):.4g} |")
    text += ['', '## Where the time went', '',
             'Exact denotes a materialized rectangle, including any expanded '
             'interpolant. Folded denotes a smaller matrix after factoring out '
             'a common orthonormal basis. A failed search reached its work limit. '
             'A skipped one never attempted a search. Failed or skipped folded '
             'searches leave storage decisions to a later stage. Stored counts '
             'only arrays returned directly from each function. Hence a folded '
             'row without a result has zero stored bytes and its possible expanded '
             'retry is counted separately. MB are decimal. Wall and CPU measure '
             'only the range searches, excluding copying for the experiment, '
             'lifting, disk operations and independent field scoring. Bound is the '
             'largest relative residual estimate on a returned factor.', '',
             '| Job | Type | Outcome | Count | Full MB | Searched MB | Stored MB | Wall s | CPU s | Bound |',
             '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|', *profiles, '']
    return text


def replay(jobs, rows):
    cpu = jobs[0]['cpu']
    assert all((r['system'], r['cpu'], r['threads']) == ('linux', cpu, 4) for r in rows)
    names = {r['archive']: key(r) for r in jobs if r['archive']}
    assert set(r['archive'] for r in rows) == set(names)
    text = ['## Alternatives on the same input matrices', '',
            'For each source and each branch, take up to four of the most expensive '
            'searches by CPU, allowing at most two per integer aspect ratio and outcome. '
            'Replay in forward and reverse method order in one process. '
            'A trial that declines or misses the tolerance falls back to the ordinary '
            'algorithm. Wall and CPU times include the fallback. They exclude the '
            'independent double-precision check of every stored product. '
            'Report sums of per-panel medians and maximum RSS through each measured '
            'call, including previous comparisons in this process. MB counts both '
            'factors before any final multiplication by the physical basis. '
            'The score is the largest full relative Frobenius error over both orders. '
            'A dense return counts its full size, zero error and zero retained rank. '
            'Orthogonality is ‖QᴴQ − I‖F divided by the square root of the rank.', '',
            '* current uses successive signed sketches of the full residual. '
            'id tries the protected row interpolation used in recompressing stacks.',
            '* gram computes the left singular space from the smaller full Gram '
            'matrix in double precision. sample uses the Gram matrix of a signed '
            'sketch. wide allows more columns in the sketch.',
            '* hash uses the ordinary range finder on the sketch. finish allows '
            'additional range iterations on the full residual of sample. '
            'All these methods test the entire rectangle before accepting a result.', '',
            '| Job | Stage | Method | Attempts | Accepted | Extended | Wall s | CPU s | MiB | Rank sum | MB | Relative | Orthogonality |',
            '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for source, job in names.items():
        for stage in ('exact', 'folded'):
            base = [r for r in rows if r['archive'] == source and r['stage'] == stage]
            if not base:
                continue
            panels = sorted(set(r['panel'] for r in base))
            for method in METHODS:
                runs = [r for r in base if r['variant'] == method]
                assert len(runs) == len(panels)*2
                assert all(r['bound'] <= r['tolerance'] and r['relative'] <= 1.04*r['tolerance']
                           for r in runs)
                def total(metric):
                    return sum(median(r[metric] for r in runs if r['panel'] == p) for p in panels)
                extended = sum(r['internal'].get('status') == 'extended' for r in runs)
                accepted = sum(not r['fallback'] for r in runs) if method != 'current' else '–'
                text.append(f"| {job} | {stage} | {method} | {len(runs)} | {accepted} | {extended} | "
                            f"{total('wall_s'):.4f} | {total('cpu_s'):.4f} | "
                            f"{max(r['peak_during_MiB'] for r in runs):.1f} | {total('rank'):g} | "
                            f"{total('storage')/1.e6:.2f} | {max(r['relative'] for r in runs):.4g} | "
                            f"{max(r['orth'] for r in runs):.4g} |")
    return text + ['']


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--collect', action='store_true')
    p.add_argument('--profile-only', action='store_true')
    p.add_argument('--whole', type=Path)
    args = p.parse_args()
    jobs = read(BATCH)
    extra = read(args.whole) if args.whole else []
    lines = profiles(jobs+extra, args.collect)
    if not args.profile_only:
        lines += replay(jobs, read(TESTS))
    lines += ['## Repeat in tools/FULL_WAVE', '',
              'The final command without `--collect` uses committed data.', '',
              '~~~bash', 'mkdir -p scratch', 'export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
              'python -c "import numpy as np; from checks.large_pec import load; '
              "np.save('scratch/current-coarse-rocket-4.npy',load('coarse-4','current_fields.csv')); "
              "np.save('scratch/inverse-disk-rocket-4.npy',load('disk-4','inverse_fields.csv'))\"",
              '(', *['  '+repeat(r)+' || exit' for r in jobs], ') >'+str(BATCH),
              f'python -m checks.strip_replay {BATCH} --count 4 --cycles 2 >{TESTS}',
              *(['(', *['  '+repeat(r)+' || exit' for r in extra], ') >'+str(args.whole)] if extra else []),
              'python -m checks.strip_report --collect'+(' --whole '+str(args.whole) if extra else ''), '~~~', '']
    (ROOT/'STRIPS.md').write_text('\n'.join(lines), encoding='utf8')


if __name__ == '__main__':
    main()
