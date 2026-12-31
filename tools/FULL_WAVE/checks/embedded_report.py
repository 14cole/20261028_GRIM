"""Summarize same-medium sheet validation from the concentric sphere controls."""
from pathlib import Path
from .compact_report import collect


def main():
    names = [('pilot','Initial'),('standard','Air scale'),('host','Host scale'),
             ('default','Base'),('strong','Raised'),('fine','Fine')]
    rows = {n:collect('embedded_'+n) for n,_ in names}
    assert list(map(len,rows.values()))==[2,12,12,12,4,1]
    cpu = rows['pilot'][0]['cpu']
    active = [r for r in rows['default'] if not complex(r['z']).imag or complex(r['z']).real]
    active += rows['strong']
    assert len(active)==12
    count = sum(r['above_floor'] for r in active)
    worst = max(r['worst_dB'] for r in active)
    change = max(r['relative_complex_peak'] for r in active)
    assert all(r['pct_1dB']==100 for r in active)
    text = ['# Current sheet inside one dielectric','',
        f"Linux x64, {cpu}, four-core quota, one native worker and one BLAS "
        "thread. Wall seconds include interference from simultaneous jobs. MiB is the "
        "process peak RSS so far within each batch. Compare complex monostatic returns "
        "against the independent radial matching calculation in `checks/embedded.py`. "
        "The host sphere has radius 0.1 m, relative permittivity 2.35 − 0.08j and "
        "relative permeability 1.15 − 0.04j. The sheet at radius 0.06 m has the same "
        "medium on both sides. Each row includes VV and HH for 36 azimuths at three "
        "elevations. The analytic magnitude is constant over those directions so there "
        "are no co-polar returns below the 40 dB floor within a row. The exact "
        "cross-polar field vanishes. Report the largest absolute spurious field in meters.",'',
        "Initial sets the resolution minimum to 320. Air scale uses 600 and interprets "
        "the sheet impedance relative to air in the plane-wave mesh estimate. Host scale "
        "keeps that minimum and uses the impedance of the host. Base sets 2,600. Raised "
        "sets 4,800 at the same standard integration order for the two highly reactive "
        "laws. Fine uses 4,800 and the higher order. These minimum targets can differ "
        "from the current counts. All runs use the physical sheet law in ohms. The initial "
        "and air-scale rows predate recording the alerts in this harness. `--air-scale` "
        "reproduces that older meshing rule.",'',
        "The new standard choice takes the Raised rows for +270j and −135j and the "
        f"Base rows for the other four laws. All {count:,} co-polar samples were within "
        f"{worst:.4f} dB. The worst peak-normalized complex error was {change:.3g}. "
        "This choice was tuned on these cases. The test suite checks that the automatic "
        "and explicit minimum produce the same mesh size and that verification refines "
        "it further.",'',
        '## Magnitude and complex errors','',
        '| Run | GHz | Sheet Ω | Currents | Wall s | MiB | Within 1 dB | >3 dB | Worst dB | Max field error / peak | Cross-pol m | Interior max |',
        '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,label in names:
        for r in rows[name]:
            assert r['cpu']==cpu and r['threads']==r['options']['threads']==1
            z = complex(r['z'])
            value = f"{z.real+0.:g}"+(f"{z.imag:+g}j" if z.imag else '')
            text.append(f"| {label} | {r['ghz']:g} | {value} | {r['dof']} | {r['seconds']:.2f} | "
                        f"{r['peak_MiB']:.1f} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | "
                        f"{r['worst_dB']:.4f} | {r['relative_complex_peak']:.4g} | "
                        f"{r['crosspol_m']:.4g} | {r['interior']['max_field']:.4g} |")
    text += ['', '## Worst direction in each run that missed 1 dB','',
        '| Run | GHz | Sheet Ω | Channel | Azimuth | Elevation | Reference m | Signed error dB |',
        '|:---|---:|:---|:---|---:|---:|---:|---:|']
    for name,label in names:
        for r in rows[name]:
            if r['worst_dB']<=1:
                continue
            az,sub = divmod(r['index'],6)
            el,ch = divmod(sub,2)
            text.append(f"| {label} | {r['ghz']:g} | {r['z']} | {('VV','HH')[ch]} | "
                        f"{az*5} | {(-15,0,25)[el]} | {abs(complex(r['reference_m'])):.6g} | "
                        f"{r['signed_dB']:+.4f} |")
    trend = [next(r for r in rows[k] if r['ghz']==.68 and complex(r['z'])==270j)
             for k in ('standard','host','default','strong','fine')]
    changes = ', '.join(f"{r['worst_dB']:.3f}" for r in trend)
    text += ['',f"At 0.68 GHz the +270j ohm sheet gave worst errors of {changes} dB in "
        "order of increasing resolution. A small interior residual persisted even on "
        "the inaccurate meshes. The host correction alone fell short of the 1 dB goal. "
        "Check sensitivity to surface discretization even on smooth shapes. The reactive "
        "sheet causes a warning in the solver.",'',
        '## Reproduce in tools/FULL_WAVE','',
        '```sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'python -m checks.embedded --air-scale --minimum 320 --z 170+55j 0 >results/embedded_pilot.jsonl',
        'python -m checks.embedded --air-scale --minimum 600 --ghz .68 1.12 >results/embedded_standard.jsonl',
        'python -m checks.embedded --minimum 600 --ghz .68 1.12 >results/embedded_host.jsonl',
        'python -m checks.embedded --minimum 2600 --ghz .68 1.12 >results/embedded_default.jsonl',
        'python -m checks.embedded --minimum 4800 --ghz .68 1.12 --z=-135j >results/embedded_strong.jsonl',
        'python -m checks.embedded --minimum 4800 --ghz .68 1.12 --z 270j >>results/embedded_strong.jsonl',
        'python -m checks.embedded --minimum 4800 --ghz .68 --z 270j --quality fine >results/embedded_fine.jsonl',
        'python -m checks.embedded_report',
        'python -m unittest checks.test_screens checks.test_embedded','```','']
    Path('results/EMBEDDED.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
