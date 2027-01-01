# Selecting the scatter path and radial denominator

On this branch at `d2628ab20d6528a56ebc542358f8e6efd5b55eec`, keep the same three-by-three far quadrature, panel order, near and self terms. Original selects electric or dual currents in the vector routine. Fixed specializes that choice and the gradient at compile time. Signed adds a table of the single signed destination of each active half, falling back when any half has several destinations. Divide uses Fixed and a single reciprocal of the square root to form both 1/R and 1/R². Newton instead uses the AVX-512 reciprocal square-root estimate and two Newton steps for eight lanes, the Divide form for four. Joint uses both Newton and Signed. The tested ranges are finite. Neither roundoff nor cost outside them is established here.

Use the 100 inch rocket, historical survey ordering, four-core quota on Linux x64. The larger panels shared the host with low-priority development tests. Take a contiguous axial slab starting at the middle of the physical tests or evenly spaced rows from the whole body (sample). Use all source columns, or when a width is specified take that many starting at the middle. Loaded means a 100 + 15j Ω impedance with two currents. Mini uses one low-priority worker during the revised 4 GHz external comparison. Take the median of shuffled trials after loading the panel cache against the portable kernel. Order starts with Original in the first cycle. Native and BLAS worker counts are equal. CPU and wall seconds cover one submatrix, including output and map preparation. RSS in MiB includes the retained reference, the first Original of the given width and scoring. Each set of rectangles starts a new process.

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

## pec 4 GHz slab on 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 37,512 currents, 128 rows × 37,512 columns. 4 cycles per lane count.

| Lanes | Variant | Wall s | CPU s | CPU ratio | MiB | Original rel | Original max | Portable rel | Portable max |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | original | 0.6901 | 1.9127 | 1.000× | 407.3 | 0 | 0 | 6.56e-15 | 6.8e-16 |
| 8 | fixed | 0.8971 | 2.5822 | 0.741× | 407.3 | 0 | 0 | 6.56e-15 | 6.8e-16 |
| 8 | signed | 0.7461 | 2.2056 | 0.867× | 407.3 | 0 | 0 | 6.56e-15 | 6.8e-16 |
| 8 | divide | 0.7834 | 2.3172 | 0.825× | 407.3 | 1.8e-16 | 8.67e-18 | 6.56e-15 | 6.8e-16 |
| 8 | newton | 0.8389 | 2.4550 | 0.779× | 407.3 | 2.32e-15 | 2.88e-17 | 6.83e-15 | 6.8e-16 |
| 8 | joint | 0.6023 | 1.7649 | 1.084× | 407.3 | 2.32e-15 | 2.88e-17 | 6.83e-15 | 6.8e-16 |
| 4 | original | 0.8791 | 2.6583 | 1.000× | 407.3 | 0 | 0 | 6.56e-15 | 6.8e-16 |
| 4 | fixed | 0.7203 | 2.0668 | 1.286× | 407.3 | 0 | 0 | 6.56e-15 | 6.8e-16 |
| 4 | signed | 0.7159 | 2.0876 | 1.273× | 407.3 | 0 | 0 | 6.56e-15 | 6.8e-16 |
| 4 | divide | 0.9124 | 2.7520 | 0.966× | 407.3 | 1.83e-16 | 8.67e-18 | 6.56e-15 | 6.8e-16 |
| 4 | newton | 1.0146 | 3.0665 | 0.867× | 407.3 | 1.83e-16 | 8.67e-18 | 6.56e-15 | 6.8e-16 |
| 4 | joint | 0.6533 | 1.9224 | 1.383× | 407.3 | 1.83e-16 | 8.67e-18 | 6.56e-15 | 6.8e-16 |

## loaded 4 GHz slab on 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 75,024 currents, 128 rows × 75,024 columns. 4 cycles per lane count.

| Lanes | Variant | Wall s | CPU s | CPU ratio | MiB | Original rel | Original max | Portable rel | Portable max |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | original | 1.0885 | 3.1862 | 1.000× | 748.5 | 0 | 0 | 3.51e-15 | 6.73e-16 |
| 8 | fixed | 1.0039 | 2.8428 | 1.121× | 748.5 | 0 | 0 | 3.51e-15 | 6.73e-16 |
| 8 | signed | 0.6906 | 1.9682 | 1.619× | 748.5 | 0 | 0 | 3.51e-15 | 6.73e-16 |
| 8 | divide | 1.0407 | 3.0443 | 1.047× | 748.5 | 1.42e-16 | 7.36e-18 | 3.51e-15 | 6.73e-16 |
| 8 | newton | 1.2254 | 3.2123 | 0.992× | 748.5 | 1.24e-15 | 2.97e-17 | 3.65e-15 | 6.73e-16 |
| 8 | joint | 0.7654 | 2.2521 | 1.415× | 748.5 | 1.24e-15 | 2.97e-17 | 3.65e-15 | 6.73e-16 |
| 4 | original | 1.2652 | 3.6890 | 1.000× | 749.0 | 0 | 0 | 3.51e-15 | 6.73e-16 |
| 4 | fixed | 1.1640 | 3.5095 | 1.051× | 749.0 | 0 | 0 | 3.51e-15 | 6.73e-16 |
| 4 | signed | 0.6309 | 2.1005 | 1.756× | 749.0 | 0 | 0 | 3.51e-15 | 6.73e-16 |
| 4 | divide | 0.9539 | 3.0340 | 1.216× | 749.0 | 1.43e-16 | 7.36e-18 | 3.51e-15 | 6.73e-16 |
| 4 | newton | 1.0250 | 3.1280 | 1.179× | 749.0 | 1.43e-16 | 7.36e-18 | 3.51e-15 | 6.73e-16 |
| 4 | joint | 0.5865 | 1.7500 | 2.108× | 749.0 | 1.43e-16 | 7.36e-18 | 3.51e-15 | 6.73e-16 |

## loaded 4 GHz sample on 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 75,024 currents, 128 rows × 75,024 columns. 4 cycles per lane count.

| Lanes | Variant | Wall s | CPU s | CPU ratio | MiB | Original rel | Original max | Portable rel | Portable max |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | original | 1.1548 | 4.0439 | 1.000× | 749.4 | 0 | 0 | 3.61e-15 | 7.91e-16 |
| 8 | fixed | 1.2107 | 4.1365 | 0.978× | 749.4 | 0 | 0 | 3.61e-15 | 7.91e-16 |
| 8 | signed | 1.1779 | 4.1683 | 0.970× | 749.3 | 0 | 0 | 3.61e-15 | 7.91e-16 |
| 8 | divide | 1.1925 | 4.2412 | 0.953× | 749.4 | 1.33e-16 | 8.85e-18 | 3.61e-15 | 7.91e-16 |
| 8 | newton | 1.1974 | 4.2351 | 0.955× | 749.4 | 1.2e-15 | 3.03e-17 | 3.74e-15 | 7.91e-16 |
| 8 | joint | 1.0501 | 3.6171 | 1.118× | 749.4 | 1.2e-15 | 3.03e-17 | 3.74e-15 | 7.91e-16 |
| 4 | original | 1.5215 | 5.1960 | 1.000× | 749.9 | 0 | 0 | 3.61e-15 | 7.91e-16 |
| 4 | fixed | 1.3897 | 5.0553 | 1.028× | 749.9 | 0 | 0 | 3.61e-15 | 7.91e-16 |
| 4 | signed | 1.4550 | 4.8835 | 1.064× | 749.9 | 0 | 0 | 3.61e-15 | 7.91e-16 |
| 4 | divide | 1.3566 | 4.8574 | 1.070× | 749.9 | 1.35e-16 | 8.85e-18 | 3.61e-15 | 7.91e-16 |
| 4 | newton | 1.2758 | 4.5638 | 1.139× | 749.9 | 1.35e-16 | 8.85e-18 | 3.61e-15 | 7.91e-16 |
| 4 | joint | 1.1255 | 4.0488 | 1.283× | 749.9 | 1.35e-16 | 8.85e-18 | 3.61e-15 | 7.91e-16 |

## pec 10 GHz slab on 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 237,204 currents, 128 rows × 32,768 columns. 4 cycles per lane count.

| Lanes | Variant | Wall s | CPU s | CPU ratio | MiB | Original rel | Original max | Portable rel | Portable max |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | original | 0.7495 | 2.0808 | 1.000× | 549.8 | 0 | 0 | 6.81e-15 | 6.53e-16 |
| 8 | fixed | 0.5643 | 1.8216 | 1.142× | 549.8 | 0 | 0 | 6.81e-15 | 6.53e-16 |
| 8 | signed | 0.6816 | 2.1249 | 0.979× | 549.7 | 0 | 0 | 6.81e-15 | 6.53e-16 |
| 8 | divide | 0.7878 | 2.3046 | 0.903× | 549.8 | 1.52e-16 | 8.67e-18 | 6.81e-15 | 6.53e-16 |
| 8 | newton | 0.7917 | 2.3622 | 0.881× | 549.8 | 2.11e-15 | 2.45e-17 | 7.02e-15 | 6.53e-16 |
| 8 | joint | 0.6122 | 1.7917 | 1.161× | 549.8 | 2.11e-15 | 2.45e-17 | 7.02e-15 | 6.53e-16 |
| 4 | original | 0.8294 | 2.5349 | 1.000× | 549.8 | 0 | 0 | 6.81e-15 | 6.53e-16 |
| 4 | fixed | 0.7891 | 2.4914 | 1.017× | 549.8 | 0 | 0 | 6.81e-15 | 6.53e-16 |
| 4 | signed | 0.7073 | 2.0118 | 1.260× | 549.8 | 0 | 0 | 6.81e-15 | 6.53e-16 |
| 4 | divide | 0.7930 | 2.3719 | 1.069× | 549.8 | 1.55e-16 | 8.67e-18 | 6.81e-15 | 6.53e-16 |
| 4 | newton | 0.8089 | 2.4381 | 1.040× | 549.8 | 1.55e-16 | 8.67e-18 | 6.81e-15 | 6.53e-16 |
| 4 | joint | 0.7140 | 2.1577 | 1.175× | 549.8 | 1.55e-16 | 8.67e-18 | 6.81e-15 | 6.53e-16 |

## loaded 10 GHz slab on 4 worker(s)

AMD EPYC 9V74 80-Core Processor. 474,408 currents, 224 rows × 32,768 columns. 4 cycles per lane count.

| Lanes | Variant | Wall s | CPU s | CPU ratio | MiB | Original rel | Original max | Portable rel | Portable max |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | original | 1.1327 | 3.3453 | 1.000× | 849.7 | 0 | 0 | 3.23e-15 | 6.74e-16 |
| 8 | fixed | 1.4547 | 4.2051 | 0.796× | 849.7 | 0 | 0 | 3.23e-15 | 6.74e-16 |
| 8 | signed | 1.1951 | 3.3597 | 0.996× | 849.7 | 0 | 0 | 3.23e-15 | 6.74e-16 |
| 8 | divide | 1.2737 | 3.6002 | 0.929× | 849.7 | 1.21e-16 | 9.55e-18 | 3.23e-15 | 6.74e-16 |
| 8 | newton | 1.1353 | 3.3776 | 0.990× | 849.7 | 7.61e-16 | 2.47e-17 | 3.28e-15 | 6.74e-16 |
| 8 | joint | 1.2406 | 3.2418 | 1.032× | 849.7 | 7.61e-16 | 2.47e-17 | 3.28e-15 | 6.74e-16 |
| 4 | original | 1.1722 | 3.2836 | 1.000× | 850.0 | 0 | 0 | 3.23e-15 | 6.74e-16 |
| 4 | fixed | 1.2775 | 3.6182 | 0.908× | 850.0 | 0 | 0 | 3.23e-15 | 6.74e-16 |
| 4 | signed | 0.9951 | 2.8242 | 1.163× | 853.4 | 0 | 0 | 3.23e-15 | 6.74e-16 |
| 4 | divide | 1.2404 | 3.7053 | 0.886× | 850.0 | 1.23e-16 | 9.55e-18 | 3.23e-15 | 6.74e-16 |
| 4 | newton | 1.2554 | 3.6920 | 0.889× | 850.0 | 1.23e-16 | 9.55e-18 | 3.23e-15 | 6.74e-16 |
| 4 | joint | 0.7737 | 2.2458 | 1.462× | 850.0 | 1.23e-16 | 9.55e-18 | 3.23e-15 | 6.74e-16 |

## Reproduce in tools/FULL_WAVE

Developer test. Use Zig 0.13.0 and a host with the tested vector widths. Require the pinned commit in local Git history. The script builds a separate library under scratch. The shipped solver never loads these experiments.

~~~bash
git cat-file -e d2628ab20d6528a56ebc542358f8e6efd5b55eec || git fetch --no-tags origin d2628ab20d6528a56ebc542358f8e6efd5b55eec
python -m checks.pair_kernel
(
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 python -m checks.pair_trial pec 1.5 --threads 1 --cycles 3 --rows 48 --shape slab --width 0 --lanes 8 || exit
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 python -m checks.pair_trial loaded 1.5 --threads 1 --cycles 3 --rows 48 --shape slab --width 0 --lanes 8 || exit
) >results/pair_mini.jsonl
(
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.pair_trial pec 4 --threads 4 --cycles 4 --rows 128 --shape slab --width 0 --lanes 8 4 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.pair_trial loaded 4 --threads 4 --cycles 4 --rows 128 --shape slab --width 0 --lanes 8 4 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.pair_trial loaded 4 --threads 4 --cycles 4 --rows 128 --shape sample --width 0 --lanes 8 4 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.pair_trial pec 10 --threads 4 --cycles 4 --rows 128 --shape slab --width 32768 --lanes 8 4 || exit
  OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 python -m checks.pair_trial loaded 10 --threads 4 --cycles 4 --rows 224 --shape slab --width 32768 --lanes 8 4 || exit
) >results/pair_detail.jsonl
python -m checks.pair_report results/pair_mini.jsonl results/pair_detail.jsonl
~~~
