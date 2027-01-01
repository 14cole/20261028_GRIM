# Selecting the scatter path and radial denominator

On this branch at `d2628ab20d6528a56ebc542358f8e6efd5b55eec`, keep the same three-by-three far quadrature, panel order, near and self terms. Original selects electric or dual currents in the vector routine. Fixed specializes that choice and the gradient at compile time. Signed adds a table of the single signed destination of each active half, falling back when any half has several destinations. Divide uses Fixed and a single reciprocal of the square root to form both 1/R and 1/R². Newton instead uses the AVX-512 reciprocal square-root estimate and two Newton steps for eight lanes, the Divide form for four. Joint uses both Newton and Signed. The tested ranges are finite. Neither roundoff nor cost outside them is established here.

Use the 100 inch rocket, historical survey ordering, four-core quota on Linux x64. Take a contiguous axial slab starting at the middle of the physical tests or evenly spaced rows from the whole body (sample). Use all source columns, or when a width is specified take that many starting at the middle. Loaded means a 100 + 15j Ω impedance with two currents. Mini uses one low-priority worker during the revised 4 GHz external comparison. Take the median of shuffled trials after loading the panel cache against the portable kernel. Order starts with Original in the first cycle. Native and BLAS worker counts are equal. CPU and wall seconds cover one submatrix, including output and map preparation. RSS in MiB includes the retained reference, the first Original of the given width and scoring. Each set of rectangles starts a new process.

Check all complex entries against Original at the same width and against the portable path with the batched quadrature disabled. Report relative Frobenius and absolute maximum differences. These are kernel checks. There is no field or mesh error measure here.

## pec 1.5 GHz slab on 1 worker(s)

AMD EPYC 9V74 80-Core Processor. 6,636 currents, 48 rows × 6,636 columns. 3 cycles per lane count.

| Lanes | Variant | Wall s | CPU s | CPU ratio | MiB | Original rel | Original max | Portable rel | Portable max |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | original | 0.3017 | 0.2357 | 1.000× | 97.2 | 0 | 0 | 4.84e-15 | 4.51e-16 |
| 8 | fixed | 0.2603 | 0.1946 | 1.211× | 97.2 | 0 | 0 | 4.84e-15 | 4.51e-16 |
| 8 | signed | 0.2407 | 0.2031 | 1.160× | 97.2 | 0 | 0 | 4.84e-15 | 4.51e-16 |
| 8 | divide | 0.2084 | 0.1698 | 1.388× | 97.2 | 1.45e-16 | 8.68e-18 | 4.84e-15 | 4.51e-16 |
| 8 | newton | 0.3053 | 0.2436 | 0.967× | 97.2 | 7.9e-16 | 2.08e-17 | 4.88e-15 | 4.51e-16 |
| 8 | joint | 0.2222 | 0.1820 | 1.295× | 97.2 | 7.9e-16 | 2.08e-17 | 4.88e-15 | 4.51e-16 |

## loaded 1.5 GHz slab on 1 worker(s)

AMD EPYC 9V74 80-Core Processor. 13,272 currents, 48 rows × 13,272 columns. 3 cycles per lane count.

| Lanes | Variant | Wall s | CPU s | CPU ratio | MiB | Original rel | Original max | Portable rel | Portable max |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | original | 0.8223 | 0.5958 | 1.000× | 122.2 | 0 | 0 | 2.66e-15 | 4.44e-16 |
| 8 | fixed | 0.6772 | 0.5081 | 1.172× | 122.2 | 0 | 0 | 2.66e-15 | 4.44e-16 |
| 8 | signed | 0.6062 | 0.4769 | 1.249× | 122.2 | 0 | 0 | 2.66e-15 | 4.44e-16 |
| 8 | divide | 0.6353 | 0.5426 | 1.098× | 122.2 | 8.77e-17 | 8.85e-18 | 2.66e-15 | 4.44e-16 |
| 8 | newton | 0.6034 | 0.4886 | 1.219× | 122.2 | 4.3e-16 | 2.02e-17 | 2.68e-15 | 4.44e-16 |
| 8 | joint | 0.7809 | 0.5560 | 1.072× | 122.2 | 4.3e-16 | 2.02e-17 | 2.68e-15 | 4.44e-16 |

## Reproduce in tools/FULL_WAVE

Developer test. Use Zig 0.13.0 and a host with the tested vector widths. Require the pinned commit in local Git history. The script builds a separate library under scratch. The shipped solver never loads these experiments.

~~~bash
git cat-file -e d2628ab20d6528a56ebc542358f8e6efd5b55eec || git fetch --no-tags origin d2628ab20d6528a56ebc542358f8e6efd5b55eec
python -m checks.pair_kernel
(
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 python -m checks.pair_trial pec 1.5 --threads 1 --cycles 3 --rows 48 --shape slab --width 0 --lanes 8 || exit
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 python -m checks.pair_trial loaded 1.5 --threads 1 --cycles 3 --rows 48 --shape slab --width 0 --lanes 8 || exit
) >results/pair_mini.jsonl
python -m checks.pair_report results/pair_mini.jsonl
~~~
