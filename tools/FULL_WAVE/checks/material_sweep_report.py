"""Summarize direct and reduced material sweeps on the same solver meshes."""
from argparse import ArgumentParser
from pathlib import Path

from .rocket_report import read
from .spectrum_report import key


def label(r):
    return f"{r['name']} {r['options']['minimum']}"


def write(files):
    all_rows = [r for path in files for r in read(path)]
    assert all((d['system'],d['cpu'],d['threads'])==('linux',all_rows[0]['cpu'],4) for d in all_rows)
    rows = [r for r in all_rows if r['case']=='spectrum']
    base = {key(r):r for r in rows if r['method']=='direct'}
    out = ['# Material sweeps over complete grids','',
        f"Linux x64, {all_rows[0]['cpu']} with a four-core quota, four native and BLAS threads. "
        'Use a fresh process for each sweep. Measure elapsed and CPU seconds from entry to '
        'return of the public solve, including geometry processing and all direct fallbacks. '
        'MiB is the peak resident memory through the comparisons. Brief one-thread '
        'report and geometry checks shared the host during the series. The numeric suffix is '
        'the requested minimum resolution. These deliberately small meshes stress the '
        'interpolator. Treat physical error separately.','',
        'Use evenly spaced frequencies from 0.60 to 0.64 GHz, shuffled before the solve. '
        'Use a complete azimuth circle at 23° elevation except for wall-csv at 16°. '
        'Direct evaluates all samples up to symmetry on the shared band mesh. Joint-api '
        'enables checked frequency and angle interpolation. Frequency uses only the former. '
        'A diagnostic or a failed check can force direct evaluation. A mesh coarser than '
        'survey retains a warning even where the interpolation passes.','',
        '## Models','',
        'See [the geometry and tables](../checks/band_models.py) and '
        '[the scalar laws](../checks/band_poles.py). The simple sphere radius is 0.1 m. '
        'Wall uses 100 + 15j Ω. Hard uses 1 + 320j Ω. Resin, magnetic and lossless use '
        'uniform bulk media. Shell applies a 10 mm magnetic layer to a 90 mm radius metal '
        'core. Bulk-csv is a dielectric and magnetic sphere with a tabulated law. Wall-csv '
        'uses a tabulated impedance on a rotated, translated, asymmetric body. Film is '
        'bistatic on a rotated open rectangle with 72 + 9j Ω sheet impedance. The transmitter '
        'is at 25° azimuth and 42° elevation. Both tables change slope at 0.62 GHz.','',
        '## Work and changes from the direct calculation','',
        'The grid counts azimuths and frequencies. Compare all four complex channels. '
        'Normalize the largest complex change ΔF separately at every frequency. Use the '
        'same peak to classify reference amplitudes through −40 dB, below it and under '
        '10⁻¹² of peak. Report the last group as absolute leakage in meters. Holdout '
        'and order tests are described in [METHOD.md](../METHOD.md). The direct row is '
        'the control in these two tables.','',
        '| Model | Method | Grid | Currents | Meshes | Bands | Direct frequencies | s | CPU s | MiB | Speed | ΔF / peak | Worst dB | Weak dB | Leak m |',
        '|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        control = base[key(r)]
        p = r['policy']
        if p.get('direct_reason'):
            assert r['solved']==r['nfreq']
        if r['name'].endswith('csv') and r['nfreq']%2:
            assert p['internal_knots']==1
            assert min(abs(x-620.) for x in r['direct_mhz'])<1.e-8
        assert r['solved']+len(r['skipped'])==r['nfreq']
        assert control['dof']==r['dof']
        d = r['difference']
        n = r['dof']
        unknowns = str(min(n))+(f'–{max(n)}' if len(n)>1 else '')
        out.append(f"| {label(r)} | {r['method']} | {r['count']} × {r['nfreq']} | {unknowns} | "
            f"{r['meshes']} | {r['bands']} | {r['solved']} | {r['wall_s']:.3f} | {r['cpu_s']:.3f} | "
            f"{r['peak_MiB']:.1f} | {control['wall_s']/r['wall_s']:.2f}× | {d['peak_relative']:.3g} | "
            f"{d['worst_dB']:.4g} | {d['weak_worst_dB']:.4g} | {d['leak_m']:.3g} |")
    out += ['','Bands count attempted fits. Holdout and order are zero when no fit was tried. '
            'Counts include every value, with the same weak and zero exclusions as above.','',
            '| Model | Method | Through | Within 1 dB | >3 | Weak | Weak >3 | Nulls | Residual | Holdout | Order | Direct reason or failed check |',
            '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|']
    for r in rows:
        d = r['difference']
        reason = r['policy'].get('direct_reason') or ' / '.join(r['reasons']) or '–'
        out.append(f"| {label(r)} | {r['method']} | {d['main']:,} | {d['pct_1dB']:.4f}% | {d['above_3dB']} | "
            f"{d['weak']:,} | {d['weak_over_3dB']} | {d['zero']:,} | {r['max_projected']:.3g} | "
            f"{r['held']:.3g} | {r['order_change']:.3g} | {reason} |")
    out += ['','## Spheres against exact series','',
            'Use two copies of the backscatter amplitude and two exact cross-polar zeros. '
            'Evaluate the smooth sphere independently at every frequency, including those '
            'omitted by the solver. Errors include modeling a smooth surface with flat facets, '
            'discretization and algebraic errors. No external field is used for the two '
            'nonspherical bodies.','',
            '| Model | Method | Through | Within 1 dB | >3 | Worst dB | MHz | Azimuth | Channel | ΔF / peak | Cross m |',
            '|:---|:---|---:|---:|---:|---:|---:|---:|:---|---:|---:|']
    for r in rows:
        a = r.get('series')
        if a:
            b = a['worst']
            out.append(f"| {label(r)} | {r['method']} | {a['main']:,} | {a['pct_1dB']:.3f}% | "
                       f"{a['above_3dB']} | {a['worst_dB']:.5g} | {1.e3*b['ghz']:.6g} | {b['az']:.5g}° | "
                       f"{b['channel']} | {a['peak_relative']:.4g} | {a['leak_m']:.3g} |")
    out += ['','## Diagnostics','']
    for r in all_rows:
        if r['case']=='refused':
            out.append(f"* {label(r)} {r['method']} stopped at {r['seconds']:.3f} s, "
                       f"{r['peak_MiB']:.1f} MiB. {r['reason']}")
        else:
            for msg in r['alerts']:
                out.append(f"* {label(r)} {r['method']} — {msg}")
    out += ['','## Reproduce in tools/FULL_WAVE','',
        'Run direct before the other methods. The last command regenerates the tables '
        'from the records alone. They include all direct frequencies in MHz, original '
        'indices of skipped frequencies and the worst coordinates.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for file in files:
        out.append('(')
        for r in read(file):
            opts = r['options']
            out.append(f"  python -m checks.spectrum {r['name']} {r['method']} --count {r['count']} "
                       f"--nfreq {r['nfreq']} --minimum {opts['minimum']} --quality {opts['quality']} "
                       f"--tolerance {opts.get('frequency_tolerance',.0002)} || exit")
        out.append(') >'+file)
    out += ['python -m checks.material_sweep_report '+' '.join(files),'~~~','']
    Path('results/MATERIAL_SWEEPS.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(p.parse_args().files)
