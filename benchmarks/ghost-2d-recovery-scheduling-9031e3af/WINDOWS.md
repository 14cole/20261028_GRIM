# GHOST 2D · Recovery and scheduling on Windows

Both draft pull requests compare to main at 9031e3af37857db4cd78c330b57722d0f03885a4. The recovery and scheduling changes can be reviewed independently. All results below use the existing numerical limits. No merge is included.

## [#78 · Retry at one frequency](https://github.com/14cole/20261028_GRIM/pull/78)

Commit 65cfab47e2a0a523c5dc50fed76f513116fd3ec7. All 197 tests passed on Linux and in each [Windows Server 2022 job](https://github.com/14cole/20261028_GRIM/actions/runs/50558069200), with projection off and on. Both Windows logs confirmed the shipped DLL and native flux. The cambered airfoil field audit was 8.61e-13 VV and 5.53e-13 HH relative to dense LU.

In Linux timing tests with injected failures at the first, middle and final frequencies, median time fell 13.9%, 30.4% and 39.2%. Clean requests took 1% longer. The previous [Linux kit](https://github.com/14cole/20261028_GRIM/tree/81d9e7158fde6ae8a155d43f450f60fdf8ab16da/benchmarks/ghost-2d-recovery-scheduling-9031e3af) includes both patches. A standalone rerun of #78 matched the seven combined recovery audits bit for bit across 15,162 solution columns and reproduced the PEC cylinder series comparison. No Windows timing claim is made for the failure path.

## [#79 · Schedule dense sweeps](https://github.com/14cole/20261028_GRIM/pull/79)

Commit 8c343ea738e8a641ecd64e946611808c2e3b58e6. All 194 Linux tests passed. Both Windows jobs passed 194 tests each. See the [Windows unit and native checks](https://github.com/14cole/20261028_GRIM/actions/runs/50558819214) and [paired measurements](https://github.com/14cole/20261028_GRIM/actions/runs/50558819252). The final commit changed only the benchmark and workflow. The scheduler itself is identical to the Linux study. The runner exposed four logical CPUs with a two-core BLAS budget. Each fixture used one runner for three pairs of fresh processes, reversing order on pair two. Absolute times on different runners are not directly comparable.

Four short sweeps were deliberately selected to make one large dense job dominate the estimated work. In every such pair the existing code used a pool and the candidate ran one frequency at a time with its CPU team. The candidate was faster in 12 of 12 individual pairs. Both versions kept the pool on the control.

| Case | Frequencies (GHz) | Cap GiB | Median seconds, main → candidate | Time change | Max RSS MiB, main → candidate | Max private MiB, main → candidate |
|---|---|---:|---:|---:|---:|---:|
| Asymmetric PEC | 1.2, 1.8, 2.4, 6.6 | 3.42 | 52.50 → 30.37 | -42.2% | 1,003 → 1,260 | 1,084 → 1,384 |
| Rotated control | 0.7, 1, 1.25, 1.45, 1.65 | 3.2 | 15.76 → 15.89 | +0.8% | 474 → 472 | 619 → 617 |
| Airfoil | 0.7, 1.05, 2.45 | 4.3 | 83.36 → 50.46 | -39.5% | 2,018 → 2,641 | 2,098 → 2,914 |
| Dielectric pair | 6, 8, 11, 32 | 3.27 | 28.07 → 21.70 | -22.7% | 796 → 737 | 877 → 864 |
| Magnetic trapezoid | 8, 11, 16, 46 | 3.2 | 35.04 → 23.02 | -34.3% | 904 → 831 | 999 → 945 |

Both memory columns are maxima over the three runs. The harness sampled the process tree about every 100 ms. RSS sums working sets and can count shared pages more than once. Private bytes measure private committed memory, excluding system-wide commit and other processes. Transient peaks between samples can be missed. Results depend on geometry, available cores, threading and RAM. The earlier Linux airfoil and asymmetric PEC trials used 45% and 38% more peak RSS respectively. Keep the original limits and live memory checks.

### Accuracy and coverage

The five Windows artifacts were downloaded, checked against GitHub's archive hashes and independently recomputed with NumPy. One repetition covered 14,440 total complex values across the five cases, including VV and HH at 361 angles. Three repetitions give 43,320 candidate comparisons with direct-RHS one-thread dense LU. Reference and timed runs used the same fixture, frequency, mesh strategy and system dimensions. These are field comparisons. No all-row residual audit of the Windows scheduled solutions was attempted.

| Case | Main field error | Candidate field error | Candidate dB | Candidate phase (degrees) |
|---|---:|---:|---:|---:|
| Asymmetric PEC | 1.6e-15 | 1.26e-15 | 3.74e-13 | 2.66e-12 |
| Rotated control | 1.64e-14 | 1.64e-14 | 5.29e-13 | 5.1e-12 |
| Airfoil | 2.58e-12 | 2.58e-12 | 7.55e-11 | 3.11e-10 |
| Dielectric pair | 7.14e-14 | 3.27e-11 | 4.81e-08 | 1.28e-07 |
| Magnetic trapezoid | 5.13e-15 | 5.93e-15 | 6.56e-12 | 7.08e-11 |

Worst candidate error was 3.27e-11 of the channel peak. The largest magnitude and phase discrepancies were 4.81e-08 dB and 1.28e-07°. The dielectric pair moved farther from dense LU while passing the 1e-10 peak-normalized limit. The references contained 0 samples below −80 dB relative to their channel peak. This study cannot establish phase accuracy in deeper nulls or validate arbitrary-mesh discretization error.

### Original Windows workloads

The [first measurements](https://github.com/14cole/20261028_GRIM/actions/runs/50558347507) at e1d92cf5 used the original Linux frequency lists. All four results are from completed job logs. The original six-frequency airfoil schedule kept the pool on this runner. They remain separate because the shorter fixtures above deliberately exercise the new decision. The original control uses the adaptive mesh profile. The other cases use global sizing with a separate mesh per frequency.

| Case | Main mode | Candidate mode | Median seconds, main → candidate | Time change | Max private MiB, main → candidate |
|---|---|---|---:|---:|---:|
| Rotated control | parallel | parallel | 10.41 → 9.90 | -4.9% | 584 → 587 |
| Dielectric pair | parallel | parallel | 35.19 → 34.96 | -0.7% | 956 → 945 |
| Magnetic trapezoid | parallel | parallel | 40.24 → 40.42 | +0.4% | 981 → 987 |
| Airfoil | parallel | parallel | 180.19 → 179.48 | -0.4% | 2,092 → 2,110 |

### Full airfoil sweep

The 1–10 GHz sweep with 1 GHz steps was examined through the planner on Linux. Both versions selected a pool at all four requested RAM allowances (4.5, 8, 12 and 15 GiB) under both global and adaptive mesh selection. All plans included compressed work. The current change only optimizes fully dense plans. The probe ends before any frequency executes and does not measure wall time or demonstrate admission of every unit. A full native desktop comparison is still needed before claiming an improvement for that sweep.

### Reproduction

The workflow and benchmark script are in #79. For each case, run the script at the PR head with the matching baseline and candidate directories and three pairs. Download the individual zip artifacts from the paired measurements run within the artifact retention window. Run the verification script with the file path and its SHA-256 from windows-results.json. The compact JSON preserves timing, memory, execution plans, field maxima, artifact IDs and hashes. It omits raw solutions. Reproduce the planner-only check by running forecast.py once for each version with its tools/GHOST path on a four-core Linux host.
