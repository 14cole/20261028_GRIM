"""Summarize same-mesh angular and spectral comparisons and series controls."""
from argparse import ArgumentParser
from pathlib import Path
from .rocket_report import read


def key(r):
    return r['name'],r['count'],r['nfreq'],r['options']['quality'],r['options']['minimum']


def label(r):
    n = r['options']['minimum']
    return r['name']+' '+str(n) if r['name'] in ('pole','wide') else r['name']


def write(files):
    data = [r for file in files for r in read(file)]
    rows = [r for r in data if r['case']=='spectrum']
    assert all(r['threads']==4 and r['cpu']==rows[0]['cpu'] for r in data)
    controls = {key(r):r for r in rows if r['method']=='direct'}
    out = ['# Many frequencies and directions in one call','',
           f"Linux x64, {rows[0]['cpu']}, four-core quota with four native and BLAS "
           'threads. Each call starts in a separate process and uses dense factors. '
           'Elapsed and CPU seconds cover the solve including mesh preparation. '
           'Process peak RSS includes scoring against the saved direct fields. '
           'Measurements on this shared host fluctuate. The examples measure '
           'interpolation on relatively small metal bodies. A faster field '
           'calculation need not save much time when matrix assembly dominates.','',
           'Use a full azimuth circle and the four complex channels. Shuffle the '
           'input frequencies to test order restoration. The asymmetric shape has '
           'a displaced vertex, a rigid rotation and a translation. Varying uses '
           'that shape at higher frequencies. The bistatic test has a fixed '
           'transmitter. See [the construction](../checks/surface_angles.py). '
           'Pole and wide sweep the same 0.1 m radius sphere through the vicinity '
           'of the [spurious electric-equation pole](PROBES.md). Use a magnetic '
           'share of 0.03 for the combined equation. Numerical suffixes after the '
           'sphere band names give the requested minimum mesh resolution. Runs '
           'at 110 use survey settings. Runs at 700 and above use standard settings. '
           'The nonspherical examples use survey and 110. These intentionally '
           'small meshes exercise interpolation and fallback. These runs predate '
           'the warning for a custom target coarser than survey. See [the two '
           'worst disagreements](BAND_DETAIL.md) for the effect on actual fields.','',
           '## Methods','',
           '* Direct solves every frequency and direction up to symmetry, using '
           'a common mesh sized at the highest frequency of each eligible band.',
           '* Angular and frequency each enable one checked reduction on that same mesh.',
           '* Joint is the trial with both reductions and the ordinary angular '
           'thresholds. Joint-api uses the public path with extra angular checks.',
           '* Native uses separate frequency sizing and angular checks. Separate '
           'uses separate sizing and frequency checks. Their changes may include '
           'a different current discretization.','',
           '## Resource use and accuracy','',
           'The directions column counts independent grid points passed to the field evaluator '
           'across directly solved frequencies. Meshes counts actual builds. '
           'Check the speed ratio against the direct row, including the extra work '
           'of any fallback. ΔF is the largest complex change normalized by that '
           'frequency’s peak. Worst and weak compare magnitudes through and below '
           'the −40 dB control floor. Split numerical zeros below 10⁻¹² of the '
           'control peak into their own leakage statistic. Direct rows are '
           'controls and have no physical error estimate except on the sphere.','',
           '| Shape | Method | GHz | Grid | Solved | Meshes | Currents | Directions | Wall s | CPU s | MiB | Ratio | ΔF | Worst dB | Weak worst dB | Leak m |',
           '|:---|:---|:---|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        a = r['difference']
        lo,hi = r['limits']
        n = r['dof']
        base = controls[key(r)]
        assert r['limits']==base['limits']
        if r['method'] not in ('native','separate'):
            assert n==base['dof']
        size = f"{min(n):,}" if len(n)==1 else f"{min(n):,}–{max(n):,}"
        out.append(f"| {label(r)} | {r['method']} | {lo:g}–{hi:g} | {r['count']:,} × {r['nfreq']} | "
            f"{r['solved']} | {r['meshes']} | {size} | {r['directions']:,} | {r['wall_s']:.3f} | "
            f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {base['wall_s']/r['wall_s']:.2f}× | "
            f"{a['peak_relative']:.3g} | {a['worst_dB']:.5g} | {a['weak_worst_dB']:.5g} | {a['leak_m']:.3g} |")
    out.extend(['','## Checks and exceptions','',
           'Holdout and order change are maxima relative to the larger of the local '
           'amplitude and 0.0001 times the sampled peak. For magnitude error counts '
           'use the direct reference in every bin. The last columns show whether '
           'a check triggered a direct fallback. If the mesh changes or a solve '
           'warns, the frequency checks are skipped and show zero.','',
           '| Shape | Method | Main | Within 1 dB | Main >3 | Weak | Weak >3 | Zeros | Frequency holdout | Order change | Angle holdout | Angle retries | Frequency fallback |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|'])
    for r in rows:
        a = r['difference']
        reason = ' / '.join(r['reasons']) or '–'
        out.append(f"| {label(r)} | {r['method']} | {a['main']:,} | {a['pct_1dB']:.4f}% | "
            f"{a['above_3dB']} | {a['weak']:,} | {a['weak_over_3dB']} | {a['zero']:,} | "
            f"{r['held']:.3g} | {r['order_change']:.3g} | {r['angle_held']:.3g} | "
            f"{r['angle_fallbacks']}/{r['angular']} | {reason} |")
    out.append('')
    for r in data:
        if r['case']=='refused':
            out.append(f"* {label(r)} {r['method']} refused in {r['seconds']:.2f} s at "
                       f"{r['peak_MiB']:.1f} MiB. {r['reason']}")
        else:
            for s,n in r['alerts'].items():
                out.append(f"* {label(r)} {r['method']} ({n}) — {s}")
    sphere = [r for r in rows if r['series']]
    if sphere:
        out += ['','## Sphere against the exact series','',
            'Compute the PEC series at each actual frequency. Both copolar '
            'amplitudes equal the backscatter amplitude. Both cross channels '
            'are true zeros. Include facet and discretization error.','',
            '| Band | Method | Copolar samples | Within 1 dB | >3 dB | Worst dB | GHz | Azimuth | Channel | ΔF / peak | Cross m |',
            '|:---|:---|---:|---:|---:|---:|---:|---:|:---|---:|---:|']
        for r in sphere:
            a = r['series']
            b = a['worst']
            out.append(f"| {label(r)} | {r['method']} | {a['main']:,} | {a['pct_1dB']:.4f}% | "
               f"{a['above_3dB']} | {a['worst_dB']:.5g} | {b['ghz']:.7g} | {b['az']:.4g} | "
               f"{b['channel']} | {a['peak_relative']:.4g} | {a['leak_m']:.4g} |")
    out.extend(['','## Reproduce from tools/FULL_WAVE','',
        'Run the direct case first for each target. The final command regenerates '
        'this report from the committed records. Those records include the worst '
        'sample coordinates, residuals and timings by stage.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4'])
    for file in files:
        out.append('(')
        for r in read(file):
            opts = r['options']
            cmd = (f"  python -m checks.spectrum {r['name']} {r['method']} --count {r['count']} "
                   f"--nfreq {r['nfreq']} --minimum {opts['minimum']} --quality {opts['quality']}")
            if 'frequency_tolerance' in opts:
                cmd += f" --tolerance {opts['frequency_tolerance']:g}"
            out.append(cmd+' || exit')
        out.append(') >'+file)
    out.extend(['python -m checks.spectrum_report '+' '.join(files),'~~~',''])
    Path('results/SPECTRUM.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(**vars(p.parse_args()))
