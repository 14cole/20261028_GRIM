"""Report all controls, refusals and weak returns on the supplied awkward meshes."""
from pathlib import Path
from .rocket_report import read


def run():
    controls = read('results/odd_prepare.jsonl')
    trials = read('results/odd_runs.jsonl')
    summary = read('results/odd_all.jsonl')
    scores = {r['name']:r for r in summary}
    valid = {r['name'] for r in trials if r['case']=='challenge'}
    if valid!=set(scores) or len(trials)!=17:
        raise ValueError('Incomplete challenge set')
    systems = {(r['cpu'],r['system'],r['threads']) for r in controls+trials}
    if len(systems)!=1:
        raise ValueError('Need consistent host and BLAS thread count')
    cpu,os,threads = systems.pop()
    with Path('results/CHALLENGE.md').open('w',encoding='utf-8') as out:
        def line(t=''):
            print(t,file=out)
        line('# Geometry challenge')
        line()
        line(f"{os.capitalize()} x64 on {cpu} with {threads} threads. Times and high-water memory are "
             "per process, including the solve, with other experiments running on the shared processor. "
             "Use these runs to evaluate errors and robustness. Each solution uses the STL without manual "
             "repairs, 181 azimuths and four elevations. Only the open can and square plate are explicitly "
             "declared sheets. Only can_in_millimeters uses millimeters. The remaining lengths are meters.")
        line()
        line('Scores use all polarizations for which a control is available. '
             'Treat reference magnitudes below 1e−12 of the joint peak as numerical zeros and report '
             'maximum predicted leakage separately. Weak means more than 40 dB below the same peak. '
             'See [all nonzero misses over 3 dB](challenge_misses.csv). A mesh difference is a '
             'sensitivity check. It cannot establish true scattering error. The controls and solver '
             'diagnostics in odd_prepare.jsonl, odd_runs.jsonl and odd_all.jsonl retain full precision.')
        line()
        line('| Input | GHz | Control | Channels | s | MiB | Through floor | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak worst dB | Zeros | Max leak m | Complex / peak |')
        line('|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
        for r in trials:
            d = scores.get(r['name'])
            if d is None:
                continue
            line(f"| {r['name']} | {r['ghz']:g} | {d['comparison']} | {len(d['channels'])} "
                 f"| {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {d['above_floor']} | {d['pct_1dB']:.2f}% "
                 f"| {d['over_3dB']} | {d['worst_dB']:.4f} | {d['looks']-d['above_floor']} "
                 f"| {d['weak_over_3dB']} | {d['weak_worst_dB']:.4f} | {d['numerical_nulls']} "
                 f"| {d['null_max_m']:.3g} | {d['relative_complex_peak']:.4g} |")
        line()
        line('## Expected refusals and solver warnings')
        line()
        for r in trials:
            if r['case']=='refused':
                line(f"* {r['name']} refused in {r['seconds']:.3f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
            for a in r.get('details',{}).get('alerts',[]):
                line(f"* {r['name']} — {a}")
        line()
        line('## Generating comparison fields')
        line()
        line('The closed can and sphere use the original controls. The open can uses GHOST with a '
             'polarization rotation. The pair of spheres uses independent vector spherical waves. The '
             'two box unions and two fin contacts use independently constructed exteriors from checks/odd.py, '
             'followed by a fine solve. The other plates use the same nominal shape with finer elements. '
             'Times below cover the finer control calls. The stability column gives the maximum VV or HH '
             'change through the floor between two orders, where available. For the remaining finer '
             'controls the only error comparison is with the standard runs above.')
        line()
        line('| Input | Control | s | MiB | Stability dB |')
        line('|:---|:---|---:|---:|---:|')
        for r in controls:
            error = f"{r['worst_dB']:.4g}" if 'worst_dB' in r else '–'
            line(f"| {r['name']} | {r['comparison']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {error} |")
        line()
        if Path('results/mirror_all.jsonl').exists():
            d, = read('results/mirror_all.jsonl')
            control, = read('results/mirror_prep.jsonl')
            trial, = read('results/mirror_run.jsonl')
            line('## Follow-up on the repeated principal moment')
            line()
            line('The table above predates the sixth-moment orientation check. For the intersecting '
                 'boxes the line of sight at 45° lies in a reflection plane. Both cross-polar '
                 'amplitudes should vanish. The earlier finer mesh and the tested mesh both '
                 'leaked there. With the additional alignment check the solver finds that plane, '
                 f"including on the independently constructed exterior. Of {d['looks']} nonzero "
                 f"returns the worst change is {d['worst_dB']:.4f} dB, with {d['over_3dB']} over "
                 f"3 dB. At the {d['numerical_nulls']} geometric zeros the largest computed "
                 f"amplitude is {d['null_max_m']:.4g} m. Same hardware and thread count. The "
                 f"finer reference took {control['seconds']:.2f} s at {control['peak_MiB']:.1f} MiB, "
                 f"the test {trial['seconds']:.2f} s at {trial['peak_MiB']:.1f} MiB. The [repeat "
                 "miss file](mirror_misses.csv) uses the same zero rule.")
            line()
        line('## Reproduce in tools/FULL_WAVE')
        line()
        line('For the original inputs and algorithms use commit 69f7e51. Run the mirror repeat on '
             'the updated branch. Use the same root fixture command in both checkouts.')
        line()
        line('```bash')
        line('export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4')
        line('python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd')
        line('python -m checks.challenge --prepare > results/odd_prepare.jsonl')
        line('python -m checks.challenge --solve > results/odd_runs.jsonl')
        line('python -m checks.challenge > results/odd_all.jsonl')
        line('python -m checks.challenge --prepare boxes_cross --tag mirror > results/mirror_prep.jsonl')
        line('python -m checks.challenge --solve boxes_cross --tag mirror > results/mirror_run.jsonl')
        line('python -m checks.challenge boxes_cross --tag mirror --misses results/mirror_misses.csv > results/mirror_all.jsonl')
        line('python -m checks.challenge_report')
        line('```')


if __name__=='__main__':
    run()
