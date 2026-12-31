# 10 GHz impedance sweep

Linux x64, AMD EPYC 9V74 80-Core Processor, 4 threads on a four-core quota, one fresh process for the full 100 inch GRIM assembly rocket. Short experiments and lower-priority single-thread runs shared the CPU and file cache. The sweep covers 360 azimuths on the equatorial cut. The local boundary condition is 100 + 15j ohms, with separate electric and magnetic currents. No volumetric layer is represented here. For a resolved material layer see [the separate experiments](COATING.md).

**Absolute error is unknown.** This geometry has no external field control at 10 GHz. Check each diagnostic independently. An interior cancellation error is a fraction of the incident field. The projected residual checks directly integrated rows. Neither bounds the error in a weak RCS value.

Wall time includes meshing, all polarizations, the direct factors, field evaluation and diagnostics. Compare with one hour per frequency. Memory is peak process RSS. Scratch is high-water temporary disk, including any factor paging. Decimal GB. The operating system can use additional RAM as a file cache.

| Run | Currents | Wall s | Hours | MiB | Scratch GB | Residual | Reciprocity / peak | Interior max | Interior RMS |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded10 | 474,408 | 10578.09 | 2.938 | 11624.7 | 23.94 | 2.602e-06 | 7.356e-16 | 0.11541 | 0.028633 |

## loaded10

60,720 physical test rows, 8 symmetry operations, 181 independent directions. The sector sizes are 59301, 59301, 118602, 59301, 59301. The largest compressed rank was 4,221. The assembled matrix used 23.936 GB. Summing all factor sizes gives 32.875 GB, including factors released before building the next. Total temporary transfers were 73.24 GB written and 307.20 GB read. The planner predicted 41240.42 s and budgeted 13.553 GB for memory.

The time exceeded one hour by 6978.09 s. Factorization alone took 4701.38 s. The work file received 9.13 GB in completed factor arrays. Solving the independent directions in groups of at most 12 required repeated reads of those arrays.

Accepted 42 of 79 interpolation trials. Integrated 10,783,846,872 of 28,806,053,760 possible physical entries before accounting for transpose symmetry in the denominator. The [field samples](large_skin.csv) give VV, HH, VH and HV in meters, exp(+jwt), phase at the mesh origin. RCS = 4π|F|². The cross channels vanish in this symmetry plane. Maximum observed leakage 1.5855e-15 m.

### Warnings

* Scratch cap below 40.33 GB forecast. Compressed blocks may exceed available storage
* The estimated factors exceed RAM. Completed blocks can move to disk. Large ranks or dense fallback can still exceed the working budget

### Selected timings

| Stage | s |
|:---|---:|
| Mesh | 14.60 |
| probe setup | 3.31 |
| assembly | 1505.25 |
| verification rows | 67.27 |
| reduction | 487.51 |
| compression | 1271.30 |
| interpolation | 177.99 |
| early merge | 1563.09 |
| factor | 4701.38 |
| excitation | 14.66 |
| wave write | 2.97 |
| projection | 12.53 |
| selection | 0.28 |
| solve | 684.83 |
| residual | 8.34 |
| expansion | 0.77 |
| probe field | 15.07 |
| far field | 23.37 |
| wave read | 30.37 |

## Reproduce from tools/FULL_WAVE

The initial sweep used 6dd2787. Its implementation predates packed work files, the newer processor paths and recalibration of the time estimate. Restore that implementation for historical performance. Use the present comparison script. Omit `--collect` to use the archived samples.

```bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4
python -m checks.coated_suite loaded spectrum --ghz 10 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"scratch_dir":"scratch","scratch_gb":29.3,"leaf_size":2048}' >results/loaded10.jsonl
python -m checks.large_skin --collect loaded10
```
