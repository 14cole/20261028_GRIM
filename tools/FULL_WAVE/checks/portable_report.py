"""Processor dispatch and complete-solve smoke checks."""
from pathlib import Path
from .compact_report import collect


def main():
    rows = collect('portable_cpu')
    host = rows[0]
    assert [r['model'] for r in rows]==['native','Nehalem','SandyBridge','Haswell']
    assert [r['lanes'] for r in rows[1:]]==[2,2,4]
    assert all(r['entries']==60 and r['checks']==32 for r in rows)
    text = ['# x64 instruction set checks','',
        f"Linux x64 on {host['cpu']}, four-core quota, one worker, one BLAS thread. "
        f"Python {host['python']}, NumPy {host['numpy']}, SciPy {host['scipy']}. "
        "Run the packaged ELF library both natively and under QEMU user-mode x86-64 "
        "translation. Nehalem has no AVX. Sandy Bridge has AVX but no AVX2. Haswell "
        "has AVX2 and FMA. QEMU warned that the Haswell profile lacks HLE and RTM. "
        "The library uses neither extension. These are compatibility checks under "
        "emulation, with another solve running on the host. Wall seconds exclude "
        "interpreter startup and imports. Peak RSS includes the emulator when present. "
        "The times do not measure speed on the named processors.",'',
        f"Compare {host['entries']} complex64 signed projection entries and "
        f"{host['checks']} complex128 witness entries to an independent sparse matrix "
        "product. Require exact equality in each format. Test signed groups of one, "
        "two, four and eight contributions. All four CPU choices passed.",'',
        'Run on three separated conducting boxes, testing real combined-field and '
        'complex two-current integrals at both three and six points. Request up to eight '
        'lanes and let the machine-state checks decide. Compare each strip to the '
        'scalar double routine in the same process. Report the largest relative '
        'Frobenius difference. Then remesh and solve a small metal sphere with '
        f"{host['dof']} unknowns, three azimuths and all four polarization channels. "
        "Normalize the maximum change of complex field by the native peak. This checks "
        "processor dependence of the same discretization. Also integrate the clipped "
        "cell volumes of the inclined tetrahedron from [CELL_FLUX](CELL_FLUX.md) on "
        "an 11 by 11 by 11 grid. Give maximum absolute error in the fraction of one cell. "
        "For random electric and magnetic polarizations on a partially occupied "
        "5 by 6 by 7 grid, compare the [pruned FFT](FFT.md) with the [single octant](OCTANT.md) "
        "of the Fourier tensor to a complete padded "
        "convolution in the relative Euclidean norm. For two close material panels, divide "
        "the static-free curl by squared frequency. Give the relative change from "
        "linear extrapolation at multipliers 1e−6 and 2e−6 to a direct calculation "
        "at 1e−12. For the rotated brick in [the static study](STATIC_CHARGE.md), "
        "compare every entry of the unnormalized level 2 charge integral with "
        "independent face integrals and give the maximum absolute difference.",'',
        '| CPU profile | Selected lanes | Wall s | MiB | Matrix difference | Residual | Field change / peak | Cell error | FFT error | Curl error | Charge error |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        assert r['cpu']==host['cpu'] and r['threads']==r['native_threads']==1
        assert r['dof']==host['dof'] and r['curl_error']<2.e-9
        assert r['charge_error']<2.e-6
        text.append(f"| {r['model']} | {r['lanes']} | {r['seconds']:.2f} | "
                    f"{r['peak_MiB']:.1f} | {max(r['relative_frobenius']):.4g} | "
                    f"{r['relative_residual']:.4g} | {r['field_change']:.4g} | {r['cell_error']:.4g} | "
                    f"{r['fft_error']:.4g} | {r['curl_error']:.4g} | {r['charge_error']:.4g} |")
    text += ['','## Reproduce on x64 Linux in tools/FULL_WAVE','',
        'Install QEMU user-mode separately for the test. The measurement used the '
        'Debian trixie qemu-user build of QEMU 10.0.13. No emulator is included or '
        'needed for normal use. The Windows checks run natively on GitHub Actions.','',
        '```bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'python -m checks.portable_cpu >results/portable_cpu.jsonl']
    for r in rows[1:]:
        text.append(f"nice -n 14 qemu-x86_64 -cpu {r['model']} \"$(command -v python)\" "
                    f"-m checks.portable_cpu {r['model']} --expect {r['lanes']} >>results/portable_cpu.jsonl")
    text += ['python -m checks.portable_report','```','']
    Path('results/PORTABLE.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
