# Multiplication in a physical surface factor

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. Use one BLAS thread (NumPy 2.3.5, SciPy 1.17.0) in a low-priority process sharing the host with a sweep. CPU time is more useful here than elapsed time for comparing arithmetic costs.

Use the [4 GHz loaded tree](TREES.md) of the 100 inch finned body. This matrix has 18,756 unknowns in symmetry sector 2 of a 75,024-current problem. Factor in complex single precision and solve the same 128 right-hand sides using the same retained ranks. The largest rank is 1,283. The stored blocks take 557.67 MiB. Their factors use 598.46 MiB.

## Attribution

Each entry counts logical complex matrix products before tiling. Count eight real operations per term, ignoring the output sign and the initial destination. Sum process CPU and elapsed time inside each wrapper, including validation and work between BLAS calls. LU, reflector applications, triangular solves, NumPy and SciPy operations outside these wrappers are excluded. Throughput uses CPU time.

| Stage | Operation | Calls | Gflop | Wall s | CPU s | Gflop/s |
|:---|:---|---:|---:|---:|---:|---:|
| factor | product | 25 | 41.27 | 2.361 | 1.471 | 28.06 |
| factor | response | 92 | 267.66 | 15.971 | 9.237 | 28.98 |
| factor | schur | 11 | 25.75 | 0.743 | 0.613 | 42.00 |
| factor | subtract_product | 46 | 209.32 | 16.275 | 5.799 | 36.10 |
| factor | subtract_view | 396 | 561.57 | 35.940 | 15.066 | 37.28 |
| factor | symmetric | 22 | 227.91 | 10.484 | 7.113 | 32.04 |
| solve | product | 1 | 1.23 | 0.057 | 0.057 | 21.52 |
| solve | response | 44 | 47.14 | 2.720 | 1.354 | 34.83 |
| solve | subtract_product | 22 | 39.17 | 0.863 | 0.711 | 55.12 |
| solve | subtract_view | 54 | 26.93 | 0.895 | 0.690 | 39.01 |
| Both | All | 713 | 1447.97 | 86.309 | 42.111 | 34.38 |

These products account for 56.2% of the instrumented factorization and substitution CPU time. In the symmetric join, symmetric means the nominally reciprocal matrix Uᵀ A⁻¹ U, schur denotes a negative product of two different interface matrices and response denotes the action on a child solution. Subtractions update a view or remove a factored correction.

### Largest logical workloads

Give the output rows, output columns and number of terms per entry. Sort by total work for each stage, operation, calling class and shape. The JSON record includes the smaller calls.

| Stage | Operation | m × n × k | Calls | Gflop | Wall s | CPU s | Gflop/s |
|:---|:---|---:|---:|---:|---:|---:|---:|
| factor | symmetric | 1283 × 1283 × 4738 | 1 | 62.39 | 3.064 | 2.530 | 24.66 |
| factor | symmetric | 1283 × 1283 × 4716 | 1 | 62.10 | 2.725 | 2.128 | 29.19 |
| factor | response | 1283 × 503 × 4738 | 1 | 24.46 | 1.611 | 0.573 | 42.70 |
| factor | subtract_product | 4738 × 503 × 1283 | 1 | 24.46 | 1.909 | 0.598 | 40.91 |
| factor | response | 1283 × 503 × 4716 | 1 | 24.35 | 2.748 | 1.623 | 15.00 |
| factor | subtract_product | 4716 × 503 × 1283 | 1 | 24.35 | 0.567 | 0.448 | 54.37 |
| factor | symmetric | 503 × 503 × 9454 | 1 | 19.14 | 0.533 | 0.441 | 43.40 |
| factor | symmetric | 503 × 503 × 9302 | 1 | 18.83 | 0.587 | 0.479 | 39.30 |
| factor | schur | 1283 × 1283 × 1283 | 1 | 16.90 | 0.566 | 0.437 | 38.67 |
| factor | response | 663 × 1283 × 2375 | 1 | 16.16 | 0.911 | 0.738 | 21.91 |
| factor | subtract_product | 2375 × 1283 × 663 | 1 | 16.16 | 0.773 | 0.590 | 27.39 |
| factor | response | 663 × 1283 × 2341 | 1 | 15.93 | 1.125 | 0.880 | 18.10 |

## Cost and numerical changes

One factorization and one block substitution. Time excludes loading, writing and checking. Give peak resident memory up to substitution and for the whole process including the double-precision audit. After solving, reload the unfactored blocks and form every residual in double precision. Give the largest relative column residual and largest relative solution change from the instrumented run. Report maximum absolute magnitude changes of the complex reaction above and below −40 dB relative to the peak of the instrumented run. These partial contributions to the far field omit the other sectors. The residual is against a compressed matrix and cannot test physical accuracy.

| Experiment | Factor s | Solve s | CPU s | Peak MiB | With audit MiB | Residual | Δx | Band dB | Weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| profile | 146.957 | 5.678 | 74.943 | 928.8 | 1130.5 | 1.0999e-06 | 0 | 0 | 0 |
| ordinary | 154.135 | 15.735 | 82.795 | 929.0 | 1130.6 | 1.0999e-06 | 0 | 0 | 0 |
| balance | 104.160 | 8.632 | 69.035 | 929.1 | 1130.6 | 1.0999e-06 | 0 | 0 | 0 |
| slice | 130.453 | 7.085 | 71.339 | 929.1 | 1130.4 | 1.0963e-06 | 1.0409e-06 | 3.528e-06 | 0.00053082 |
| shallow | 126.427 | 13.156 | 63.631 | 929.0 | 1130.5 | 1.1014e-06 | 1.2653e-06 | 5.9719e-06 | 0.00049754 |
| wide | 189.490 | 10.770 | 77.452 | 928.9 | 1130.9 | 1.101e-06 | 7.5964e-07 | 2.8729e-06 | 0.00033566 |
| gauss | 208.772 | 10.195 | 76.683 | 946.0 | 1131.8 | 1.1269e-06 | 1.5511e-06 | 5.7702e-06 | 0.00035821 |
| update | 182.733 | 5.951 | 74.935 | 928.8 | 1129.9 | 1.0997e-06 | 7.7313e-07 | 2.8083e-06 | 0.00087019 |
| square | 264.397 | 17.078 | 82.296 | 928.5 | 1130.4 | 1.0987e-06 | 1.1026e-06 | 3.2933e-06 | 0.00058969 |
| half | 188.914 | 9.585 | 73.852 | 928.9 | 1130.4 | 1.0971e-06 | 1.1153e-06 | 3.7493e-06 | 0.00048264 |
| guard | 163.725 | 5.504 | 69.067 | 928.9 | 1130.5 | 1.0971e-06 | 1.1153e-06 | 3.7493e-06 | 0.00048264 |
| ordinary | 238.800 | 37.784 | 73.378 | 928.8 | 1130.6 | 1.0999e-06 | 0 | 0 | 0 |

## Candidate changes

The ordinary path divides large products across the output and normally leaves the reduction intact. Balance keeps the reduction together where possible and favors square output tiles. Slice, shallow and wide choose tile areas for reduction lengths of 1,024, 384 and 4,096, then fit a balanced number of reductions to the work limit of 320 million complex terms per call. Gauss computes the complex product with three real products plus conversions. Update changes only subtractions. Square combines slice with update.

Half also reflects the upper triangle of nominally symmetric products at the joins. Since the two factors contain rounding errors, the lower triangle can differ. Guard checks six sign probes with a relative Frobenius tolerance of 1e−5 and repeats the full product on failure. No test is made for small products. Use the mean CPU time of the two ordinary trials as the denominator for changes. Temporal noise can exceed a small effect.

| Candidate | Products changed | Updates changed | Reflected | Retried | Probe defect | Factor CPU s | Solve CPU s | CPU change |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| balance | 45 | 0 | 0 | 0 | – | 65.101 | 3.934 | -11.59% |
| slice | 45 | 0 | 0 | 0 | – | 66.510 | 4.829 | -8.64% |
| shallow | 45 | 0 | 0 | 0 | – | 58.884 | 4.747 | -18.51% |
| wide | 45 | 0 | 0 | 0 | – | 72.837 | 4.616 | -0.81% |
| gauss | 45 | 0 | 0 | 0 | – | 71.458 | 5.225 | -1.80% |
| update | 0 | 80 | 0 | 0 | – | 71.502 | 3.433 | -4.04% |
| square | 45 | 80 | 0 | 0 | – | 78.042 | 4.254 | +5.39% |
| half | 45 | 80 | 12 | 0 | – | 66.250 | 7.602 | -5.42% |
| guard | 45 | 80 | 12 | 0 | 8.17e-07 | 64.709 | 4.359 | -11.55% |

The two ordinary process times differed by 12.06% of their mean. A promising result here requires checking a complete sweep before changing a solver default.

## Repeat from tools/FULL_WAVE

The measurements reused the tree from `9b59faa`. When building from scratch, generate the input once with the following command from that revision. Keep it for all comparisons. The report alone uses the JSON records in this directory.

~~~bash
mkdir -p scratch
OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128
~~~

In the current checkout run

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.product_profile profile >results/product_profile.jsonl
j=0
for method in ordinary balance slice shallow wide gauss update square half guard ordinary; do
  nice -n 19 python -m checks.product_profile "$method" --trial "$j" || exit
  j=$((j+1))
done >results/product_search.jsonl
python -m checks.product_report --search
~~~
