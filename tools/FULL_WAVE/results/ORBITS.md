# Writing all symmetry sectors from one physical panel

Use the 100 inch GRIM assembly rocket with the historical mesh ordering and survey resolution. PEC uses the combined field. Loaded uses a local 100 + 15j Ω boundary. Retain the last physical test strip on the first half of the body and the listed source leaves on its right. Reuse the same integrated slabs for every candidate. Wall and process CPU times cover map preparation, signed reduction, casting to single precision and, for PEC, the independent double precision test. They exclude the common mesh and quadrature. MiB is peak RSS through scoring including all retained inputs and the control. Take medians, including the initial pass. The first cycle starts with the control, later cycles use shuffled order. Each rectangle is one process.

Ordinary does one reduction per signed map per slab. One dispatches the maps together and writes directly into the final arrays. The numbered variants also divide each output into equal fractions, chosen to keep roughly the stated number of physical input columns in cache. Values are folded in their original order. Error is peak absolute change of any matrix entry. Check is maximum relative Frobenius change of the projected sample rows. The reciprocal path checks full rows separately. No currents are solved here.

Linux x64 on a four-core quota. The one-worker processes run at low priority during the [revised](../METHOD.md) 4 GHz timing. They isolate CPU work only. Other trials use the same thread count for the BLAS and native kernels.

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

## Repeat in tools/FULL_WAVE

Developer trial uses Zig 0.13.0. The solver needs the bundled libraries only.

~~~bash
(
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 python -m checks.orbit_trial pec 3 --leaf 1280 --width 2 --cycles 3 --threads 1 --tiles 0 8192 2048 || exit
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 python -m checks.orbit_trial loaded 3 --leaf 2048 --width 2 --cycles 3 --threads 1 --tiles 0 8192 2048 || exit
) >results/orbit_mini.jsonl
python -m checks.orbit_report results/orbit_mini.jsonl
~~~
