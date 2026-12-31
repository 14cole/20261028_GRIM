# x64 instruction set checks

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, one worker, one BLAS thread. Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0. Run the packaged ELF library both natively and under QEMU user-mode x86-64 translation. Nehalem has no AVX. Sandy Bridge has AVX but no AVX2. Haswell has AVX2 and FMA. QEMU warned that the Haswell profile lacks HLE and RTM. The library uses neither extension. These are compatibility checks under emulation, with another solve running on the host. Wall seconds exclude interpreter startup and imports. Peak RSS includes the emulator when present. The times do not measure speed on the named processors.

Run on three separated conducting boxes, testing real combined-field and complex two-current integrals at both three and six points. Request up to eight lanes and let the machine-state checks decide. Compare each strip to the scalar double routine in the same process. Report the largest relative Frobenius difference. Then remesh and solve a small metal sphere with 156 unknowns, three azimuths and all four polarization channels. Normalize the maximum change of complex field by the native peak. This checks processor dependence of the same discretization.

| CPU profile | Selected lanes | Wall s | MiB | Matrix difference | Residual | Field change / peak |
|:---|---:|---:|---:|---:|---:|---:|
| native | 8 | 0.42 | 65.7 | 1.331e-16 | 1.491e-15 | 0 |
| Nehalem | 2 | 16.68 | 160.9 | 1.339e-16 | 1.774e-15 | 2.065e-16 |
| SandyBridge | 2 | 8.76 | 160.8 | 1.339e-16 | 1.705e-15 | 3.14e-16 |
| Haswell | 4 | 12.03 | 161.9 | 1.331e-16 | 1.442e-15 | 3.098e-16 |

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
