"""Summarize complete four-polarization fields against pair translation series."""
from pathlib import Path
import sys
from .rocket_report import read


def main(files):
    control = read('results/gaps_control.jsonl')
    earlier = read('results/gaps_standard.jsonl')
    rows = { (r['kind'],r['mm'],r['shape']): r for r in earlier }
    for f in files:
        for r in read(f):
            rows[r['kind'],r['mm'],r['shape']] = r
    [(cpu,os)] = {(r['cpu'],r['system']) for r in [*control,*rows.values()]}
    times = sorted({r['threads'] for r in rows.values()})
    if len(times)!=1:
        raise ValueError("Use one thread count for the production solves")
    lookup = {(r['kind'],r['mm']):r for r in control}
    with Path('results/GAPS.md').open('w',encoding='utf-8') as out:
        def line(v=''):
            print(v,file=out)
        line('# Narrow gaps with four polarizations')
        line()
        line(f'{os.capitalize()} x64, {cpu}, {times[0]} threads per production solve and one per '
             'multipole control. Some ring timings overlap tests on another thread. '
             'Each new process computes a matched pair of spheres on the original directions. '
             'The exact targets have smooth spheres. The triangular and ring inputs are faceted. '
             'Their rotations are fixed before meshing. See `checks/gaps.py` for the geometry and material values.')
        line()
        line('## Independent multipole control')
        line()
        line('Compare the lower degree to the higher degree. Time covers the higher one. '
             'The high-water mark includes both. These differences measure stability of the reference.')
        line()
        line('| Kind | Gap mm | Degrees | s | MiB | Worst dB | Weak finite dB | Complex / peak |')
        line('|:---|---:|:---|---:|---:|---:|---:|---:|')
        for r in control:
            line(f"| {r['kind']} | {r['mm']:g} | {r['degrees'][0]} to {r['degrees'][1]} | "
                 f"{r['seconds']:.2f} | {r['peak_MiB']:.1f} | {r['worst_dB']:.5g} | "
                 f"{r['weak_finite_max']:.5g} | {r['relative_complex_peak']:.3g} |")
        line()
        line('## Three-dimensional solutions')
        line()
        line('The scoring floor is 40 dB below peak. The weak column counts every sample below '
             'that floor. The last dB column omits mathematical nulls, with their absolute field '
             'leakage given in meters in the JSON records.')
        line()
        line('| Kind | Gap mm | Input | Currents | s | MiB | Scored | Within 1 dB | >3 dB | Worst dB | Weak | Weak finite dB | Complex / peak |')
        line('|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
        refused,misses = [],[]
        for (kind,gap,style),r in sorted(rows.items()):
            tag = f"{kind} {gap:g} mm {style}"
            if r['case']=='refused':
                refused.append(f"* {tag} refused. {r['reason']}")
                continue
            c = lookup[kind,gap]
            if r['degrees']!=c['degrees'] or r['ghz']!=c['ghz']:
                raise ValueError("Mismatched control")
            line(f"| {kind} | {gap:g} | {style} | {r['details']['dof']} | {r['seconds']:.2f} | "
                 f"{r['peak_MiB']:.1f} | {r['above_floor']} | {r['pct_1dB']:.2f}% | "
                 f"{r['over_3dB']} | {r['worst_dB']:.4f} | {r['looks']-r['above_floor']} | "
                 f"{r['weak_finite_max']:.4f} | {r['relative_complex_peak']:.5f} |")
            for a,e,ch,db,weak in r['misses']:
                misses.append(f"* {tag}, ({a:g}°, {e:g}°) {ch} {db:+.3f} dB"+(" (weak)" if weak else ""))
        line()
        line('### Refusals and finite errors over 3 dB')
        line()
        for v in refused+misses or ['None.']:
            line(v)
        line()
        line('The earlier unstructured mesher without local clearance grading refused the closest '
             'gap for all four materials. See `results/gaps_standard.jsonl`. It detected a mesh '
             'intersection and emitted no field. The ring algorithm independently preserves the '
             'points of both meridians.')
        line()
        line('Use each kind, gap and upper degree in the control table. Set the thread variables '
             'to one for the control and four for both production commands. Substitute KIND, MM and D.')
        line()
        line('~~~text')
        line('python -m checks.gaps KIND MM --prepare --degree D')
        line('python -m checks.gaps KIND MM --shape ico'+('' if files else ' --options \'{"gap_refine":false}\''))
        line('python -m checks.gaps KIND MM --shape rings')
        line(' '.join(['python -m checks.gap_report',*files]))
        line('~~~')


if __name__=='__main__':
    main(sys.argv[1:])
