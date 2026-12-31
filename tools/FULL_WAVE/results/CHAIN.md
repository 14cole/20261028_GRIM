# Spatial bands through a join and substitution

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. Each run uses a fresh process. The [bands study](BANDS.md) measured the compression of one quarter of an upper off-diagonal block on the loaded rocket. Here all four quarters are included, as are the subsequent merge, a symmetric factorization and 181 independent complex right-hand sides. Each quarter is a stack of already compressed physical strips. The test omits fresh integration and folding during the comparisons. Use relative Frobenius norms.

The off-diagonal data come from the actual surface equations. The two child diagonals are scaled identities, each with scalar 1.5 times the Frobenius norm of the off-diagonal block. This keeps the system well conditioned and isolates the join, including its dependence on rank. Real child factors would add solve and paging costs. No RCS error can be inferred from this test.

## Building the common data

The two middle quarters use four threads. Earlier [outer quarters](STACKS.md) used one. Stored MB is the total compressed strip size. Seconds measure the quarter, including verification against its directly integrated block. The process peak includes mesh setup and previous quarters.

| GHz | Quarter | Rows | Width | Stacked rows | Stored MB | Threads | Wall s | MiB | Error |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 0 | 2,330 | 9,302 | 312 | 24.68 | 1 | 14.83 | 351.3 | 3.33e-06 |
| 4 | 1 | 2,408 | 9,302 | 406 | 32.17 | 4 | 4.60 | 392.1 | 3.91e-06 |
| 4 | 2 | 2,375 | 9,302 | 401 | 31.75 | 4 | 3.02 | 412.2 | 3.68e-06 |
| 4 | 3 | 2,341 | 9,302 | 804 | 63.61 | 1 | 14.46 | 401.9 | 3.73e-06 |
| 6 | 0 | 5,846 | 23,218 | 810 | 155.21 | 1 | 147.60 | 804.2 | 3.62e-06 |
| 6 | 1 | 5,990 | 23,218 | 1,083 | 207.65 | 4 | 25.09 | 841.3 | 3.57e-06 |
| 6 | 2 | 5,968 | 23,218 | 1,066 | 204.37 | 4 | 38.33 | 841.3 | 3.6e-06 |
| 6 | 3 | 5,844 | 23,218 | 1,894 | 358.61 | 1 | 131.32 | 880.3 | 2.56e-06 |

## Same physical inputs

Change the last quarter (near), the final merge (parent) or both. Try the same relative thresholds, 1.5e−6 per quarter and 4.5e−6 for the parent. Rank is the number of columns passed to the next stage. If range finding fails, a block diagonal basis can retain more columns. Timing columns give wall seconds. Total and CPU seconds include all four quarter merges, the parent, factorization and solution. Exclude reading the common data, forming the known right sides and scoring. Peak MiB includes verification and the retained original inputs.

| GHz | Method | Where | Near rank | Parent rank | Near s | Parent s | Join s | Solve s | Total s | CPU s | Factor MB | MiB | Block error | Solve error |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | – | 507 | 517 | 0.567 | 1.261 | 0.586 | 0.400 | 3.147 | 12.427 | 84.14 | 654.8 | 2.49e-06 | 7.25e-08 |
| 4 | two | near | 595 | 505 | 0.515 | 0.732 | 0.425 | 0.398 | 2.666 | 10.548 | 82.05 | 689.5 | 2.54e-06 | 7.24e-08 |
| 4 | tri | near | 675 | 516 | 0.199 | 0.582 | 1.238 | 0.268 | 2.511 | 9.939 | 83.97 | 665.6 | 2.6e-06 | 7.25e-08 |
| 4 | svd3 | near | 630 | 516 | 0.391 | 1.119 | 0.391 | 0.211 | 2.536 | 9.955 | 83.97 | 665.1 | 2.6e-06 | 7.27e-08 |
| 4 | svd3 | both | 630 | 601 | 0.440 | 0.532 | 0.523 | 0.218 | 2.142 | 8.485 | 99.00 | 771.9 | 4e-06 | 7.44e-08 |
| 4 | tri | parent | 507 | 654 | 0.631 | 0.504 | 0.589 | 0.243 | 2.913 | 11.370 | 108.55 | 722.5 | 3.37e-06 | 7.41e-08 |
| 6 | current | – | 846 | 802 | 5.193 | 7.110 | 1.948 | 0.738 | 18.150 | 70.678 | 316.51 | 2025.4 | 3.32e-06 | 7.07e-08 |
| 6 | two | near | 946 | 810 | 3.413 | 4.103 | 6.186 | 0.859 | 17.312 | 63.866 | 319.82 | 2392.6 | 3.25e-06 | 7.08e-08 |
| 6 | tri | near | 1,032 | 813 | 2.065 | 4.985 | 5.424 | 1.987 | 16.947 | 65.191 | 321.06 | 2423.1 | 3.23e-06 | 7.05e-08 |
| 6 | svd3 | near | 937 | 805 | 2.281 | 4.743 | 1.968 | 0.897 | 14.272 | 54.508 | 317.75 | 2345.1 | 3.33e-06 | 7.06e-08 |
| 6 | svd3 | both | 937 | 854 | 2.332 | 1.737 | 2.131 | 0.770 | 11.666 | 44.565 | 338.07 | 2611.9 | 3.94e-06 | 6.47e-08 |
| 6 | tri | parent | 846 | 935 | 5.097 | 1.385 | 3.103 | 2.306 | 13.596 | 52.316 | 371.92 | 2297.3 | 3.6e-06 | 6.47e-08 |

Reconstruct the entire parent and every input strip in double precision. Block error compares these physical rectangles after applying the original left factors. The table above it measures the initial strip error separately. Form the right sides from independent complex Gaussian solutions and the input strips in double. Cast the right sides to complex single precision. Solve error is the maximum relative 2-norm difference over all solutions.


## Reproduce from tools/FULL_WAVE

Generate the two outer quarters at each frequency as in [BANDS.md](BANDS.md).

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.stack_data --threads 4 --ghz 4 --tag stack --quarters 1 2 >results/band_middle4.jsonl
python -m checks.stack_data --threads 4 --ghz 6 --tag stack6 --quarters 1 2 >results/band_middle6.jsonl
(
  python -m checks.band_chain 4 current --scope near --count 181 || exit
  python -m checks.band_chain 4 two --scope near --count 181 || exit
  python -m checks.band_chain 4 tri --scope near --count 181 || exit
  python -m checks.band_chain 4 svd3 --scope near --count 181 || exit
  python -m checks.band_chain 4 svd3 --scope both --count 181 || exit
  python -m checks.band_chain 4 tri --scope parent --count 181 || exit
  python -m checks.band_chain 6 current --scope near --count 181 || exit
  python -m checks.band_chain 6 two --scope near --count 181 || exit
  python -m checks.band_chain 6 tri --scope near --count 181 || exit
  python -m checks.band_chain 6 svd3 --scope near --count 181 || exit
  python -m checks.band_chain 6 svd3 --scope both --count 181 || exit
  python -m checks.band_chain 6 tri --scope parent --count 181 || exit
) >results/chain.jsonl
python -m checks.chain_report results/chain.jsonl
~~~
