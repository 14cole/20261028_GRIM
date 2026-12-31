"""Compare whole jobs before and after the BLAS library change."""
from pathlib import Path
from .compact_report import collect


def main():
    r, = collect('loaded_retained')
    h = r['details']['hierarchy']
    lines = ['# Hierarchical BLAS measurements','',
             f"Linux x64, {r['cpu']}, four requested threads on the 100 inch assembly rocket. "
             "Each process solves 360 directions including both excitations. "
             "Some jobs shared CPU with short tests and builds. Timings are end-to-end wall "
             "times. MiB is peak process RSS. The loaded case has 100 + 15j ohms. "
             "Compare the bare PEC runs to the earlier axial discretization and the loaded "
             "ones to dense. The floor is 40 dB below the peak of the control field. "
             "These values measure changes in algebraic treatment at fixed resolution. "
             "All rows use the same compression and rank policy. Mixed uses the earlier "
             "mixture of NumPy and SciPy products. Shared uses SciPy BLAS for dense complex "
             "products inside the hierarchy.",'',
             '| Model | GHz | Product | s | MiB | Assembly s | Compression s | Factor s | Solve s | Residual | Worst dB | Weaker dB |',
             '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key in ('pec','loaded'):
        for before,after in zip(collect('compact_'+key),collect('shared_'+key),strict=True):
            for title,v in [('mixed',before),('shared',after)]:
                assert v['threads']==4 and v['cpu']==r['cpu'] and v['comparison']==before['comparison']
                d = v['details']
                t = d['times']
                lines.append(f"| {key} | {v['ghz']:g} | {title} | {v['seconds']:.2f} | {v['peak_MiB']:.1f} "
                             f"| {t['assembly']:.2f} | {t['compression']:.2f} | {t['factor']:.2f} "
                             f"| {t['solve']:.2f} | {d['relative_residual']:.4g} | {v['worst_dB']:.5g} "
                             f"| {v['weak_worst_dB']:.5g} |")
    lines.extend(['','## Working within a file cap','',
        f"A separate {r['threads']}-thread check used an impedance skin at {r['ghz']} GHz with a "
        f"{1.e3*r['options']['scratch_gb']:g} MB scratch cap during the multipole experiment. "
        f"The {r['details']['dof']} unknowns required {h['piece_bytes']/1.e6:.3f} MB "
        f"of assembled strips. The work file peaked at {h['scratch_io']['peak_bytes']/1.e6:.3f} MB "
        f"and {h['axial']['resident_matrix_bytes']/1.e6:.3f} MB stayed in RAM. "
        f"At completion {h['scratch_io']['live_bytes']} bytes remained assigned in the file. "
        f"The sweep used {r['seconds']:.2f} s and {r['peak_MiB']:.1f} MiB. "
        f"Compared with dense, maximum changes were {r['worst_dB']:.5f} dB above the floor, "
        f"{r['weak_worst_dB']:.5f} dB below.","",'## Repeat','',
        'Use [the original commands](COMPACT.md) for the mixed cases and reference fields. '
        'Repeat the two compact runs at 592cfeb replacing the tag compact with shared and '
        'use the output names shared_pec.jsonl and shared_loaded.jsonl. For the cap check '
        'and this table, run the current code.','',
        '    python -m checks.coated_suite loaded retained --ghz 1.5 --threads 1 --options \'{"leaf_size":320,"scratch_dir":"scratch","scratch_gb":0.042,"angular_interpolation":false}\' --reference dense > results/loaded_retained.jsonl',
        '    python -m checks.shared_report',''])
    Path('results/SHARED.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    main()
