# Complete Windows and Linux field grids

Read the GRIM assembly rocket STL, scale to 100 inches and remesh at 1.5 GHz. Solve 360 equatorial looks, save a temporary `.grim` and load with `RcsGrid.load`. Check the four ordered channels, all complex values, raw_field domain, axes and converted power. Check scratch cleanup and the maximum absolute cross-polarized leakage in meters. Compare VV and HH with a joint −40 dB floor.

## Reproducing the original failure

Quicksort can choose different orders for equal edge priorities. The first different decision occurred in the independent set of short edges after splitting. Different surface bases at nominally equal settings disrupted the original field regression. The Windows failure is retained in the [trace](release_trace.jsonl) and the work log. The historical comparison is against the earlier Linux field archive. No timing was recorded on the failing Windows tests.

| Medium | Through | Worst dB | Weak >3 | Weak worst dB | ΔF / peak |
|:---|---:|---:|---:|---:|---:|
| pec | 714 | 0.35886 | 0 | 0.23021 | 0.000775 |
| loaded | 646 | 0.37093 | 4 | 7.22390 | 0.00095 |

Recheck ordering on the same Linux hardware using a changed NumPy instruction dispatch and the newer wheels from the Windows run. AVX2 here means disabling NumPy’s AVX-512 targets. This does not change the Zig library. See the separate [non-AVX2 emulation checks](PORTABLE.md). Stable uses the sorted edge or vertex ID to break priority ties. Signatures show eight leading hexadecimal characters of SHA-256 over ordered little-endian int64 triangle indices and over coordinates rounded to multiples of 10⁻¹⁰ m. The raw trace keeps sixteen. These samples test two inputs and do not establish bitwise reproducibility for arbitrary geometries.

| Host | NumPy | SciPy | Law | Stable | Currents | First collapse | Final faces | Final points |
|:---|:---|:---|:---|:---|---:|:---|:---|:---|
| Linux native | 2.3.5 | 1.17.0 | pec | False | 14,544 | 9acc7190 | d203340a | 1f411f06 |
| Linux native | 2.3.5 | 1.17.0 | loaded | False | 13,272 | c1751360 | c531781c | dfa942ae |
| Linux native | 2.3.5 | 1.17.0 | pec | True | 14,544 | 61bc9b69 | d91be2b6 | 3b0bd94f |
| Linux native | 2.3.5 | 1.17.0 | loaded | True | 13,224 | c236bf06 | 47146d9d | 3eb19a13 |
| Linux avx2 | 2.3.5 | 1.17.0 | pec | False | 14,520 | 3bdb5eb8 | 800c6414 | fb854b99 |
| Linux avx2 | 2.3.5 | 1.17.0 | loaded | False | 13,224 | a9f95daa | be1e2f25 | 74f858ff |
| Linux avx2 | 2.3.5 | 1.17.0 | pec | True | 14,544 | 61bc9b69 | d91be2b6 | 3b0bd94f |
| Linux avx2 | 2.3.5 | 1.17.0 | loaded | True | 13,224 | c236bf06 | 47146d9d | 3eb19a13 |
| Linux newer | 2.4.6 | 1.17.1 | pec | False | 14,544 | 9acc7190 | d203340a | 1f411f06 |
| Linux newer | 2.4.6 | 1.17.1 | loaded | False | 13,272 | c1751360 | c531781c | dfa942ae |
| Windows native | 2.4.6 | 1.17.1 | pec | False | 14,520 | 3bdb5eb8 | 800c6414 | fb854b99 |
| Windows native | 2.4.6 | 1.17.1 | pec | True | 14,544 | 61bc9b69 | d91be2b6 | 3b0bd94f |
| Windows native | 2.4.6 | 1.17.1 | loaded | False | 13,224 | a9f95daa | be1e2f25 | 74f858ff |
| Windows native | 2.4.6 | 1.17.1 | loaded | True | 13,224 | c236bf06 | 47146d9d | 3eb19a13 |

## Same-mesh solver regression

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. Hosted x64 Windows Server 2022 runners include Windows 1 on AMD EPYC 9V74 80-Core Processor and Windows 2 on Intel(R) Xeon(R) 6973P-C. Request four BLAS and native workers except for the Linux direct controls. These used one worker and shared the host with the refined Austin plate solve. All use a fresh process per run. Time covers mesh reading through the solve. Peak MiB is process high water through checking the file. Linux uses RSS and Windows uses peak working set. Cross-machine times include different hosts and wheels.

PEC uses standard settings. Loaded uses a 100 + 15j Ω opaque impedance and survey sizing. The current production test uses automatic PEC and the symmetric impedance method with packed scratch. Check both against new [double-precision Linux fields](release_controls.csv) obtained with direct angles and direct right-hand sides on the identical stable meshes. Keep the prior release thresholds of 5 × 10⁻⁵ on ΔF divided by the reference peak, 0.04 dB through the floor, 0.2 dB below it and 5 × 10⁻⁵ on the relative residual.

| Run | Law | Currents | Method | s | MiB | Residual | ΔF / peak | Worst dB | Weak dB | Cross m |
|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| Direct | pec | 14,544 | dense | 32.08 | 789.4 | 2.839e-14 | 0 | 0 | 0 | 4.166e-16 |
| Direct | loaded | 13,224 | dense | 24.01 | 611.4 | 1.709e-15 | 0 | 0 | 0 | 2.847e-16 |
| native-pec | pec | 14,544 | dense | 8.08 | 681.9 | 4.112e-12 | 1.7483e-12 | 3.3177e-10 | 3.3466e-10 | 4.053e-16 |
| avx2-pec | pec | 14,544 | dense | 10.54 | 682.1 | 4.112e-12 | 1.7483e-12 | 3.3177e-10 | 3.3466e-10 | 4.053e-16 |
| native-loaded | loaded | 13,224 | symmetric | 9.68 | 253.5 | 1.046e-06 | 3.3832e-07 | 0.0001992 | 0.00053307 | 3.701e-16 |
| avx2-loaded | loaded | 13,224 | symmetric | 8.80 | 253.8 | 1.046e-06 | 3.3832e-07 | 0.0001992 | 0.00053307 | 3.701e-16 |
| Windows 1 | pec | 14,544 | dense | 5.86 | 686.6 | 3.926e-12 | 1.7935e-12 | 2.4798e-10 | 3.0681e-10 | 4.118e-16 |
| Windows 1 | loaded | 13,224 | symmetric | 5.30 | 245.6 | 1.027e-06 | 3.1417e-07 | 0.00020907 | 0.00051195 | 3.751e-16 |
| Windows 2 | pec | 14,544 | dense | 5.95 | 686.8 | 3.926e-12 | 1.789e-12 | 2.5076e-10 | 3.0627e-10 | 4.118e-16 |
| Windows 2 | loaded | 13,224 | symmetric | 5.92 | 244.9 | 1.027e-06 | 3.1417e-07 | 0.00020907 | 0.00051195 | 3.753e-16 |

## Changes from the historical Linux meshes

For this table only, compare with the original Linux [PEC](MATCHED.md) and [impedance](CUTS.md) grids. Different edge orders can produce large changes below the floor without a loss of algebraic accuracy. Linux platform fields are archived [here](release_platforms.csv). Windows supplies scores in the job log.

| Run | Law | Currents | Method | s | MiB | Residual | ΔF / peak | Worst dB | Weak dB | Cross m |
|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| Prior Linux | pec | 14,544 | dense | 10.90 | 680.7 | 4.849e-12 | 0 | 0 | 0 | 3.734e-16 |
| Prior Linux | loaded | 13,272 | symmetric | 8.21 | 254.6 | 1.319e-06 | 3.2092e-07 | 0.00012598 | 0.0043729 | 3.496e-16 |
| direct-pec | pec | 14,544 | dense | 32.08 | 789.4 | 2.839e-14 | 0.00078658 | 0.34766 | 0.2068 | 4.166e-16 |
| direct-loaded | loaded | 13,224 | dense | 24.01 | 611.4 | 1.709e-15 | 0.001237 | 0.38479 | 5.4365 | 2.847e-16 |
| native-pec | pec | 14,544 | dense | 8.08 | 681.9 | 4.112e-12 | 0.00078658 | 0.34766 | 0.2068 | 4.053e-16 |
| avx2-pec | pec | 14,544 | dense | 10.54 | 682.1 | 4.112e-12 | 0.00078658 | 0.34766 | 0.2068 | 4.053e-16 |
| avx2-old-pec | pec | 14,520 | dense | 9.67 | 680.1 | 4.539e-12 | 0.00077504 | 0.35886 | 0.23021 | 3.27e-16 |
| native-loaded | loaded | 13,224 | symmetric | 9.68 | 253.5 | 1.046e-06 | 0.001237 | 0.38479 | 5.4368 | 3.701e-16 |
| avx2-loaded | loaded | 13,224 | symmetric | 8.80 | 253.8 | 1.046e-06 | 0.001237 | 0.38479 | 5.4368 | 3.701e-16 |
| avx2-old-loaded | loaded | 13,224 | symmetric | 7.22 | 253.9 | 1.041e-06 | 0.00094999 | 0.37093 | 7.2239 | 2.822e-16 |
| Windows 1 | pec | 14,544 | dense | 5.86 | 686.6 | 3.926e-12 | 0.00078658 | 0.34766 | 0.2068 | 4.118e-16 |
| Windows 1 | loaded | 13,224 | symmetric | 5.30 | 245.6 | 1.027e-06 | 0.001237 | 0.38477 | 5.437 | 3.751e-16 |
| Windows 2 | pec | 14,544 | dense | 5.95 | 686.8 | 3.926e-12 | 0.00078658 | 0.34766 | 0.2068 | 4.118e-16 |
| Windows 2 | loaded | 13,224 | symmetric | 5.92 | 244.9 | 1.027e-06 | 0.001237 | 0.38477 | 5.437 | 3.753e-16 |

## Sensitivity to finer grids

Compare all Linux field sets with the 1.5 GHz controls from [MATCHED](MATCHED.md) for PEC and highRim from [LOADED](LOADED.md) for impedance. These controls also have discretization error. Differences here do not measure physical truth.

| Grid | Law | Through | Within 1 dB | >3 | Worst dB | Weak >3 | Weak worst dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| Historical | pec | 716 | 99.441% | 0 | 1.3212 | 0 | 1.1459 | 0.004358 |
| Stable direct | pec | 716 | 99.441% | 0 | 1.2215 | 0 | 1.1053 | 0.004485 |
| Historical | loaded | 646 | 90.093% | 2 | 3.3183 | 16 | 12.8835 | 0.009004 |
| Stable direct | loaded | 646 | 89.474% | 2 | 3.3446 | 14 | 11.0181 | 0.009301 |
| native-pec | pec | 716 | 99.441% | 0 | 1.2215 | 0 | 1.1053 | 0.004485 |
| avx2-pec | pec | 716 | 99.441% | 0 | 1.2215 | 0 | 1.1053 | 0.004485 |
| avx2-old-pec | pec | 716 | 99.441% | 0 | 1.1871 | 0 | 1.1019 | 0.004478 |
| native-loaded | loaded | 646 | 89.474% | 2 | 3.3446 | 14 | 11.0180 | 0.009301 |
| avx2-loaded | loaded | 646 | 89.474% | 2 | 3.3446 | 14 | 11.0180 | 0.009301 |
| avx2-old-loaded | loaded | 646 | 89.474% | 2 | 3.2684 | 14 | 9.6760 | 0.009044 |

## Reproduce in tools/FULL_WAVE

Use the full GRIM checkout. The distributed library needs no compiler. The second trace line uses NumPy’s CPU feature override on Linux. For the wheel control repeat the first command under the NumPy and SciPy versions in the table. Capture the two lines starting with `FULL_WAVE grid` from `python -m unittest checks.long.Long.test_release_grids -v` on Windows. Pass the plain text logs in order to `--windows-log`. A single log works too. To regenerate the report and rescore committed fields run only the last command without `--collect`.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
export LIMIT=AVX512F,AVX512_SKX,AVX512_CNL,AVX512_CLX,AVX512_ICL
python -m checks.mesh_trace
NPY_DISABLE_CPU_FEATURES=$LIMIT python -m checks.mesh_trace
python -m checks.mesh_trace --stable
NPY_DISABLE_CPU_FEATURES=$LIMIT python -m checks.mesh_trace --stable
mkdir -p scratch
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  nice -n 15 python -m checks.release pec --control --save scratch/direct-pec.npy || exit
  nice -n 15 python -m checks.release loaded --control --save scratch/direct-loaded.npy || exit
) >results/release_direct.jsonl
python -m checks.release_report --controls
(
  python -m checks.release pec --save scratch/native-pec.npy || exit
  NPY_DISABLE_CPU_FEATURES=$LIMIT python -m checks.release pec --save scratch/avx2-pec.npy || exit
  NPY_DISABLE_CPU_FEATURES=$LIMIT python -m checks.release pec --legacy --save scratch/avx2-old-pec.npy || exit
  python -m checks.release loaded --save scratch/native-loaded.npy || exit
  NPY_DISABLE_CPU_FEATURES=$LIMIT python -m checks.release loaded --save scratch/avx2-loaded.npy || exit
  NPY_DISABLE_CPU_FEATURES=$LIMIT python -m checks.release loaded --legacy --save scratch/avx2-old-loaded.npy || exit
) >results/platform_linux.jsonl
python -m checks.release_report --windows-log scratch/windows1.txt scratch/windows2.txt
python -m checks.release_report --collect results/platform_linux.jsonl
~~~
