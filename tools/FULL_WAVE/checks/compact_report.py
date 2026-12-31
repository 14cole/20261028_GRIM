"""Render resource costs and measured error of projected strip compaction."""
from pathlib import Path
from statistics import median
from .rocket_report import read


def collect(filename):
    return list(read(f'results/{filename}.jsonl'))


def main():
    trials = collect('thread_trial')
    f = trials[0]
    text = ['# Projected strips in a complete sweep','',
            f"Linux x64, {f['cpu']}, four-core quota. The 100 inch assembly rocket, "
            "360 directions in the equatorial plane at the survey spacing. The loaded skin "
            "is 100 + 15j ohms. Timings are wall times. MiB is peak RSS per process. "
            "Blocks are intermediate compressed strip storage in decimal MB, in RAM for PEC "
            "and on disk for the loaded case. Factor bytes sum all final factors even if they "
            "are used sequentially. The three runs include assembly and all polarizations. "
            "Some short checks and builds, including the QR check on the loaded case, shared the CPU. "
            "Use the timings to identify tradeoffs. This comparison also spans changes in "
            "processor dispatch and scratch management.",'',
            'The reference for PEC is the earlier axial method. For the loaded case it is the '
            'dense method. These are differences on the same discretization in VV and HH, '
            'split at 40 dB down from the reference peak. The error against physical truth is unknown.','',
            '| Skin | GHz | Old blocks MB | New blocks MB | Old factors MB | New factors MB | s | MiB | Compress s | Worst dB | Weaker dB | Max ΔF / peak |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,before,after in [('PEC','ax_trials','compact_pec'),('Loaded','loaded_symmetric','compact_loaded')]:
        saved = {v['ghz']:v for v in collect(before)}
        for r in collect(after):
            v = saved[r['ghz']]
            assert r['threads']==4 and r['cpu']==f['cpu'] and r['details']['dof']==v['details']['dof']
            prev = v['details']['hierarchy']
            h = r['details']['hierarchy']
            text.append(f"| {name} | {r['ghz']:g} | {prev['piece_bytes']/1.e6:.2f} | {h['piece_bytes']/1.e6:.2f} "
                        f"| {prev['factor_bytes']/1.e6:.2f} | {h['factor_bytes']/1.e6:.2f} | {r['seconds']:.2f} "
                        f"| {r['peak_MiB']:.1f} | {r['details']['times']['compression']:.2f} | {r['worst_dB']:.5g} "
                        f"| {r['weak_worst_dB']:.5g} | {r['relative_complex_peak']:.4g} |")
    text.extend(['','## Alternating BLAS libraries','',
        f"Use four actual strips of shape {f['shape'][0]} × {f['shape'][1]} from the largest 3 GHz "
        "symmetry matrix. Alternate the order of the two methods over four rounds in each fresh process. "
        "Both use SciPy for the initial sketches and orthogonalization. Mixed reconstructs the strips with "
        "NumPy. Shared uses SciPy for that product too. The Linux wheels on this machine loaded "
        "two separate copies of OpenBLAS. Timings include the full residual and the reconstruction. "
        "MiB includes loading the saved dense calibration case. Compare the reconstructed matrix to "
        "the original in single precision, with the worst relative Frobenius discrepancy over all strips.",
        '',
        '| Threads | Method | Median s | Min s | Max s | Median CPU s | MiB | Worst relative |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|'])
    for n in sorted(set(r['threads'] for r in trials)):
        for method in ('mixed','shared'):
            a = [r for r in trials if r['threads']==n and r['method']==method]
            assert len(a)==4
            t = [r['seconds'] for r in a]
            text.append(f"| {n} | {method} | {median(t):.4f} | {min(t):.4f} | {max(t):.4f} "
                        f"| {median(r['process_s'] for r in a):.4f} | {max(r['peak_MiB'] for r in a):.1f} "
                        f"| {max(r['relative'] for r in a):.4g} |")
    text.extend(['','## Repeat','',
        'Generate the original axial fields and the dense loaded solution first. '
        'The saved strip calibration uses a separate axial order. Use the original run '
        'labels in results/ax_trials.jsonl and results/loaded_symmetric.jsonl for the initial '
        'storage sizes. Use e17205d for ax, 5920606 for loaded dense, 4864bee for loaded '
        'symmetric and 28a89d9 for compact. For other revisions expect timing and roundoff '
        'changes. Run from tools/FULL_WAVE.','','~~~bash',
        'export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4',
        'mkdir -p scratch',
        'python -m checks.rocket_suite run ax --options \'{"quality":"survey","algorithm":"axial"}\' --ghz 1.5 3 4 --reference none > results/ax_trials.jsonl',
        'python -m checks.coated_suite loaded dense --ghz 1.5 3 --options \'{"algorithm":"dense"}\' > results/loaded_dense.jsonl',
        'python -m checks.coated_suite loaded symmetric --ghz 1.5 3 --reference dense --options \'{"scratch_dir":"scratch","cache_waves":true}\' > results/loaded_symmetric.jsonl',
        'python -m checks.rocket_suite run compact --options \'{"quality":"survey","algorithm":"axial","angular_interpolation":false}\' --ghz 3 4 --reference ax > results/compact_pec.jsonl',
        'python -m checks.coated_suite loaded compact --ghz 3 --reference dense --options \'{"scratch_dir":"scratch","cache_waves":true,"angular_interpolation":false}\' > results/compact_loaded.jsonl',
        'python -m checks.factor_trial --ghz 3 --prepare',
        'for n in 1 2 4; do',
        '  OPENBLAS_NUM_THREADS=$n OMP_NUM_THREADS=$n python -m checks.thread_trial',
        'done > results/thread_trial.jsonl',
        'python -m checks.compact_report','~~~',''])
    Path('results/COMPACT.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
