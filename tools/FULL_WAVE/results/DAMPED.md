# Parallel evaluation of damped waves

Compare full two-current matrix strips with the scalar double-precision operator. The mesh frequency sets the survey triangulation of the finned body. Rescale the carrier in each medium to keep |k| fixed. The coating uses relative permittivity 2.72 − 0.08j and permeability 1.15 − 0.02j. The absorber uses 17 − 0.353j and 3.33 − 1.72j. All kernels use the same quadrature. Two lanes process pairs of sample points. Four and eight lanes process separate well-separated sources. The fallback and all near pairs use portable instructions.

The order reverses after every repetition. Times are medians for assembly alone. Peak MiB includes Python, the control, differencing and preceding rows in each process. Report the maximum relative Frobenius error and maximum entry error divided by the largest control entry. The concurrent runs were at reduced priority under a four-core quota. Both scheduling delays and cache contention affect them. The CPU time ratio divides the paired median by that of the indicated width. The results describe assembly only.

## Small strip during a larger solve

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread. Mesh at 1.5 GHz. 128 rows of width 13,272.

| Medium | Lanes | Repeats | Wall s | CPU s | MiB | CPU ratio | Frobenius | Entry / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| air | 2 | 4 | 7.47055 | 1.09264 | 164.7 | 1.000× | 3.56e-15 | 7.5e-16 |
| air | 4 | 4 | 13.95247 | 1.05577 | 164.7 | 1.035× | 3.56e-15 | 7.5e-16 |
| air | 8 | 4 | 9.22571 | 0.79150 | 164.7 | 1.380× | 3.56e-15 | 7.5e-16 |
| coating | 2 | 4 | 4.28048 | 0.69039 | 164.7 | 1.000× | 5.14e-15 | 2.5e-15 |
| coating | 4 | 4 | 0.78285 | 0.53724 | 164.7 | 1.285× | 5.14e-15 | 2.5e-15 |
| coating | 8 | 4 | 4.01373 | 0.69388 | 164.7 | 0.995× | 5.14e-15 | 2.5e-15 |
| absorber | 2 | 4 | 0.78365 | 0.58197 | 164.7 | 1.000× | 2.74e-15 | 1.66e-15 |
| absorber | 4 | 4 | 0.82950 | 0.61352 | 164.7 | 0.949× | 2.74e-15 | 1.66e-15 |
| absorber | 8 | 4 | 0.65120 | 0.46108 | 164.7 | 1.262× | 2.74e-15 | 1.66e-15 |

## Larger strip during a larger solve

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread. Mesh at 3 GHz. 160 rows of width 49,536.

| Medium | Lanes | Repeats | Wall s | CPU s | MiB | CPU ratio | Frobenius | Entry / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| air | 2 | 5 | 2.38573 | 1.91707 | 517.1 | 1.000× | 4.21e-15 | 6.26e-16 |
| air | 4 | 5 | 2.62139 | 2.00604 | 517.1 | 0.956× | 4.21e-15 | 6.26e-16 |
| air | 8 | 5 | 6.42599 | 1.72469 | 517.1 | 1.112× | 4.21e-15 | 6.26e-16 |
| coating | 2 | 5 | 8.68059 | 2.80557 | 518.5 | 1.000× | 5.67e-15 | 2.44e-15 |
| coating | 4 | 5 | 3.33563 | 2.31079 | 518.5 | 1.214× | 5.67e-15 | 2.44e-15 |
| coating | 8 | 5 | 3.71478 | 2.31663 | 518.5 | 1.211× | 5.67e-15 | 2.44e-15 |
| absorber | 2 | 5 | 4.92872 | 3.54330 | 518.5 | 1.000× | 2.72e-15 | 1.77e-15 |
| absorber | 4 | 5 | 3.67492 | 2.77065 | 518.5 | 1.279× | 2.72e-15 | 1.77e-15 |
| absorber | 8 | 5 | 2.66099 | 2.09590 | 518.5 | 1.691× | 2.72e-15 | 1.77e-15 |

## Larger strip with no competing solver

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 BLAS thread, 1 native thread. Mesh at 3 GHz. 160 rows of width 49,536.

| Medium | Lanes | Repeats | Wall s | CPU s | MiB | CPU ratio | Frobenius | Entry / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| air | 2 | 5 | 1.56689 | 1.56925 | 518.3 | 1.000× | 4.21e-15 | 6.26e-16 |
| air | 4 | 5 | 1.44793 | 1.45199 | 518.3 | 1.081× | 4.21e-15 | 6.26e-16 |
| air | 8 | 5 | 1.37835 | 1.38287 | 518.3 | 1.135× | 4.21e-15 | 6.26e-16 |
| coating | 2 | 5 | 1.53076 | 1.53277 | 519.4 | 1.000× | 5.67e-15 | 2.44e-15 |
| coating | 4 | 5 | 1.25332 | 1.25559 | 519.4 | 1.221× | 5.67e-15 | 2.44e-15 |
| coating | 8 | 5 | 1.19002 | 1.19354 | 519.4 | 1.284× | 5.67e-15 | 2.44e-15 |
| absorber | 2 | 5 | 1.61887 | 1.61881 | 519.5 | 1.000× | 2.72e-15 | 1.77e-15 |
| absorber | 4 | 5 | 1.41415 | 1.41454 | 519.5 | 1.144× | 2.72e-15 | 1.77e-15 |
| absorber | 8 | 5 | 1.32025 | 1.32308 | 519.5 | 1.224× | 2.72e-15 | 1.77e-15 |

Use the widest supported path for standard-order far pairs. Keep the paired path for unsupported processors. The first pilot alone was inconclusive. Simultaneous solver load varied strongly during the second comparison as well. These matrix errors measure agreement with the scalar code, independent of surface discretization error.

## Reproduce in tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.kernel_pair --ghz 1.5 --count 64 --repeats 4 --stages 3 4 5 >results/damped_pilot.jsonl
nice -n 15 python -m checks.kernel_pair --ghz 3 --count 80 --repeats 5 --stages 3 4 5 >results/damped_3.jsonl
python -m checks.kernel_pair --ghz 3 --count 80 --repeats 5 --stages 3 4 5 >results/damped_isolated.jsonl
python -m checks.damped_report
python -m unittest checks.test_wide checks.test_material_kernel checks.test_dual
```
