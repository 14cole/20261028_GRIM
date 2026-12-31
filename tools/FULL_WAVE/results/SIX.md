# Fine quadrature on x64

Use the same mesh, six-point rule on each far triangle and double precision for
each comparison. The controls evaluate one abscissa at a time. The two-lane
path pairs abscissae. The wider routines process several source panels together.
The tests include the ordinary treatment of close panels, reduction to the
current basis and mixed groups falling back to portable code. Air, coating
and absorber use the two-current problem in [DAMPED.md](DAMPED.md). The
first two-lane test of those three media uses the original near rows. Stage
3 also uses the affine row transformation for the near part. Both agree
with the scalar control to roundoff.

Times are medians for assembly with the order reversed between repetitions.
Compare processor time to the two-lane time. Peak process memory includes
the scalar matrix and preceding comparisons in that process. Frobenius gives
the largest relative matrix norm change in the strip across repetitions.
Entry gives the largest absolute change divided by the peak magnitude.
The shared runs used reduced priority while the 10 GHz impedance run
was active under a four-core quota. Expect delays and cache interference.

## Lossless strips at 1.5 GHz during a larger solve

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread.

| Operator | Rows | Width | Lanes | Repeats | Wall s | CPU s | High MiB | CPU ratio | Frobenius | Entry / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| efie | 44 | 6,636 | 2 | 5 | 0.83266 | 0.62154 | 89.3 | 1.000× | 4.18e-15 | 1.02e-15 |
| efie | 44 | 6,636 | 4 | 5 | 0.72650 | 0.57053 | 89.3 | 1.089× | 4.18e-15 | 1.02e-15 |
| efie | 44 | 6,636 | 8 | 5 | 0.86880 | 0.67566 | 89.3 | 0.920× | 4.18e-15 | 1.02e-15 |
| pec | 44 | 6,636 | 2 | 5 | 0.97507 | 0.76271 | 89.3 | 1.000× | 4.18e-15 | 1.01e-15 |
| pec | 44 | 6,636 | 4 | 5 | 0.72180 | 0.57763 | 89.3 | 1.320× | 4.18e-15 | 1.01e-15 |
| pec | 44 | 6,636 | 8 | 5 | 0.65491 | 0.47195 | 89.3 | 1.616× | 4.18e-15 | 1.01e-15 |
| dual | 88 | 13,272 | 2 | 5 | 2.15939 | 1.37770 | 140.2 | 1.000× | 4.07e-15 | 1.01e-15 |
| dual | 88 | 13,272 | 4 | 5 | 1.59831 | 1.20188 | 140.2 | 1.146× | 4.08e-15 | 1.01e-15 |
| dual | 88 | 13,272 | 8 | 5 | 1.79963 | 1.35450 | 140.2 | 1.017× | 4.08e-15 | 1.01e-15 |

## Lossless strips at 3 GHz during a larger solve

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread.

| Operator | Rows | Width | Lanes | Repeats | Wall s | CPU s | High MiB | CPU ratio | Frobenius | Entry / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| efie | 32 | 24,768 | 2 | 5 | 4.92864 | 1.55959 | 132.2 | 1.000× | 4.68e-15 | 7.5e-16 |
| efie | 32 | 24,768 | 4 | 5 | 11.20737 | 1.01074 | 132.2 | 1.543× | 4.69e-15 | 7.5e-16 |
| efie | 32 | 24,768 | 8 | 5 | 1.03119 | 0.79634 | 132.2 | 1.958× | 4.69e-15 | 7.5e-16 |
| pec | 32 | 24,768 | 2 | 5 | 2.43126 | 1.93431 | 132.2 | 1.000× | 4.68e-15 | 7.83e-16 |
| pec | 32 | 24,768 | 4 | 5 | 1.03227 | 0.80858 | 132.2 | 2.392× | 4.68e-15 | 7.83e-16 |
| pec | 32 | 24,768 | 8 | 5 | 0.87036 | 0.69666 | 132.2 | 2.777× | 4.68e-15 | 7.83e-16 |
| dual | 64 | 49,536 | 2 | 5 | 2.78663 | 2.20830 | 272.3 | 1.000× | 4.54e-15 | 7.74e-16 |
| dual | 64 | 49,536 | 4 | 5 | 1.87972 | 1.49559 | 272.3 | 1.477× | 4.55e-15 | 7.74e-16 |
| dual | 64 | 49,536 | 8 | 5 | 1.64658 | 1.28614 | 272.3 | 1.717× | 4.55e-15 | 7.74e-16 |

## Two-current strips at 1.5 GHz during a larger solve

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread.

| Operator | Rows | Width | Lanes | Repeats | Wall s | CPU s | High MiB | CPU ratio | Frobenius | Entry / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| air | 56 | 13,272 | 2 | 5 | 1.13377 | 0.89335 | 113.5 | 1.000× | 2.47e-15 | 2.62e-16 |
| air | 56 | 13,272 | 4 | 5 | 0.90185 | 0.70001 | 113.5 | 1.276× | 2.47e-15 | 2.62e-16 |
| air | 56 | 13,272 | 8 | 5 | 1.12875 | 0.76434 | 113.5 | 1.169× | 2.47e-15 | 2.62e-16 |
| coating | 56 | 13,272 | 2 | 5 | 2.90525 | 1.34702 | 113.5 | 1.000× | 3.44e-15 | 8.95e-16 |
| coating | 56 | 13,272 | 4 | 5 | 2.47438 | 0.94905 | 113.5 | 1.419× | 3.45e-15 | 8.95e-16 |
| coating | 56 | 13,272 | 8 | 5 | 1.75315 | 1.10331 | 113.5 | 1.221× | 3.45e-15 | 8.95e-16 |
| absorber | 56 | 13,272 | 2 | 5 | 2.43630 | 1.80052 | 113.5 | 1.000× | 9.19e-16 | 2.64e-16 |
| absorber | 56 | 13,272 | 4 | 5 | 1.49664 | 1.05957 | 113.5 | 1.699× | 9.22e-16 | 2.65e-16 |
| absorber | 56 | 13,272 | 8 | 5 | 1.16087 | 0.91297 | 113.5 | 1.972× | 9.22e-16 | 2.65e-16 |

## Two-current strips at 3 GHz during a larger solve

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread.

| Operator | Rows | Width | Lanes | Repeats | Wall s | CPU s | High MiB | CPU ratio | Frobenius | Entry / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| air | 50 | 49,536 | 2 | 5 | 2.49588 | 1.97858 | 222.0 | 1.000× | 2.77e-15 | 2.33e-16 |
| air | 50 | 49,536 | 4 | 5 | 1.48632 | 1.17740 | 222.0 | 1.680× | 2.78e-15 | 2.33e-16 |
| air | 50 | 49,536 | 8 | 5 | 1.44898 | 1.14130 | 222.0 | 1.734× | 2.78e-15 | 2.33e-16 |
| coating | 50 | 49,536 | 2 | 5 | 3.30422 | 2.61545 | 222.0 | 1.000× | 3.54e-15 | 6.85e-16 |
| coating | 50 | 49,536 | 4 | 5 | 2.18067 | 1.83195 | 222.0 | 1.428× | 3.55e-15 | 6.85e-16 |
| coating | 50 | 49,536 | 8 | 5 | 1.86263 | 1.52053 | 222.0 | 1.720× | 3.55e-15 | 6.85e-16 |
| absorber | 50 | 49,536 | 2 | 5 | 3.25368 | 2.56229 | 222.0 | 1.000× | 8.95e-16 | 3.48e-16 |
| absorber | 50 | 49,536 | 4 | 5 | 2.09805 | 1.68070 | 222.0 | 1.525× | 8.94e-16 | 3.48e-16 |
| absorber | 50 | 49,536 | 8 | 5 | 1.85250 | 1.40181 | 222.0 | 1.828× | 8.94e-16 | 3.48e-16 |

Use the widest supported routine for distant panels on this rule. The small
concurrent trials gave mixed results. All widths use the same rule and the
same treatment of near pairs. The tests measure implementation error.
Physical accuracy also depends on the geometry and current discretization.
See the [compatibility checks](PORTABLE.md) for the fallback.

## Reproduce in tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.wide --high --ghz 1.5 --rows 44 --repeats 5 --kinds efie pec dual >results/six_real.jsonl
nice -n 15 python -m checks.wide --high --ghz 3 --rows 32 --repeats 5 --kinds efie pec dual >results/six_real3.jsonl
nice -n 15 python -m checks.kernel_pair --high --ghz 1.5 --count 28 --repeats 5 --stages 2 4 5 >results/six_lossy.jsonl
nice -n 15 python -m checks.kernel_pair --high --ghz 3 --count 25 --repeats 5 --stages 3 4 5 >results/six_lossy3.jsonl
python -m checks.six_report
python -m unittest checks.test_wide checks.test_material_kernel checks.test_dual checks.test_near
```
