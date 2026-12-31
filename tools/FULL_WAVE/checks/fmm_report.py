"""Generate the multipole comparison without re-running the solvers."""
from pathlib import Path
from .compact_report import collect


def main():
    series,*balls = collect('fmm_balls')
    rocket = collect('fmm_rocket')
    near = collect('fmm_near')
    assert len(balls)==12 and len(rocket)==10 and len(near)==8
    text = ['# Multipole iteration on complete current systems','',
        f"Linux x64, {series['cpu']}, one thread per worker on a shared four-core host. "
        "Some rows overlap one another, other tests or a large sweep. "
        "Each method uses a fresh process. Times start after preparing the common mesh and "
        "cover the incident fields, matrix or multipole operators, factors, solves and radiation. "
        "CPU s is the process time for those stages. MiB is process peak RSS, including "
        "imports, mesh preparation and error checks. The geometry and the criterion for "
        "a successful solve are held fixed for each timing comparison.",'',
        'The order is the largest Legendre degree. Planes uses a single level of the fast multipole '
        'method with direct near interactions. Direct uses the same block GMRES iteration with '
        'the entire integrated matrix. Both precondition on the right with independent pivoted '
        'LU solves on the diagonal groups, except for the near factor experiment below. '
        'Dense is the full LU control. No run uses a symmetry '
        'reduction. Block size counts incident columns, with two per direction. Iterations are '
        'the maximum needed by any batch. Each solve uses a relative column residual of 1e−7 '
        'and a limit of 32 block steps. A failure retains the final iterate only for scoring '
        'in the experiment. It cannot be used as a production field.', '',
        'Split samples at 40 dB below the reference peak and compare all four polarized fields. '
        'ΔA is the largest relative error of the translated matrix on four independent random '
        'right sides, compared with the dense matrix. The two dB columns compare to the direct '
        'LU fields. Residual uses the actual operator used by GMRES and can therefore miss '
        'translation errors. Time and memory comparisons at equal accuracy require the solver '
        'to have converged and the dB target to have passed.','']
    for model,rows in [('Independent spheres',balls),('Connected finned body',rocket),
                       ('Connected body with near factor',near)]:
        first = rows[0]
        text.extend([f'## {model}',''])
        if rows is near:
            text.extend(['Here the right preconditioner includes every directly interacting '
                         'group pair in the plane-wave decomposition. Apply block Gaussian '
                         'elimination, pivot in each diagonal block and retain fill. '
                         'The Direct control applies the same preconditioner to the full '
                         'operator. Near is the fraction of entries integrated directly, '
                         'including the preconditioner blocks.',''])
        text.extend([
            f"{first['ghz']:g} GHz, {first['dof']} currents, {first['groups']} groups. "
            +('Each of four offset metal spheres is its own group.' if rows is balls else
              'The 100 inch assembly rocket is cut into axial bins. The group bound includes '
              'both supporting triangles of every edge assigned to that bin.'),'',
            '| Solver | Order | Looks | Block | Iter. | Success | Near | s | CPU s | MiB | Residual | ΔA | Worst dB | Weaker dB | Max ΔF / peak |',
            '|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for row in rows:
            assert row['threads']==1 and row['cpu']==series['cpu']
            s = row['algebraic']
            method = row['method']
            order = row['order'] if method=='planes' else '–'
            block = min(2*row['directions'],row['block']) if method!='dense' else '–'
            text.append(f"| {method} | {order} | {row['directions']} | {block} | {max(row['steps'],default=0)} "
                        f"| {'yes' if row['converged'] else 'no'} | {row['near_entries']/row['dof']**2:.1%} "
                        f"| {row['wall_s']:.3f} | {row['cpu_s']:.3f} | {row['peak_MiB']:.1f} "
                        f"| {row['relative_residual']:.3g} | {row['matrix_error']:.3g} "
                        f"| {s['worst_dB']:.4g} | {s['weak_worst_dB']:.4g} "
                        f"| {s['relative_complex_peak']:.4g} |")
        if rows is balls:
            text.extend(['','### Independent series check','',
                  f"Raising the vector spherical harmonic degree from {series['degree'][0]} "
                  f"to {series['degree'][1]} changed the peak-normalized complex field by at most "
                  f"{series['relative_complex_peak']:.3g}. Both controls together used "
                  f"{series['seconds']:.2f} s and {series['peak_MiB']:.1f} MiB. The finer one "
                  "supplies the following reference, independently of triangle meshes.",'',
                  '| Solver | Order | Looks | Block | Within 1 dB | Worst dB | Weaker dB | Max ΔF / peak |',
                  '|:---|---:|---:|---:|---:|---:|---:|---:|'])
            for row in rows:
                s = row['series']
                method = row['method']
                q = row['order'] if method=='planes' else '–'
                block = min(2*row['directions'],row['block']) if method!='dense' else '–'
                text.append(f"| {method} | {q} | {row['directions']} | {block} | {s['pct_1dB']:.1f}% | "
                            f"{s['worst_dB']:.4g} | {s['weak_worst_dB']:.4g} | {s['relative_complex_peak']:.4g} |")
        else:
            from .fmm_trial import directions
            az,el = directions()
            null, = (el==0).nonzero()[0]
            text.extend(['','The connected comparison has no independent truth. The relative '
                         'solver error alone cannot establish overall accuracy. The long cut '
                         f'includes an equatorial incidence at {az[null]:.5f}°. Symmetry forces '
                         'both cross channels to zero there. Ratios in the weaker column '
                         'include those numerical nulls. Check the complex column too.'])
        text.append('')
    text.extend(['## Repeat','','    python -m checks.fmm_suite','    python -m checks.fmm_report',''])
    Path('results/FMM.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
