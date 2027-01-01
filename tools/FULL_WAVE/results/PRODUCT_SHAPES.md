# Matrix products with long reductions

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, SciPy 1.17.0. The single-thread trials ran at low priority alongside other calculations. Run the four-thread trials separately. Within one process per case, use the same complex64 arrays and interleave four trials of each partition in two orders and their reversals. The [physical-sector test](PRODUCT_TILES.md) describes the partitions and checks their effect on the solved fields.

Report the median elapsed time, median process CPU time and throughput from median elapsed time at eight operations per complex multiply-add. Time ratio is relative to the ordinary routine on the same operands. Lower is faster. Time the operation including the output allocation for products. For both subtraction methods prepare the new destination before starting the clock. Resident memory is the peak for the entire process, shared by all methods and checks.

Draw real and imaginary entries from a standard normal distribution. Test the action on eight sign vectors by double-precision multiplication from the right, Y = A(BΩ) or Y = CΩ − A(BΩ). Compare every column with the action of the computed product in double precision. Report the largest relative Euclidean error over vectors and repeats. Verify that surrounding rows remain unchanged on subtractions. These are synthetic products. They test arithmetic and speed only.

The first two shapes occur in the factorization. Long and wave model a domain of the size in the [impedance run](LARGE_SKIN.md) at an assumed rank. Back removes a correction from a block of this size. Panel subtracts a triangular update using an offset leading dimension.

| Case | Operation | m | n | k |
|:---|:---|---:|---:|---:|
| deep | product | 1,283 | 1,283 | 4,738 |
| top | product | 503 | 503 | 9,454 |
| long | product | 512 | 512 | 59,301 |
| wave | product | 512 | 181 | 59,301 |
| back | subtract | 59,301 | 181 | 512 |
| panel | view | 4,738 | 1,283 | 384 |

## BLAS threads per process, 1

| Case | Method | Tile m × n × k | Wall s | CPU s | Gflop/s | Time ratio | Max error | Peak MiB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| deep | ordinary | – | 3.0489 | 2.0125 | 20.46 | 1.0000 | 2.707e-07 | 180.2 |
| deep | slice | 432 × 656 × 960 | 6.9870 | 1.4903 | 8.93 | 2.2916 | 2.707e-07 | 180.2 |
| deep | balance | 224 × 272 × 4738 | 7.6552 | 1.4887 | 8.15 | 2.5108 | 2.707e-07 | 180.2 |
| deep | shallow | 656 × 656 × 704 | 4.9151 | 1.5689 | 12.69 | 1.6121 | 2.6825e-07 | 180.2 |
| deep | wide | 272 × 272 × 2400 | 9.0468 | 2.3412 | 6.90 | 2.9672 | 2.6905e-07 | 180.2 |
| top | ordinary | – | 1.1875 | 0.5358 | 16.11 | 1.0000 | 3.0587e-07 | 177.3 |
| top | slice | 503 × 503 × 1184 | 1.9388 | 0.5930 | 9.87 | 1.6326 | 2.9349e-07 | 177.3 |
| top | balance | 176 × 176 × 9454 | 0.9833 | 0.3827 | 19.46 | 0.8281 | 3.0587e-07 | 177.3 |
| top | shallow | 503 × 503 × 1184 | 1.4421 | 0.6289 | 13.27 | 1.2144 | 2.9349e-07 | 177.3 |
| top | wide | 256 × 256 × 4736 | 1.4430 | 0.6472 | 13.26 | 1.2151 | 2.9939e-07 | 177.3 |
| long | ordinary | – | 14.6445 | 3.9372 | 8.49 | 1.0000 | 4.3666e-07 | 776.0 |
| long | slice | 512 × 512 × 1216 | 12.9689 | 3.2136 | 9.59 | 0.8856 | 4.3559e-07 | 776.0 |
| long | balance | 64 × 80 × 59301 | 20.7669 | 4.0697 | 5.99 | 1.4181 | 4.3666e-07 | 776.0 |
| long | shallow | 512 × 512 × 1216 | 9.1611 | 3.2804 | 13.58 | 0.6256 | 4.3559e-07 | 776.0 |
| long | wide | 256 × 256 × 4576 | 12.2579 | 3.0692 | 10.15 | 0.8370 | 4.2833e-07 | 776.0 |
| wave | ordinary | – | 2.3518 | 1.2788 | 18.69 | 1.0000 | 4.3202e-07 | 551.4 |
| wave | slice | 512 × 181 × 3296 | 2.5121 | 1.4248 | 17.50 | 1.0682 | 4.261e-07 | 551.4 |
| wave | balance | 80 × 64 × 59301 | 3.1233 | 1.2359 | 14.08 | 1.3281 | 4.3202e-07 | 551.4 |
| wave | shallow | 512 × 181 × 3296 | 3.6629 | 1.3552 | 12.00 | 1.5575 | 4.261e-07 | 551.4 |
| wave | wide | 256 × 181 × 6592 | 2.0063 | 1.3827 | 21.91 | 0.8531 | 4.1967e-07 | 551.4 |
| back | ordinary | – | 2.7388 | 1.4796 | 16.05 | 1.0000 | 2.4972e-07 | 649.2 |
| back | slice | 3296 × 181 × 512 | 1.7915 | 1.1799 | 24.54 | 0.6541 | 2.4958e-07 | 649.2 |
| back | balance | 3296 × 181 × 512 | 2.1281 | 1.1010 | 20.66 | 0.7770 | 2.4958e-07 | 649.2 |
| back | shallow | 4576 × 181 × 256 | 1.4618 | 1.0435 | 30.08 | 0.5337 | 2.1848e-07 | 649.2 |
| back | wide | 3296 × 181 × 512 | 4.5400 | 1.0122 | 9.68 | 1.6577 | 2.4958e-07 | 649.2 |
| panel | ordinary | – | 0.5933 | 0.2998 | 31.48 | 1.0000 | 2.5717e-07 | 199.5 |
| panel | slice | 1200 × 656 × 384 | 0.4473 | 0.3086 | 41.75 | 0.7539 | 2.5717e-07 | 199.5 |
| panel | balance | 1200 × 656 × 384 | 0.4534 | 0.3839 | 41.18 | 0.7643 | 2.5717e-07 | 199.5 |
| panel | shallow | 1200 × 656 × 384 | 0.6073 | 0.3651 | 30.75 | 1.0236 | 2.5717e-07 | 199.5 |
| panel | wide | 1200 × 656 × 384 | 2.5755 | 0.3266 | 7.25 | 4.3411 | 2.5717e-07 | 199.5 |

Across shapes, the median ratios of elapsed times were slice 0.9769, balance 1.0781, shallow 1.1190, wide 1.4364.

## Repeat from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for s in deep top long wave back panel; do
  nice -n 19 python -m checks.product_probe "$s" --repeat 4 || exit
done >results/product_probe1.jsonl
python -m checks.product_probe_report
~~~
