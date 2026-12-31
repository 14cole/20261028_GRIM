"""Exact radial checks of the coupled sheet and volume experiments."""
from pathlib import Path
from .compact_report import collect

NORMAL = ''
LOSSLESS = '--eps 3.8 --mu 1.28 --z 0 --ghz .55 --looks 2'
REACTIVE = '--eps 2.35-.08j --mu 1.15-.04j --z 270j --ghz .68 --looks 2'
LOSSY = '--eps 5.3-0.52j --mu 1.18-0.2j --z 300+25j --ghz .7 --looks 2'
JOBS = [
    ('6','Ordinary',6,NORMAL),
    ('10','Ordinary',10,NORMAL),
    ('lossless','Unshielded',8,LOSSLESS+' --unshielded --pilot'),
    ('shielded','Shielded',8,LOSSLESS),
    ('reactive','Inductive',8,REACTIVE+' --pilot'),
    ('reactive12','Inductive',12,REACTIVE+' --kind embedded --pilot'),
    ('lossy','Absorber',8,LOSSY),
    ('lossy10','Absorber',10,LOSSY+' --pilot'),
    ('lossy16','Absorber',16,LOSSY.replace('--looks 2','--looks 1')+' --kind embedded --pilot'),
]


def main():
    data = {tag:collect('volumes_'+tag) for tag,*_ in JOBS}
    jump = collect('volumes_jump')
    cpu = data['6'][0]['cpu']
    text = [
        '# Sheet and impedance currents coupled to volume polarization','',
        f'Linux x64, {cpu}, four-core quota. One native worker and one BLAS thread. '
        'These reduced-priority jobs shared the host with a large factorization. Times '
        'are elapsed seconds including meshing and the solve. Peak MiB includes earlier '
        'cases in each invocation. All meshes request a minimum of 110 at standard '
        'quadrature order. These are controlled resolution experiments. The default '
        'minimum and volume grid are finer.','',
        'Use spheres of outer radius 0.1 m. Force the volume method with diagonal tensors '
        'proportional to the identity and an explicit grid. Compare with the independent '
        'radial matching calculation in [embedded.py](../checks/embedded.py). An embedded '
        'sheet at radius 0.06 m has material on both sides. A film at 0.1 m has air outside. '
        'The opaque wall at 0.06 m excludes the core. Each entry includes VV and HH at '
        '15 degrees elevation and azimuths starting at 12 degrees, in steps of 35 degrees. '
        'The co-polar reference is constant in each row. Cross-polar truth is zero. Report '
        'its largest absolute error in meters. Relative complex errors use peak field '
        'magnitude. The residual is the largest relative linear residual.','',
        '| Set | GHz | εᵣ | μᵣ | Surface Ω |',
        '|:---|---:|:---|:---|:---|']
    for tag,label,*_ in JOBS:
        if tag not in ('6','lossless','shielded','reactive','lossy'):
            continue
        r = data[tag][0]
        text.append(f"| {label} | {r['ghz']} | {r['eps']} | {r['mu']} | {r['z']} |")
    text += ['', '## Field comparisons','',
        'Unshielded retains polarization behind a perfect sheet. Shielded removes it and '
        'uses the ordinary exterior solver when the entire dielectric is hidden. Cells '
        'reports the requested grid. A shielded film does not require volume cells. '
        'The inductive and absorber pilots include cases now refused. The test harness '
        'can reproduce the discarded calculations on these fixed spheres.','',
        '| Set | Geometry | Cells | Samples | s | MiB | Within 1 dB | >3 dB | Worst dB | Complex / peak | Cross m | Residual |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    failures = []
    for tag,label,cells,args in JOBS:
        assert len(data[tag])==(1 if '--kind' in args else 3)
        for r in data[tag]:
            assert r['cpu']==cpu and r['threads']==r['native_threads']==1
            head = f"| {label} | {r['kind']} | {cells} |"
            timing = f" {r['seconds']:.2f} | {r['peak_MiB']:.1f} |"
            if r['case']=='refused':
                text.append(head+' — |'+timing+' — | — | refused | — | — | — |')
                failures.append(f"- {label}, {r['kind']}, {cells} cells. {r['reason']}.")
                continue
            text.append(head+f" {r['looks']} |"+timing+f" {r['pct_1dB']:.1f}% | {r['over_3dB']} | "
                        f"{r['worst_dB']:.4f} | {r['relative_complex_peak']:.4g} | "
                        f"{r['cross_m']:.4g} | {r['residual']:.3g} |")
            if r['worst_dB']>1.:
                failures.append(f"- {label}, {r['kind']}, {cells} cells. Largest signed error "
                                f"{r['signed_dB']:+.4f} dB at {12+35*(r['index']//2)} degrees "
                                f"{['VV','HH'][r['index']%2]}.")
    text += ['',*failures,'','## Cut-cell jump trial','',
        'Consider a planar current sheet crossing a cell. If a fraction f is on the plus side, '
        'the bilinear variance of a piecewise constant field is f(1−f) times the square of its '
        'jump. For uniform f the mean factor a is 1/6. Approximate the missing short-range '
        'interaction by adding the following term to the electric boundary matrix.','',
        '```text',
        'j a d [ k (μᵣ−1) L + (1−1/εᵣ) S / k ]',
        '```','',
        'Here d is the cell side, k the air wavenumber, L the mass matrix and S the integrated '
        'product of surface divergences. The magnetic step is transverse. The normal electric '
        'term includes longitudinal depolarization. This is a local approximation in the '
        'spherical control, with a constant host. It ignores variation within each side and '
        'the exact orientation of the sheet relative to the grid. Test against a = 0 in the '
        'same direction on the same mesh.','',
        '| GHz | Cells | a | s | MiB | Worst dB | Complex / peak | Cross m | Iterations |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    assert len(jump)==12
    for r in jump:
        head = (f"| {r['ghz']} | {r['cells']} | {r['factor']:.4g} | "
                f"{r['seconds']:.2f} | {r['peak_MiB']:.1f} |")
        if r['case']=='refused':
            text.append(head+f" refused | — | — | {r['reason']} |")
        else:
            text.append(head+f" {r['worst_dB']:.4f} | {r['relative_complex_peak']:.4g} | "
                        f"{r['cross_m']:.4g} | {r['iterations']} |")
    lucky = next(r for r in jump if r['ghz']==.68 and r['factor']==.25)
    text += ['', '## Decisions','',
        'Keep the closed PEC reduction and refuse strong reactive or high-contrast '
        'volume combinations with an embedded sheet. At sixteen cells one absorber '
        'sample was still outside the 3 dB tolerance. Use the homogeneous boundary '
        'equations for scalar constant media. Keep the local jump correction out of '
        'the solver. The best inductive magnitude at a = 0.25 missed by '
        f"{lucky['worst_dB']:.3f} dB while the complex error was "
        f"{100*lucky['relative_complex_peak']:.1f}% of the reference field. One "
        'coefficient caused a failure to converge. No setting worked across all the '
        'trial loads. The remaining volume results are experimental.','',
        '## Reproduce in tools/FULL_WAVE','','```bash',
             'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1']
    for tag,label,cells,args in JOBS:
        text.append((f'nice -n 15 python -m checks.sheet_volumes --cells {cells} '
                    +args).rstrip()+f' >results/volumes_{tag}.jsonl')
    text += ['nice -n 15 python -m checks.jump_cells >results/volumes_jump.jsonl',
             'python -m checks.cell_report',
             'python -m unittest checks.test_sheet_cells checks.test_hybrid checks.test_volume',
             '```','']
    Path('results/CELLS.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    main()
