# Source-panel SIMD

Compare the same real-medium operator strips with the scalar double-precision quadrature. Each pair uses the original three-point rules. Two lanes process abscissae in a single pair. Four or eight lanes process separate source triangles. The wider implementations require AVX2 with FMA or AVX-512F with FMA and operating system register support. Unsupported machines automatically fall back. Peak memory includes scalar controls, all prior tests in the same process and Python. Times are medians of repeated strip assembly, excluding mesh generation and scoring. Each row takes the largest relative Frobenius error across repetitions.

## Pilot with overlapping multithreaded work

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread, 1.5 GHz. The larger repeat overlapped a separate single-thread volume check. The first mesh setup also overlapped the last plate.

| Test | Rows | Width | Lanes | Repeats | Wall s | CPU s | MiB | Wall speedup | Relative error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pec | 48 | 6636 | 2 | 3 | 1.08731 | 0.38934 | 80.0 | 1.000× | 6.28e-15 |
| pec | 48 | 6636 | 4 | 3 | 0.62645 | 0.28919 | 80.0 | 1.736× | 6.28e-15 |
| pec | 48 | 6636 | 8 | 3 | 1.05831 | 0.34829 | 80.0 | 1.027× | 6.28e-15 |
| efie | 48 | 6636 | 2 | 3 | 0.90863 | 0.37452 | 81.2 | 1.000× | 6.28e-15 |
| efie | 48 | 6636 | 4 | 3 | 0.73623 | 0.29362 | 81.2 | 1.234× | 6.28e-15 |
| efie | 48 | 6636 | 8 | 3 | 0.69671 | 0.21199 | 81.3 | 1.304× | 6.28e-15 |
| dual | 96 | 13272 | 2 | 3 | 0.98075 | 0.39651 | 138.5 | 1.000× | 6.08e-15 |
| dual | 96 | 13272 | 4 | 3 | 0.68735 | 0.37349 | 138.5 | 1.427× | 6.08e-15 |
| dual | 96 | 13272 | 8 | 3 | 0.77613 | 0.38276 | 138.5 | 1.264× | 6.08e-15 |

## Larger repeat

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread, 3.0 GHz. The larger repeat overlapped a separate single-thread volume check. The first mesh setup also overlapped the last plate.

| Test | Rows | Width | Lanes | Repeats | Wall s | CPU s | MiB | Wall speedup | Relative error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| efie | 80 | 24768 | 2 | 5 | 1.01983 | 1.04039 | 185.7 | 1.000× | 7.32e-15 |
| efie | 80 | 24768 | 4 | 5 | 0.64793 | 0.64987 | 185.7 | 1.574× | 7.32e-15 |
| efie | 80 | 24768 | 8 | 5 | 0.64475 | 0.64766 | 185.7 | 1.582× | 7.32e-15 |
| pec | 80 | 24768 | 2 | 5 | 1.05342 | 1.05893 | 185.7 | 1.000× | 7.32e-15 |
| pec | 80 | 24768 | 4 | 5 | 0.73455 | 0.73508 | 185.7 | 1.434× | 7.32e-15 |
| pec | 80 | 24768 | 8 | 5 | 0.65467 | 0.65500 | 185.7 | 1.609× | 7.32e-15 |
| dual | 160 | 49536 | 2 | 5 | 2.09865 | 2.12712 | 544.2 | 1.000× | 7.09e-15 |
| dual | 160 | 49536 | 4 | 5 | 1.52315 | 1.53876 | 544.2 | 1.378× | 7.09e-15 |
| dual | 160 | 49536 | 8 | 5 | 1.46079 | 1.47019 | 544.4 | 1.437× | 7.09e-15 |

PEC uses the combined field. EFIE uses the same mesh with zero magnetic share. Dual tests both electric and magnetic currents. The published solver selects the widest supported width for real far pairs at standard order. See [the lossy tests](DAMPED.md) for the subsequent extension to complex media. This benchmark measures matrix entries only.

## Reproduce in tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m checks.wide --ghz 1.5 --rows 48 --repeats 3 > results/wide_pilot.jsonl
python -m checks.wide --ghz 3 --rows 80 --repeats 5 --kinds efie pec dual > results/wide_real.jsonl
python -m checks.wide_report
```
