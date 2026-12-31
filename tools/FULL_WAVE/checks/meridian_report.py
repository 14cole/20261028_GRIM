"""Emit meridian controls, all weak counts and every over-1 dB sample."""
from pathlib import Path
import sys
from .rocket_report import read


def main(files):
    control = {v['name']:v for v in read('results/ghost_control.jsonl') if v['case']=='ghost_ref'}
    series = [v for name in files for v in read(name) if v['case']!='unavailable']
    hardware = {(v['system'],v['cpu'],v['threads']) for v in [*control.values(),*series]}
    if len(hardware)!=1:
        raise ValueError("Specify one platform and thread count")
    os,cpu,nt = hardware.pop()
    path = Path('results/MERIDIANS.md')
    with path.open('w',encoding='utf-8') as out:
        def write(s=''):
            print(s,file=out)
        write('# Independent meridian controls')
        write()
        write(f'{os.capitalize()} x64, {cpu}, {nt} thread per process. '
              'The divided control and a short unit test overlapped part of the first sequence. '
              'The fine runs shared the four-core host with a large sweep, geometry checks '
              'and short benchmark jobs. Their timings include scheduling delays. '
              'Each row compares complex VV and HH fields on the same polar angles with a common peak. '
              'The two weak columns include samples more than 40 dB below the reference peak. '
              'The 3-D solver used a polygonal approximation and detected its rotational symmetry.')
        write()
        write('## Reference stability')
        write()
        write('GHOST used its own meridian formulation and the analytic profile. '
              'Compare the coarser meridian run with the finer one. '
              'Seconds cover the finer call. Peak memory includes both calls in the same process. '
              'These differences test the reference discretization. They cannot bound systematic errors.')
        write()
        write('| Target | GHz | Coarse to fine | s | MiB | Worst dB | Weak worst dB | Complex / peak |')
        write('|:---|---:|:---|---:|---:|---:|---:|---:|')
        for key,r in control.items():
            write(f"| {key} | {r['ghz']:g} | {r['panels']//2} to {r['panels']} | {r['seconds']:.2f} | "
                  f"{r['peak_MiB']:.1f} | {r['worst_dB']:.4f} | {r['weak_worst_dB']:.4f} | "
                  f"{r['relative_complex_peak']:.4g} |")
        write()
        write('## FULL_WAVE versus GHOST')
        write()
        write('| Target | Profile | Currents | s | MiB | Scored | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 dB | Weak worst dB | Complex / peak |')
        write('|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
        failed,misses = [],[]
        for r in series:
            k = r['name']
            opt = r['options']
            label = opt.get('quality','standard')
            c = control[k]
            if any(c[u]!=r[u] for u in ('step','panels','ghz')):
                raise ValueError("Control and test data do not have the same angle grid or panel count")
            if r['case']=='refused':
                failed.append(f"* {k} ({label}) {r['reason']}")
                continue
            write(f"| {k} | {label} | {r['details']['dof']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                  f"{r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | {r['worst_dB']:.4f} | "
                  f"{r['looks']-r['above_floor']} | {r['weak_over_3dB']} | {r['weak_worst_dB']:.4f} | "
                  f"{r['relative_complex_peak']:.4g} |")
            for m in r['misses']:
                misses.append(f"* {k} ({label}), {m['theta']:g}° from +z, {m['channel']}, "
                              f"{m['signed_dB']:+.4f} dB, complex difference {m['delta_m']:.4g} m"
                              + (" (weak)" if m['weak'] else ""))
        write()
        write('Every difference over 1 dB, signed as FULL_WAVE minus GHOST, and any refusals follow.')
        write()
        for line in failed+misses:
            write(line)
        write()
        write('GHOST rejected the additional two-dielectric partition without a conductor. '
              'The divided case has a metal core, two distinct surrounding materials and an annular interface. '
              'The cap ends at the rim. The layer surrounds the whole metal can. '
              'The thin case has no core. See `checks/ghost_compare.py` for dimensions and constitutive values.')
        write()
        write('Reproduce with the thread limits from the README set to one. Run both commands for each '
              'target named in the first table, substituting its name for NAME. The last command uses saved records.')
        write()
        write('~~~text')
        write('python -m checks.ghost_compare NAME --prepare')
        write('python -m checks.ghost_compare NAME --options \'{"threads":1}\'')
        if len(files)>1:
            write('python -m checks.ghost_compare NAME --options \'{"threads":1,"quality":"fine"}\'')
        write('python -m checks.meridian_report '+' '.join(files))
        write('~~~')


if __name__=='__main__':
    main(sys.argv[1:] or ['results/ghost_standard.jsonl'])
