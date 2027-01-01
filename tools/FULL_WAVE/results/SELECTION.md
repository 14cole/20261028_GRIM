# Locating active triangle halves before integration

On a single logical worker, perform the same sparse selections as the four native workers for one physical rectangle at the middle of the 100 inch rocket. The rectangle has one test leaf. Source leaves start in the middle. Use the historical survey order and 100 + 15j Ω for loaded. All measurements are on Linux x64 under a four-core quota. Mini shared the host at low priority during the 4 GHz revised external timing. The other measurements are serial.

Current restricts a CSR map by column and locates active faces by scanning all triangles. Col takes a CSC copy and extracts active faces from each slice before returning a CSR map. Keep reuses a source selection after exact index comparison. Colkeep does both. Take the median for each timer, in milliseconds. Build constructs the initial copy. Work is the time in the source and test calls, including the first. CPU includes the build. No quadrature or field calculation is timed. MiB includes meshing and checking every face index and signed map against the original. A changed entry fails the measurement. Each rectangle has a fresh process.

## Mini pec at 3 GHz with 12,184 source columns

AMD EPYC 9V74 80-Core Processor. 24,768 currents, 411 physical rows, 1 slabs. 5 selections, 8,476 active faces and 25,190 half currents including repeats. 4 cycles in shuffled order.

| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| current | 0.007 | 2.068 | 4.583 | 6.633 | 6.657 | 1.000× | 86.1 | 0 |
| keep | 0.007 | 11.412 | 13.213 | 34.406 | 17.554 | 0.379× | 86.1 | 0 |
| col | 0.515 | 2.334 | 1.319 | 3.605 | 4.122 | 1.615× | 86.1 | 0 |
| colkeep | 0.597 | 2.868 | 1.607 | 4.626 | 5.196 | 1.281× | 86.1 | 0 |

## Mini loaded at 4 GHz with 37,208 source columns

AMD EPYC 9V74 80-Core Processor. 75,024 currents, 614 physical rows, 3 slabs. 15 selections, 37,588 active faces and 224,476 half currents including repeats. 4 cycles in shuffled order.

| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| current | 0.022 | 23.689 | 54.714 | 78.438 | 57.786 | 1.000× | 111.7 | 0 |
| keep | 0.006 | 5.233 | 54.104 | 59.353 | 42.933 | 1.346× | 111.7 | 0 |
| col | 1.431 | 32.751 | 7.118 | 39.926 | 31.448 | 1.838× | 111.7 | 0 |
| colkeep | 2.954 | 7.996 | 16.460 | 23.552 | 19.595 | 2.949× | 111.7 | 0 |

## Repeat in tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.pick pec 3 --leaf 1280 --width 0 --workers 4 --cycles 4 || exit
  nice -n 19 python -m checks.pick loaded 4 --leaf 2048 --width 0 --workers 4 --cycles 4 || exit
) >results/pick_mini.jsonl
python -m checks.pick_report results/pick_mini.jsonl
~~~
