"""Summaries of impedance wall, shell and junction checks."""
from pathlib import Path
from .compact_report import collect


def main():
    series =[(label,collect('wall_'+tag)) for tag,label in
             [('base','Reduced'),('standard','Standard'),('fine','Fine')]]
    cpu = series[0][1][0]['cpu']
    standard = series[1][1]
    assert list(map(lambda p:len(p[1]),series))==[6,6,1]
    text = [
        '# Impedance boundary behind a material shell','',
        f"Linux x64, {cpu}, four-core quota. One native worker and one BLAS thread at "
        "reduced priority. The host also ran a larger solve, affecting wall seconds. "
        "CPU seconds include meshing and field evaluation. Peak RSS is cumulative "
        "within each batch. The reduced run uses a minimum target of 320 with standard "
        "integration. The others use the automatic settings. The surface-wave target "
        "can produce the same mesh in both reduced and standard runs.",'',
        'The impedance boundary has radius 0.06 m. The outer radius is 0.1 m. Use '
        'the radial solution in [embedded.py](../checks/embedded.py), initialized with '
        'the impedance TE and TM conditions on the conductor. The analytic sphere has '
        'zero cross-polar return. The reference co-polar field is independent of '
        'direction. All co-polar samples are therefore in the scored band. Each row '
        'uses VV and HH at 18 azimuths, from 12° to 182° in steps of 10°, at elevations '
        '−15°, 0° and 15°. Report the largest absolute cross-polar field in meters.','',
        '| Case | GHz | Relative ε | Relative μ | Wall Ω | Exact co-polar F, m |',
        '|:---|---:|:---|:---|:---|:---|']
    for r in standard:
        f = complex(r['ref_m'])
        text.append(f"| {r['kind']} | {r['ghz']:g} | {r['eps']} | {r['mu']} | {r['z']} | "
                    f"{f.real:.7g}{f.imag:+.7g}j |")
    text += ['', '| Resolution | Case | Currents | Wall s | CPU s | MiB | Within 1 dB | Worst dB | Max ΔF / peak | Cross m | Max interior |',
             '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for label,rows in series:
        for r in rows:
            assert r['case']=='wall_shell' and r['cpu']==cpu and r['threads']==r['options']['threads']==1
            text.append(f"| {label} | {r['kind']} | {r['dof']:,} | {r['seconds']:.2f} | "
                        f"{r['process_s']:.2f} | {r['peak_MiB']:.1f} | {r['pct_1dB']:.1f}% | "
                        f"{r['worst_dB']:.4f} | {r['relative_complex_peak']:.4g} | "
                        f"{r['cross_m']:.4g} | {r['interior']['max_field']:.4g} |")
    count = sum(r['looks'] for r in standard)
    worst = max(r['worst_dB'] for r in standard)
    error = max(r['relative_complex_peak'] for r in standard)
    text += ['',f"The {count} standard co-polar magnitudes were within {worst:.4f} dB. "
             f"The largest normalized complex error was {error:.4g}. Small magnitude errors "
             "alone do not establish accurate phase. See [the coupled volume study](CELLS.md) "
             "for much coarser grids with overlapping materials and a different numerical "
             "formulation. These timings and resolutions are unsuitable for a speed comparison.",'',
             'The junction unit test places two dielectrics on a conductor. Their contact '
             'ends along the line between two different impedance patches. Check the signed '
             'flux balance of every medium, the magnetic flux at the bare-metal rim, and the '
             'effect of a resistive film on the contact itself. Swapping the two bistatic '
             'directions must transpose the polarization matrix. These tests do not supply '
             'absolute truth for that junction.','',
             '## Reproduce in tools/FULL_WAVE','','```bash',
             'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
             'nice -n 15 python -m checks.wall_host --minimum 320 >results/wall_base.jsonl',
             'nice -n 15 python -m checks.wall_host >results/wall_standard.jsonl',
             'nice -n 15 python -m checks.wall_host --quality fine --kinds inductive >results/wall_fine.jsonl',
             'python -m checks.wall_report',
             'python -m unittest checks.test_wall_host checks.test_embedded checks.test_screens checks.test_regions checks.test_joint_symmetry checks.test_trace_law',
             '```','']
    Path('results/WALL.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
