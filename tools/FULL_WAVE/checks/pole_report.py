"""Exact-sphere calibration of candidate material interpolation intervals."""
from argparse import ArgumentParser
from pathlib import Path
from .rocket_report import read


def write(files):
    records = [r for f in files for r in read(f)]
    host, = {(r['cpu'],r['threads'],r['system']) for r in records}
    out = ['# Material spectra near poles','',
           'Test the frequency interpolation check by itself, using exact series '
           'instead of a spatial mesh. For each law evaluate a uniform grid from ka = 0.8 to 11.2. '
           'Use 36 orders of the outgoing sphere solution. Check the monostatic complex amplitude '
           'for one linear polarization, identical to the other co-polarized amplitude by symmetry. '
           'The first three targets impose scalar surface impedance in ohms. The others are '
           'homogeneous spheres with the indicated relative ε and μ.','',
           f'{host[2].capitalize()} x64 on {host[0]}, {host[1]} thread on a four-core quota. Each row '
           'uses a new process, including the complete reference and five sweeps. Wall is measured '
           'in seconds and memory is the process peak resident set. The table below reports the '
           'errors for every sweep.','',
           '| Law | Z or ε | μ | Loss scale | Samples | Tolerance | Wall s | MiB |',
           '|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in records:
        z = [f'{complex(*p):g}' for p in r['law']]
        out.append(f"| {r['name']} | {z[0]} | {z[1] if len(z)>1 else '–'} | {r['loss']:.4g} | "
                   f"{r['n']} | {r['tolerance']:.2g} | {r['seconds']:.3f} | {r['peak_MiB']:.1f} |")
    out += ['','## Partition strategies','',
            'Base partitions whenever Δka would exceed 2.4. Index divides this span by '
            '√|εμ| for the solid spheres. Each loss rule also limits Δf/f, relative to the '
            'lower endpoint, by the stated multiple of a loss scale. For bulk material '
            'use the sum of electric and magnetic loss tangents. For impedance use '
            '2 Re(z)/(1 + |z|²) with z normalized to free-space impedance. These are '
            'heuristics. The linewidth of a particular resonance depends on its field '
            'distribution. All variants retain at most 512 samples per candidate interval.','',
            'Use the production degree check and independently solved intermediate samples. '
            'An interval too short for checks, or one that fails a check, costs direct evaluation '
            'at every requested frequency. Suppress all other alarms for this experiment. '
            'Omitted counts only direct evaluations that a successful interpolation would avoid. '
            'Hold is the largest relative discrepancy at a validation sample on an accepted '
            'interval. Actual is the maximum over the complete sweep using an amplitude floor of '
            '10⁻⁴ of the peak. Count dB errors through and below −40 dB separately with a '
            '10⁻¹⁵ numerical floor. Weak worst is zero when there are no weak samples.','',
            '| Law | Rule | Pass / fail bands | Omitted | Hold | Actual | ka at worst relative | >3 | Worst dB | Weak >3 | Weak dB | Check s |',
            '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in records:
        for method,q in r['data'].items():
            out.append(f"| {r['name']} | {method} | {q['accepted']} / {q['rejected']} | "
                       f"{q['omitted']} | {q['max_accepted_hold']:.3g} | {q['worst_relative']:.3g} | "
                       f"{q['x_worst']:.5g} | {q['over_3dB']} | {q['worst_dB']:.4g} | "
                       f"{q['weak_over_3dB']} | {q['weak_worst_dB']:.4g} | {q['check_s']:.3f} |")
    out += ['','## Reproduce','',
            'Run from tools/FULL_WAVE with Bash. The last step only needs the saved results.','',
            '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for f in files:
        out.append('(')
        for r in read(f):
            out.append(f"  python -m checks.band_poles {r['name']} --n {r['n']} --tolerance {r['tolerance']} || exit")
        out.append(') >'+f)
    out += ['python -m checks.pole_report '+' '.join(files),'~~~','']
    Path('results/POLES.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/band_poles.jsonl'])
    write(p.parse_args().files)
