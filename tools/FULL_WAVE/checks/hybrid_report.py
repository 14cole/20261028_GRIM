"""Reproduce the joint surface and volume evidence from retained JSON lines."""
import json
from pathlib import Path


def rows(name):
    return list(map(json.loads,Path(f'results/hybrid_{name}.jsonl').read_text().splitlines()))


def main():
    final = rows('final')
    assert len(final)==8
    m = final[0]
    text = ['# Variable media near conductors', '',
       f"Linux x64, {m['cpu']}, {m['threads']} thread. These cases ran while another "
       "job used the same CPU. The times reflect contention. Use isolated runs for planning. "
       "Each sweep or pilot runs in a fresh Python process, except that the three constitutive "
       "models reuse one setup and the two power cases share a process per mesh policy. "
       "MiB is the process high-water mark including reference work. Runtime dependencies "
       "are NumPy and SciPy. No external simulation package is needed.",'',
       '## Scattering controls','',
       f"At {m['ghz']:g} GHz, use {len(m['az'])} azimuths at {m['el']:g} degrees elevation, "
       "including a nonzero translation. Compare a metal sphere with air, dielectric or magnetic "
       "dielectric shells to the exact series. The last model uses nonoverlapping PEC and "
       "magnetic dielectric spheres with the independent vector spherical wave translation solution. "
       "The sphere comparison uses both co-polar channels. For the pair compare all four. "
       "The dB columns split the samples at 40 dB below the reference peak. The complex error is "
       "the largest absolute field difference divided by that peak. Times cover the solve. "
       "The JSON files include every miss over 1 dB and the maximum cross-polar field in meters.",
       '',
       '| Method | Model | Cells | Surface / volume unknowns | s | MiB | Worst dB | Weaker dB | Over 3 dB, all | Complex error | Held inside |',
       '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key in ('final','taps','exterior'):
        for r in rows(key):
            assert r['case']=='hybrid' and r['cpu']==m['cpu'] and r['threads']==m['threads']
            d = r['details']
            weak = f"{r['weak_worst_dB']:.3f}" if r['looks']>r['above_floor'] else 'none'
            text.append(f"| {key} | {r['name']} | {r['options']['volume_cells']} "
                        f"| {d['surface_dof']} / {d['volume_dof']} | {r['solver_s']:.2f} | {r['peak_MiB']:.1f} "
                        f"| {r['worst_dB']:.3f} | {weak} | {r['over_3dB']+r['weak_over_3dB']} "
                        f"| {r['relative_complex_peak']:.4g} | {d['conductor']['held_max']:.3g} |")
    text.extend(['','## Discarded alternatives','',
       'These rows include the small magnetic shell at 0.52 GHz and the two swapped transmitter '
       'and receiver runs at 0.66 GHz for an anisotropic, graded block near a metal cube. '
       'Time covers all three runs. Reciprocity is the maximum discrepancy relative to peak. '
       'The shell error uses the sphere series, including its complex phase. The interior '
       'check measures the largest electric field relative to the incident field.','','| Trial | s | MiB | Shell dB | Shell complex | Held inside | Reciprocity |',
       '|:---|---:|---:|---:|---:|---:|---:|'])
    for r in rows('stages'):
        text.append(f"| {r['label']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                    f"{r['shell_db']:.4f} | {r['complex_error']:.4f} | {r['held']:.4g} | {r['reciprocity']:.4g} |")
    text.extend(['',
       'Taps uses a one-sided least-squares fit. Stationary includes the transpose correction. '
       'Matched uses consistent volume sources at the interior points and the conductor. '
       'Phase also includes the cut-cell positions in the external plane waves. Exterior '
       'excludes metal from material mixing but omits the local static correction. Slab '
       'adds that correction. Aligned also bounds the spacing ratio and uses the production '
       'sampling order. See hybrid_ablation.jsonl for the individual 10-cell dielectric case. '
       'The exterior-only model looked better on the single coarse shell but gave large errors '
       'on the 10-cell comparison. A small solver residual cannot detect that failure.',
       '','## Same conductor, different cut-cell models','',
       'The 0.57 GHz dielectric shell at a single angle, against the series. Time is common '
       'setup plus one solve, excluding the other two solves. Each grid has a shared peak.',
       '',
       '| Cells | Law | Setup s | Solve s | MiB | Iterations | Worst dB | Complex error |',
       '|---:|:---|---:|---:|---:|---:|---:|---:|'])
    for r in rows('trace'):
        text.append(f"| {r['cells']} | {r['law']} | {r['setup_s']:.2f} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} "
                    f"| {r['max_iterations']} | {r['worst_dB']:.4f} | {r['relative_complex_peak']:.4f} |")
    text.extend(['','## Wall resolution and sampling','',
       'Hold the six-cell magnetic shell fixed, using the single 0.52 GHz incidence of '
       'the stage comparison. Vary the target metal side h divided by the grid pitch d '
       'and the exterior quadrature order per axis. Shift is the enforced minimum sampling '
       'offset in cell widths, excluding fallback samples. Compare both co-polar channels '
       'to the series. A finer surface can make a fixed quadrature worse. The production '
       'rule enforces an upper bound on h/d at contact and raises the order as h/d falls.','',
       '| Wall unknowns | h/d | Rule | Order | Shift | s | MiB | Residual | Worst dB | Complex error |',
       '|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|'])
    for r in rows('mesh')+rows('sampling'):
        text.append(f"| {r['surface']} | {r['spacing_ratio']:.3f} | {r.get('rule','gauss')} "
                    f"| {r.get('order',2)} | {r.get('minimum_clearance',0):.2f} | {r['seconds']:.2f} "
                    f"| {r['peak_MiB']:.1f} | {r['residual']:.3g} | {r['worst_dB']:.4f} "
                    f"| {r['relative_complex_peak']:.4f} |")
    text.extend(['','## Conservation and passivity','',
        'The optical theorem uses forward extinction and an angular integral over the sphere. '
        'In the lossless case the violation is the greatest absolute fractional imbalance. '
        'In the lossy case it measures only negative inferred absorption. The two absorption '
        'columns give signed fractions of extinction. This integral check cannot certify a '
        'weak scattering direction or replace a reference solution.','','| Contact policy | Model | Unknowns | s | MiB | H | V | Violation | Linear residual |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|'])
    for key,title in [('energy','initial'),('balance','aligned')]:
        for r in rows(key):
            a,b = r['residual_fraction']
            text.append(f"| {title} | {r['name']} | {r['dof']} | {r['seconds']:.2f} "
                        f"| {r['peak_MiB']:.1f} | {a:.5g} | {b:.5g} | {r['violation']:.4g} "
                        f"| {r['linear_residual']:.4g} |")
    text.extend(['','## Repeat','','Run in tools/FULL_WAVE from a writable checkout. '
                 'The suite selects one BLAS thread in each child. Use --only followed '
                 'by group names to update selected JSON lines. The default runs all groups.','',
                 '    python -m checks.hybrid_suite','    python -m checks.hybrid_report',''])
    Path('results/HYBRID.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
