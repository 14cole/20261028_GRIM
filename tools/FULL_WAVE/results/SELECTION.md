# Locating active triangle halves before integration

On a single logical worker, perform the same sparse selections as the four native workers for one physical rectangle at the middle of the 100 inch rocket. The rectangle has one test leaf. Source leaves start in the middle. Use the historical survey order and 100 + 15j Ω for loaded. All measurements are on Linux x64 under a four-core quota. Mini shared the host at low priority during the 4 GHz revised external timing. Detail processes ran one at a time, sharing the host with development tests.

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

## Detail pec at 4 GHz with 18,604 source columns

AMD EPYC 9V74 80-Core Processor. 37,512 currents, 614 physical rows, 2 slabs. 10 selections, 25,361 active faces and 75,644 half currents including repeats. 5 cycles in shuffled order.

| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| current | 0.006 | 5.895 | 7.677 | 14.201 | 14.215 | 1.000× | 93.3 | 0 |
| keep | 0.005 | 2.141 | 7.184 | 9.335 | 9.344 | 1.521× | 93.3 | 0 |
| col | 0.572 | 6.993 | 2.826 | 8.882 | 9.354 | 1.520× | 93.3 | 0 |
| colkeep | 0.744 | 3.593 | 1.942 | 6.304 | 7.280 | 1.953× | 93.3 | 0 |

## Detail loaded at 4 GHz with 37,208 source columns

AMD EPYC 9V74 80-Core Processor. 75,024 currents, 614 physical rows, 3 slabs. 15 selections, 37,588 active faces and 224,476 half currents including repeats. 5 cycles in shuffled order.

| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| current | 0.007 | 15.978 | 24.203 | 39.305 | 39.311 | 1.000× | 107.9 | 0 |
| keep | 0.008 | 5.552 | 21.196 | 29.157 | 29.166 | 1.348× | 107.9 | 0 |
| col | 1.954 | 16.784 | 6.264 | 22.243 | 23.963 | 1.641× | 107.9 | 0 |
| colkeep | 1.520 | 5.028 | 4.468 | 10.058 | 11.582 | 3.394× | 107.9 | 0 |

## Detail loaded at 6 GHz with 46,600 source columns

AMD EPYC 9V74 80-Core Processor. 187,464 currents, 756 physical rows, 5 slabs. 25 selections, 78,680 active faces and 467,512 half currents including repeats. 5 cycles in shuffled order.

| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| current | 0.007 | 43.667 | 91.053 | 136.952 | 136.970 | 1.000× | 169.7 | 0 |
| keep | 0.006 | 9.068 | 88.647 | 97.874 | 97.855 | 1.400× | 169.7 | 0 |
| col | 4.991 | 31.433 | 14.152 | 46.604 | 52.577 | 2.605× | 169.7 | 0 |
| colkeep | 4.026 | 6.660 | 14.559 | 21.848 | 25.875 | 5.293× | 169.7 | 0 |

## Detail pec at 10 GHz with 58,900 source columns

AMD EPYC 9V74 80-Core Processor. 237,204 currents, 475 physical rows, 4 slabs. 20 selections, 158,297 active faces and 472,150 half currents including repeats. 5 cycles in shuffled order.

| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| current | 0.007 | 47.074 | 87.268 | 134.378 | 134.374 | 1.000× | 213.1 | 0 |
| keep | 0.005 | 12.578 | 87.216 | 98.338 | 98.344 | 1.366× | 213.1 | 0 |
| col | 8.830 | 57.924 | 15.588 | 76.569 | 85.816 | 1.566× | 213.1 | 0 |
| colkeep | 8.350 | 12.910 | 15.926 | 28.159 | 34.733 | 3.869× | 213.1 | 0 |

## Detail loaded at 10 GHz with 7,368 source columns

AMD EPYC 9V74 80-Core Processor. 474,408 currents, 949 physical rows, 1 slabs. 5 selections, 3,003 active faces and 16,634 half currents including repeats. 5 cycles in shuffled order.

| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| current | 0.006 | 13.802 | 47.874 | 62.369 | 62.376 | 1.000× | 320.6 | 0 |
| keep | 0.006 | 11.115 | 43.549 | 54.675 | 54.685 | 1.141× | 320.6 | 0 |
| col | 11.039 | 2.464 | 6.259 | 9.176 | 20.219 | 3.085× | 320.6 | 0 |
| colkeep | 11.065 | 3.790 | 4.397 | 8.156 | 24.911 | 2.504× | 320.6 | 0 |

## Detail loaded at 10 GHz with 117,800 source columns

AMD EPYC 9V74 80-Core Processor. 474,408 currents, 949 physical rows, 14 slabs. 70 selections, 552,839 active faces and 3,300,298 half currents including repeats. 5 cycles in shuffled order.

| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| current | 0.007 | 346.303 | 668.605 | 1049.471 | 1049.373 | 1.000× | 319.6 | 0 |
| keep | 0.006 | 27.598 | 771.020 | 796.185 | 795.046 | 1.320× | 319.6 | 0 |
| col | 11.549 | 266.615 | 81.337 | 343.103 | 353.126 | 2.972× | 319.6 | 0 |
| colkeep | 13.871 | 23.118 | 70.872 | 89.627 | 102.365 | 10.251× | 319.6 | 0 |

## Repeat in tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.pick pec 3 --leaf 1280 --width 0 --workers 4 --cycles 4 || exit
  nice -n 19 python -m checks.pick loaded 4 --leaf 2048 --width 0 --workers 4 --cycles 4 || exit
) >results/pick_mini.jsonl
(
  python -m checks.pick pec 4 --leaf 1280 --width 0 --workers 4 --cycles 5 || exit
  python -m checks.pick loaded 4 --leaf 2048 --width 0 --workers 4 --cycles 5 || exit
  python -m checks.pick loaded 6 --leaf 2048 --width 8 --workers 4 --cycles 5 || exit
  python -m checks.pick pec 10 --leaf 1280 --width 16 --workers 4 --cycles 5 || exit
  python -m checks.pick loaded 10 --leaf 2048 --width 1 --workers 4 --cycles 5 || exit
  python -m checks.pick loaded 10 --leaf 2048 --width 16 --workers 4 --cycles 5 || exit
) >results/pick_detail.jsonl
python -m checks.pick_report results/pick_mini.jsonl results/pick_detail.jsonl
~~~
