# Sparse row windows for large systems

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota shared with development tests. A fresh process per rectangle. Prepare the same folded mesh and current selections as [the map tests](SELECTION.md). Use one serial loop or a four-worker pool per slab. Four workers use disjoint sets of test rows and share a source map. These are setup operations. The timing excludes physical integration, including the field solver. Every active face, row start, index and coefficient must agree with the original map. The [kernel test](../checks/test_row_windows.py) checks complex matrix values separately.

Current selects columns from a global CSR matrix. Colkeep extracts from CSC and retains the latest source selection across slabs. Slice does the same and sets up only the row starts visited by the native kernel. Fixed also gathers the half currents by direct indexing if every current has the same number of half edges. The latter two still reserve an array for the global starts. Only test maps use these windows. They cannot be passed to a general CSR routine.

Median milliseconds over three random orders. Each trial builds one lookup and takes three passes over the same enabled faces. Build is reported separately. Wall covers all passes. CPU includes the build. Report the maximum process RSS over the repeats and the wall ratio to current for the same workers.

| Model | GHz | Columns | Rows | Workers | Method | Build ms | Wall ms | CPU ms | Ratio | MiB | Map error |
|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|
| pec | 4 | 18,604 | 614 | 1 | current | 0.008 | 39.327 | 39.343 | 1.000× | 99.7 | 0 |
| pec | 4 | 18,604 | 614 | 1 | colkeep | 0.650 | 10.266 | 10.925 | 3.831× | 99.6 | 0 |
| pec | 4 | 18,604 | 614 | 1 | slice | 0.644 | 6.856 | 7.540 | 5.736× | 99.6 | 0 |
| pec | 4 | 18,604 | 614 | 1 | fixed | 0.831 | 4.060 | 4.956 | 9.686× | 99.6 | 0 |
| pec | 4 | 18,604 | 614 | 4 | current | 0.011 | 44.025 | 65.262 | 1.000× | 99.8 | 0 |
| pec | 4 | 18,604 | 614 | 4 | colkeep | 0.685 | 18.456 | 21.645 | 2.385× | 99.6 | 0 |
| pec | 4 | 18,604 | 614 | 4 | slice | 0.625 | 20.406 | 21.752 | 2.157× | 99.7 | 0 |
| pec | 4 | 18,604 | 614 | 4 | fixed | 0.812 | 18.242 | 20.430 | 2.413× | 99.6 | 0 |
| loaded | 4 | 37,208 | 614 | 1 | current | 0.009 | 121.458 | 121.492 | 1.000× | 117.3 | 0 |
| loaded | 4 | 37,208 | 614 | 1 | colkeep | 1.605 | 14.891 | 15.857 | 8.157× | 117.3 | 0 |
| loaded | 4 | 37,208 | 614 | 1 | slice | 1.649 | 11.584 | 13.401 | 10.485× | 117.3 | 0 |
| loaded | 4 | 37,208 | 614 | 1 | fixed | 1.885 | 6.518 | 8.017 | 18.635× | 117.3 | 0 |
| loaded | 4 | 37,208 | 614 | 4 | current | 0.008 | 140.617 | 209.154 | 1.000× | 117.3 | 0 |
| loaded | 4 | 37,208 | 614 | 4 | colkeep | 1.296 | 43.408 | 50.176 | 3.239× | 117.3 | 0 |
| loaded | 4 | 37,208 | 614 | 4 | slice | 1.542 | 36.640 | 39.319 | 3.838× | 117.3 | 0 |
| loaded | 4 | 37,208 | 614 | 4 | fixed | 1.679 | 34.135 | 37.585 | 4.119× | 117.3 | 0 |
| loaded | 6 | 46,600 | 756 | 1 | current | 0.011 | 617.082 | 616.743 | 1.000× | 185.5 | 0 |
| loaded | 6 | 46,600 | 756 | 1 | colkeep | 6.107 | 93.480 | 105.092 | 6.601× | 185.5 | 0 |
| loaded | 6 | 46,600 | 756 | 1 | slice | 4.973 | 22.672 | 26.348 | 27.218× | 185.5 | 0 |
| loaded | 6 | 46,600 | 756 | 1 | fixed | 7.673 | 26.646 | 34.335 | 23.158× | 185.5 | 0 |
| loaded | 6 | 46,600 | 756 | 4 | current | 0.008 | 687.990 | 1238.718 | 1.000× | 185.5 | 0 |
| loaded | 6 | 46,600 | 756 | 4 | colkeep | 5.345 | 157.816 | 181.392 | 4.359× | 185.5 | 0 |
| loaded | 6 | 46,600 | 756 | 4 | slice | 6.468 | 150.284 | 167.408 | 4.578× | 185.5 | 0 |
| loaded | 6 | 46,600 | 756 | 4 | fixed | 6.820 | 136.897 | 165.277 | 5.026× | 185.5 | 0 |
| pec | 10 | 58,900 | 475 | 1 | current | 0.008 | 522.634 | 518.647 | 1.000× | 239.8 | 0 |
| pec | 10 | 58,900 | 475 | 1 | colkeep | 5.018 | 50.146 | 57.426 | 10.422× | 239.8 | 0 |
| pec | 10 | 58,900 | 475 | 1 | slice | 7.393 | 24.184 | 31.591 | 21.611× | 239.8 | 0 |
| pec | 10 | 58,900 | 475 | 1 | fixed | 9.518 | 23.455 | 32.989 | 22.282× | 239.8 | 0 |
| pec | 10 | 58,900 | 475 | 4 | current | 0.009 | 492.740 | 960.046 | 1.000× | 239.8 | 0 |
| pec | 10 | 58,900 | 475 | 4 | colkeep | 6.657 | 73.569 | 109.579 | 6.698× | 239.8 | 0 |
| pec | 10 | 58,900 | 475 | 4 | slice | 7.341 | 61.443 | 78.374 | 8.019× | 239.8 | 0 |
| pec | 10 | 58,900 | 475 | 4 | fixed | 6.284 | 53.038 | 66.775 | 9.290× | 239.8 | 0 |
| loaded | 10 | 7,368 | 949 | 1 | current | 0.009 | 217.838 | 217.826 | 1.000× | 358.8 | 0 |
| loaded | 10 | 7,368 | 949 | 1 | colkeep | 14.648 | 24.102 | 37.655 | 9.038× | 358.8 | 0 |
| loaded | 10 | 7,368 | 949 | 1 | slice | 12.735 | 8.171 | 19.631 | 26.660× | 358.8 | 0 |
| loaded | 10 | 7,368 | 949 | 1 | fixed | 13.098 | 6.861 | 20.308 | 31.751× | 358.8 | 0 |
| loaded | 10 | 7,368 | 949 | 4 | current | 0.008 | 200.810 | 436.997 | 1.000× | 358.8 | 0 |
| loaded | 10 | 7,368 | 949 | 4 | colkeep | 14.370 | 43.520 | 74.090 | 4.614× | 358.8 | 0 |
| loaded | 10 | 7,368 | 949 | 4 | slice | 12.757 | 17.295 | 34.327 | 11.611× | 358.8 | 0 |
| loaded | 10 | 7,368 | 949 | 4 | fixed | 23.405 | 21.332 | 52.795 | 9.413× | 358.8 | 0 |
| loaded | 10 | 117,800 | 949 | 1 | current | 0.014 | 3417.702 | 3413.995 | 1.000× | 369.8 | 0 |
| loaded | 10 | 117,800 | 949 | 1 | colkeep | 12.909 | 289.799 | 303.209 | 11.793× | 369.8 | 0 |
| loaded | 10 | 117,800 | 949 | 1 | slice | 13.347 | 49.786 | 65.306 | 68.647× | 369.8 | 0 |
| loaded | 10 | 117,800 | 949 | 1 | fixed | 12.611 | 42.250 | 57.338 | 80.893× | 369.8 | 0 |
| loaded | 10 | 117,800 | 949 | 4 | current | 0.008 | 3147.363 | 6597.255 | 1.000× | 369.8 | 0 |
| loaded | 10 | 117,800 | 949 | 4 | colkeep | 15.298 | 341.987 | 613.253 | 9.203× | 369.8 | 0 |
| loaded | 10 | 117,800 | 949 | 4 | slice | 13.713 | 354.119 | 389.588 | 8.888× | 369.8 | 0 |
| loaded | 10 | 117,800 | 949 | 4 | fixed | 17.358 | 284.106 | 359.483 | 11.078× | 369.8 | 0 |

## Reproduce

Use the last command to rescore the [raw timings](row_windows.jsonl).

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.row_windows pec 4 --leaf 1280 --width 0 || exit
  python -m checks.row_windows loaded 4 --leaf 2048 --width 0 || exit
  python -m checks.row_windows loaded 6 --leaf 2048 --width 8 || exit
  python -m checks.row_windows pec 10 --leaf 1280 --width 16 || exit
  python -m checks.row_windows loaded 10 --leaf 2048 --width 1 || exit
  python -m checks.row_windows loaded 10 --leaf 2048 --width 16 || exit
) >results/row_windows.jsonl
python -m checks.window_report
~~~
