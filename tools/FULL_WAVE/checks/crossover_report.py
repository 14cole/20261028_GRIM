"""Compare complete computations using identical current bases on multiple bodies."""
from argparse import ArgumentParser
from pathlib import Path
import shlex
from statistics import median
from fullwave.forecast import effective_size,axial_size
from .rocket_report import read


def write(files):
    data = [r for f in files for r in read(f)]
    runs = [r for r in data if r['case']=='crossover']
    assert all(r['threads']==r['options']['threads']==4 and r['cpu']==runs[0]['cpu'] for r in data)
    lines = ['# Dense and axial factor crossover','',
             f"Linux x64, {runs[0]['cpu']}, four-core quota, four native and BLAS threads. "
             'Each row uses a new process with no other solver sharing the host. '
             'Wall and CPU seconds include mesh preparation and the complete sweep. '
             'Peak RSS includes reference loading and scoring.','',
             'Use 360 monostatic azimuths in the equatorial plane for the finned rocket '
             'and at 13° elevation for the two wedges. The first wedge has two mirror '
             'planes. The offset wedge has a shifted nose with two additional vertex '
             'changes. The [shapes and commands](../checks/crossover.py) specify the '
             'exact meshes and solver options. The dense solution on the same mesh is '
             'the algebraic reference. It uses mixed precision with residual checks '
             'where the factor is large enough. None of these tests has known physical '
             'truth. For the separate comparison of discretizations see [MATCHED.md](MATCHED.md).','',
             'Evaluate all four channels. Reference magnitudes below 1e−12 of peak are '
             'reported as numerical zeros. Through-floor measurements include −40 dB '
             'from the reference peak. ΔF / peak measures the largest complex change '
             'among nonzero reference samples. Each weak value is scored separately. '
             'Any changes above 1 dB appear in the JSON records. Speed ratios use the '
             'dense run of the same problem.','',
             '| Shape | GHz | Solver | Currents | Max sector | Effective size | Wall s | CPU s | MiB | Speed | Worst dB | Weak worst dB | ΔF / peak | Zero leak m | Residual |',
             '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    ref = {r['reference']:r for r in runs if r['options']['algorithm']=='dense'}
    for r in runs:
        d = r['details']
        base = ref[r['reference']]
        sizes = d['sizes']
        assert sizes==base['details']['sizes'] and d['target_m']==base['details']['target_m']
        effective = effective_size(sizes)
        lines.append(f"| {r['name']} | {r['ghz']:g} | {d['algorithm']} | {d['dof']:,} | {max(sizes):,} "
                     f"| {effective:,.0f} | {r['wall_s']:.2f} | {r['cpu_s']:.2f} | {r['peak_MiB']:.1f} "
                     f"| {base['wall_s']/r['wall_s']:.3f}× | {r['worst_dB']:.4g} | {r['weak_worst_dB']:.4g} "
                     f"| {r['relative_complex_peak']:.4g} | {r['leakage_m']:.3g} | {d['relative_residual']:.4g} |")
    lines.extend(['','Effective size is the sum of cubed sector sizes divided by the sum of '
                  'their squares. It compares the scaling of dense factor work with '
                  'assembly. Axial interpolation depends on the distribution of sources '
                  'along the body, and low-rank work depends on the local aspect ratio. '
                  'No single threshold can be exact across platforms.','',
                  '## Automatic choice','',
                  'For these long bodies all symmetry operations leave the long axis '
                  'unchanged. The automatic rule chooses axial from an effective size '
                  'of 6,000, if the largest sector splits into at least four leaves. '
                  'Use the rule in [forecast.py](../fullwave/forecast.py). The rocket and '
                  'offset cases informed the decision. The cutoff was recorded in LOG.md '
                  'before the first mirrored wedge result. Replay both alternatives on '
                  'the held-out wedge without tuning the rule to that shape. The loss '
                  'column gives time above the faster measured run divided by its time. '
                  'The two plan columns show the forecast and actual wall seconds after '
                  'meshing, on the same machine as the rows above. The individual '
                  'preflight cost is a rough guide.','',
                  '| Shape | GHz | Effective size | Rule | Faster | Loss | Dense plan / s | Axial plan / s |',
                  '|:---|---:|---:|:---|:---|---:|---:|---:|'])
    error = []
    for base in ref.values():
        matches = [r for r in runs if r['reference']==base['reference'] and r['options']['algorithm']=='axial']
        if not matches:
            continue
        other = matches[0]
        sizes = base['details']['sizes']
        # Only the long-to-short ratio and its invariance enter the rule.
        # All these shapes meet the geometry conditions by construction.
        axial = axial_size(sizes,other['options']['leaf_size'])
        picked = other if axial else base
        best = min((base,other),key=lambda r:r['wall_s'])
        gap = picked['wall_s']/best['wall_s']-1.
        line = (f"| {base['name']} | {base['ghz']:g} | {effective_size(sizes):,.0f} | "
                f"{picked['details']['algorithm']} | {best['details']['algorithm']} | {gap:.1%} |")
        for r in base,other:
            d = r['details']
            actual = r['wall_s']-d['mesh_seconds']
            predicted = d['estimated_seconds']
            line += f" {predicted:.1f} / {actual:.1f} |"
            error.append(abs(predicted/actual-1))
        lines.append(line)
    if error:
        lines.extend(['',f"Median absolute time forecast error was {median(error):.1%}, "
                      f"maximum {max(error):.1%}. The original [calibration](FORECAST.md) "
                      'included measurements recorded while other work was running.'])
    lines.extend(['',
                  '## Where time was spent','',
                  'All times below are wall seconds within the same runs above. '
                  'Compression includes recompression during assembly. The factor '
                  'column includes subsequent merges.','',
                  '| Shape | GHz | Solver | Integrated / full | Mesh | Assembly | Reduction | Interpolation | Compression | Factor | Solve |',
                  '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in runs:
        d = r['details']
        t = d['times']
        axial = (d.get('hierarchy') or {}).get('axial',{})
        fraction = f"{axial['integrated_entries']/axial['full_entries']:.3f}" if axial.get('enabled') else '–'
        lines.append(f"| {r['name']} | {r['ghz']:g} | {d['algorithm']} | {fraction} | {d['mesh_seconds']:.2f} | "
                     + ' | '.join(f'{t.get(k,0.):.2f}' for k in
                     ['assembly','reduction','interpolation','compression','factor','solve'])+' |')
    lines.append('')
    for r in data:
        why = [r['reason']] if r['case']=='refused' else r['details']['alerts']
        if why:
            label = f"{r['name']} {r['ghz']:g} GHz {r['tag']}"
            if r['case']=='refused':
                label += f" refused at {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB"
            lines.append(f"* {label} — "+'. '.join(why))
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
                  '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4'])
    for file in files:
        lines.append('(')
        for r in read(file):
            o = r['options']
            cmd = ['python','-m','checks.crossover',r['name'],str(r['ghz']),o['algorithm'],'--tag',r['tag'],
                   '--leaf',str(o['leaf_size']),'--quality',o['quality']]
            if o['fin_refine']:
                cmd.append('--rims')
            lines.append('  '+shlex.join(cmd)+' || exit')
        lines.append(') >'+file)
    lines.extend(['python -m checks.crossover_report '+' '.join(files),'~~~',''])
    Path('results/CROSSOVER.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(**vars(p.parse_args()))
