# x64 instruction set checks

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, one worker, one BLAS thread. Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0. Run the packaged ELF library both natively and under QEMU user-mode x86-64 translation. Nehalem has no AVX. Sandy Bridge has AVX but no AVX2. Haswell has AVX2 and FMA. QEMU warned that the Haswell profile lacks HLE and RTM. The library uses neither extension. These are compatibility checks under emulation, with another solve running on the host. Wall seconds exclude interpreter startup and imports. Peak RSS includes the emulator when present. The times do not measure speed on the named processors.

Compare 60 complex64 signed projection entries and 32 complex128 witness entries to an independent sparse matrix product. Require exact equality in each format. Test signed groups of one, two, four and eight contributions. All four CPU choices passed.

Run on three separated conducting boxes, testing real combined-field and complex two-current integrals at both three and six points. Request up to eight lanes and let the machine-state checks decide. Compare each strip to the scalar double routine in the same process. Report the largest relative Frobenius difference. Then remesh and solve a small metal sphere with 156 unknowns, three azimuths and all four polarization channels. Normalize the maximum change of complex field by the native peak. This checks processor dependence of the same discretization. Also integrate the clipped cell volumes of the inclined tetrahedron from [CELL_FLUX](CELL_FLUX.md) on an 11 by 11 by 11 grid. Give maximum absolute error in the fraction of one cell. For random electric and magnetic polarizations on a partially occupied 5 by 6 by 7 grid, compare the [pruned FFT](FFT.md) with the [single octant](OCTANT.md) of the Fourier tensor to a complete padded convolution in the relative Euclidean norm. For two close material panels, divide the static-free curl by squared frequency. Give the relative change from linear extrapolation at multipliers 1e−6 and 2e−6 to a direct calculation at 1e−12. This also runs the second native integrator on each processor.

| CPU profile | Selected lanes | Wall s | MiB | Matrix difference | Residual | Field change / peak | Cell error | FFT error | Curl error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| native | 8 | 1.39 | 67.5 | 1.331e-16 | 1.491e-15 | 0 | 8.327e-16 | 3.809e-16 | 2.481e-13 |
| Nehalem | 2 | 31.89 | 163.7 | 1.339e-16 | 1.774e-15 | 2.065e-16 | 8.327e-16 | 3.63e-16 | 2.481e-13 |
| SandyBridge | 2 | 65.22 | 163.5 | 1.339e-16 | 1.705e-15 | 3.14e-16 | 8.327e-16 | 3.63e-16 | 2.481e-13 |
| Haswell | 4 | 33.81 | 166.0 | 1.331e-16 | 1.442e-15 | 3.098e-16 | 8.327e-16 | 3.612e-16 | 2.481e-13 |

## Reproduce on x64 Linux in tools/FULL_WAVE

Install QEMU user-mode separately for the test. The measurement used the Debian trixie qemu-user build of QEMU 10.0.13. No emulator is included or needed for normal use. The Windows checks run natively on GitHub Actions.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m checks.portable_cpu >results/portable_cpu.jsonl
nice -n 14 qemu-x86_64 -cpu Nehalem "$(command -v python)" -m checks.portable_cpu Nehalem --expect 2 >>results/portable_cpu.jsonl
nice -n 14 qemu-x86_64 -cpu SandyBridge "$(command -v python)" -m checks.portable_cpu SandyBridge --expect 2 >>results/portable_cpu.jsonl
nice -n 14 qemu-x86_64 -cpu Haswell "$(command -v python)" -m checks.portable_cpu Haswell --expect 4 >>results/portable_cpu.jsonl
python -m checks.portable_report
```
