# Physical coating beyond the full surface mesh limit

Use the [100 inch body](DESKTOP.md) with the physical layer. Cover the conductor with 2 mm of material of relative permittivity 2.72 − 0.08j and relative permeability 1.15 − 0.02j. Use the survey settings with flat caps on the sharp ridges, then try one coarser spacing. The public solver stopped before meshing the 10 GHz model with this message.

> About 1,402,207 currents would exceed the surface mesh limit. Check units and frequency

## Measured wedge sizes

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One low-priority BLAS thread with other work in progress. Wall seconds, process CPU seconds and peak RSS cover input, scene setup, clearance detection, meshing one of eight sectors and making estimates. No field was computed. The area screen uses the total interface area. It does not count traces on the finished mesh. F is the actual face count of one wedge of the remeshed metal support before fitting. There are 3/2 edges per triangle after replication. Use one electric current on each metal edge, plus one electric and one magnetic current on a matching copy of the skin. Thus the count is 8 × F × 9/2, before any extra faces at beveled ridges.

| GHz | Spacing λ | Side mm | Area screen | F | Base currents | Wall s | CPU s | MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 0.208 | 11.74905 | 126,198 | 6,048 | 217,728 | 32.06 | 4.36 | 95.7 |
| 4 | 0.208 | 8.81179 | 224,353 | 9,999 | 359,964 | 11.29 | 6.10 | 94.1 |
| 6 | 0.208 | 5.87452 | 504,794 | 23,679 | 852,444 | 14.87 | 5.68 | 94.7 |
| 8 | 0.208 | 4.40589 | 897,412 | 39,428 | 1,419,408 | 47.42 | 12.67 | 103.6 |
| 10 | 0.208 | 3.52471 | 1,402,207 | 56,683 | 2,040,588 | 22.75 | 14.73 | 114.5 |
| 10 | 0.24 | 4.06698 | 1,053,213 | 43,487 | 1,565,532 | 26.70 | 14.70 | 106.7 |

## Cost model check

Approximate the four one-dimensional representations by equally sized systems, each with one eighth of the unknowns. A fifth system, used twice, has a quarter. Ignore the small imbalance due to rows on symmetry planes. Compare this model with the actual completed **plans** using the full capped mesh and symmetry. Show signed percent differences relative to those plans. Min RAM refers to the solver’s budget for active panels with paging. The rank-dependent memory and disk sizes and the four-thread run time are estimates in both cases.

| GHz | Full currents | Δ currents | Δ seconds | Δ min RAM | Δ RAM | Δ disk |
|---:|---:|---:|---:|---:|---:|---:|
| 3 | 220,848 | -1.413% | -4.179% | -6.983% | -6.769% | -2.684% |
| 4 | 364,620 | -1.277% | -3.502% | -9.192% | -6.117% | -2.166% |

## Forecasts at the measured mesh sizes

Use 181 symmetry-reduced look directions for the full sweep, four workers, 2 wave regions, symmetric storage, complex64, tolerance 3e-05 and 2048 currents per leaf. GB means decimal gigabytes. Disk assumes ordinary storage before the optional packing savings. Also show the leaf with the smallest planned RAM minimum among 128, 256, 512, 1024, 1280, 1536, 2048, 3072, 4096. Changing the leaf can also change interpolation ranks and total work.

| GHz | Spacing λ | Hours | RAM GB | Min GB | Disk GB | Smallest min GB | Leaf there |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 0.208 | 0.907 | 6.255 | 4.787 | 13.438 | 2.115 | 128 |
| 4 | 0.208 | 2.587 | 10.696 | 6.940 | 26.536 | 2.585 | 128 |
| 6 | 0.208 | 15.602 | 33.201 | 17.911 | 90.859 | 5.473 | 128 |
| 8 | 0.208 | 45.090 | 61.111 | 25.959 | 185.235 | 8.904 | 128 |
| 10 | 0.208 | 95.910 | 107.244 | 49.141 | 317.260 | 13.154 | 128 |
| 10 | 0.24 | 55.283 | 71.048 | 30.777 | 214.143 | 9.879 | 128 |

The public mesh guard is an implementation limit. Even where this one-wedge calculation finishes, it does not check the final bevel, surface intersections, symmetry of the current basis, quadrature or field accuracy. Future changes to compression or the mesher can change all forecasts. These are resource planning numbers, with no measured full solve at 10 GHz for this physical coating.

## Reproduce from tools/FULL_WAVE

Regenerate `large_plans.jsonl` following [DESKTOP](DESKTOP.md). Then run

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  for ghz in 3 4 6 8 10; do
    nice -n 19 python -m checks.layer_capacity "$ghz" || exit
  done
  nice -n 19 python -m checks.layer_capacity 10 --spacing .24
) >results/layer_capacity.jsonl
python -m checks.layer_capacity_report
~~~
