# Writing all symmetry sectors from one physical panel

Use the 100 inch GRIM assembly rocket with the historical mesh ordering and survey resolution. PEC uses the combined field. Loaded uses a local 100 + 15j Ω boundary. Retain the last physical test strip on the first half of the body and the listed source leaves on its right. Reuse the same integrated slabs for every candidate. Wall and process CPU times cover map preparation, signed reduction, casting to single precision and, for PEC, the independent double precision test. They exclude the common mesh and quadrature. MiB is peak RSS through scoring including all retained inputs and the control. Take medians, including the initial pass. The first cycle starts with the control, later cycles use shuffled order. Each rectangle is one process.

Ordinary does one reduction per signed map per slab. One dispatches the maps together and writes directly into the final arrays. The numbered variants also divide each output into equal fractions, chosen to keep roughly the stated number of physical input columns in cache. Values are folded in their original order. Error is peak absolute change of any matrix entry. Check is maximum relative Frobenius change of the projected sample rows. The reciprocal path checks full rows separately. No currents are solved here.

Linux x64 on a four-core quota. The one-worker processes run at low priority during the [revised](../METHOD.md) 4 GHz timing. They isolate CPU work only. Other trials use the same thread count for the BLAS and native kernels. Short checks and one lower-priority volume study shared the host.

## 1. pec at 3 GHz with 1 worker(s)

AMD EPYC 9V74 80-Core Processor. 24,768 currents. Test strip 3 of 8 from zero. Source leaves [4, 6). 411 physical rows × 6,136 columns in 1 slab(s).

| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 3 | 0.1222 | 0.0823 | 1.000× | 203.1 | 0 | 0 |
| One | 3 | 0.0665 | 0.0467 | 1.760× | 203.1 | 0 | 0 |
| 8192 | 3 | 0.0532 | 0.0443 | 1.857× | 203.1 | 0 | 0 |
| 2048 | 3 | 0.0641 | 0.0428 | 1.924× | 203.1 | 0 | 0 |

## 2. loaded at 3 GHz with 1 worker(s)

AMD EPYC 9V74 80-Core Processor. 49,536 currents. Test strip 3 of 8 from zero. Source leaves [4, 6). 821 physical rows × 12,272 columns in 2 slab(s).

| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 3 | 0.2845 | 0.2172 | 1.000× | 494.3 | 0 | – |
| One | 3 | 0.1620 | 0.1126 | 1.930× | 494.3 | 0 | – |
| 8192 | 3 | 0.1940 | 0.1310 | 1.658× | 494.3 | 0 | – |
| 2048 | 3 | 0.1610 | 0.1211 | 1.794× | 494.3 | 0 | – |

## 3. pec at 4 GHz with 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 37,512 currents. Test strip 3 of 8 from zero. Source leaves [4, 8). 614 physical rows × 18,604 columns in 2 slab(s).

| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 4 | 0.2411 | 0.4485 | 1.000× | 545.1 | 0 | 0 |
| One | 4 | 0.0992 | 0.2289 | 1.959× | 545.1 | 0 | 0 |
| 8192 | 4 | 0.0774 | 0.2027 | 2.212× | 545.1 | 0 | 0 |
| 2048 | 4 | 0.0922 | 0.1975 | 2.270× | 545.1 | 0 | 0 |

## 4. loaded at 4 GHz with 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 75,024 currents. Test strip 7 of 16 from zero. Source leaves [8, 16). 614 physical rows × 37,208 columns in 3 slab(s).

| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 4 | 0.3203 | 0.5704 | 1.000× | 920.0 | 0 | – |
| One | 4 | 0.1001 | 0.2490 | 2.291× | 920.0 | 0 | – |
| 8192 | 4 | 0.0977 | 0.2523 | 2.260× | 920.0 | 0 | – |
| 2048 | 4 | 0.1611 | 0.4064 | 1.404× | 920.0 | 0 | – |

## 5. loaded at 6 GHz with 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 187,464 currents. Test strip 15 of 32 from zero. Source leaves [16, 28). 756 physical rows × 69,968 columns in 7 slab(s).

| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 4 | 1.0137 | 1.8143 | 1.000× | 1981.1 | 0 | – |
| One | 4 | 0.5194 | 1.4185 | 1.279× | 1981.1 | 0 | – |
| 8192 | 4 | 0.4642 | 1.2714 | 1.427× | 1981.1 | 0 | – |
| 2048 | 4 | 0.5357 | 1.4599 | 1.243× | 1981.1 | 0 | – |

## 6. pec at 10 GHz with 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 237,204 currents. Test strip 31 of 64 from zero. Source leaves [32, 48). 475 physical rows × 58,900 columns in 4 slab(s).

| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 4 | 0.4556 | 0.8141 | 1.000× | 1379.5 | 0 | 0 |
| One | 4 | 0.2455 | 0.6396 | 1.273× | 1379.5 | 0 | 0 |
| 8192 | 4 | 0.2733 | 0.6436 | 1.265× | 1379.5 | 0 | 0 |
| 2048 | 4 | 0.2002 | 0.5246 | 1.552× | 1379.5 | 0 | 0 |

## 7. loaded at 10 GHz with 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 474,408 currents. Test strip 31 of 64 from zero. Source leaves [32, 48). 949 physical rows × 117,800 columns in 14 slab(s).

| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 4 | 2.2536 | 4.1420 | 1.000× | 4156.2 | 0 | – |
| One | 4 | 0.6509 | 1.9063 | 2.173× | 4156.2 | 0 | – |
| 8192 | 4 | 0.7933 | 2.2949 | 1.805× | 4156.2 | 0 | – |
| 2048 | 4 | 0.8733 | 2.5446 | 1.628× | 4156.2 | 0 | – |

## 8. loaded at 10 GHz with 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 474,408 currents. Test strip 31 of 64 from zero. Source leaves [32, 33). 949 physical rows × 7,368 columns in 1 slab(s).

| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 4 | 0.1573 | 0.2957 | 1.000× | 976.2 | 0 | – |
| One | 4 | 0.0567 | 0.1470 | 2.012× | 976.2 | 0 | – |
| 8192 | 4 | 0.0498 | 0.1291 | 2.291× | 976.2 | 0 | – |
| 2048 | 4 | 0.0680 | 0.1666 | 1.775× | 976.2 | 0 | – |

## Repeat in tools/FULL_WAVE

Developer trial uses Zig 0.13.0. The solver needs the bundled libraries only.

~~~bash
(
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 python -m checks.orbit_trial pec 3 --leaf 1280 --width 2 --cycles 3 --threads 1 --tiles 0 8192 2048 || exit
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 python -m checks.orbit_trial loaded 3 --leaf 2048 --width 2 --cycles 3 --threads 1 --tiles 0 8192 2048 || exit
) >results/orbit_mini.jsonl
(
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.orbit_trial pec 4 --leaf 1280 --width 0 --cycles 4 --threads 4 --tiles 0 8192 2048 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.orbit_trial loaded 4 --leaf 2048 --width 0 --cycles 4 --threads 4 --tiles 0 8192 2048 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.orbit_trial loaded 6 --leaf 2048 --width 12 --cycles 4 --threads 4 --tiles 0 8192 2048 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.orbit_trial pec 10 --leaf 1280 --width 16 --cycles 4 --threads 4 --tiles 0 8192 2048 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.orbit_trial loaded 10 --leaf 2048 --width 16 --cycles 4 --threads 4 --tiles 0 8192 2048 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.orbit_trial loaded 10 --leaf 2048 --width 1 --cycles 4 --threads 4 --tiles 0 8192 2048 || exit
) >results/orbit_sweeps.jsonl
python -m checks.orbit_report results/orbit_mini.jsonl results/orbit_sweeps.jsonl
~~~
