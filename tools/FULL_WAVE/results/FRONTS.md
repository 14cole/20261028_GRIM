# Condensing tetrahedral edges by subdomain

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota with four native and BLAS workers. Each new run uses a fresh process. See [FEM-BI](FEM.md) for the original level sequence, exact tensor controls, tetrahedra and meaning of each solution. Low-priority round-body, geometry and test processes shared the four-core quota. The repeated solves were not interleaved with the original timings. Wall seconds include the mesh, interior and exterior matrices, factorization, solutions, full residuals and radiation. MiB is peak process RSS. Condense covers the interior elimination and its stored factors.

Keep the same tetrahedra and the same sparse finite element matrix. Recursively split cells by centroid. Small selects the Cartesian direction with the fewest shared edges. Span uses the longest extent. Eliminate a private edge only when all its elements are inside the current subtree. Carry the common edges and all radiation boundary edges to the parent, passing a dense Schur correction. The final correction adds to the original boundary block. Check the full uncondensed equations after recovering the private edges.

Suffix V identifies runs on the rescaled sphere. The original uses sparse LU with column panels. Leaf limits the number of private edges per terminal node. Maximum field change includes the two solutions, both far field representations, every direction and all four channels.

| Case | Split | Leaf | Currents | Original s | Original MiB | Condense s before | After | Total s | MiB | Speed | Max change m | Residual |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| constant-none-B | small | 120 | 14,856 | 118.556 | 1343.2 | 92.288 | 9.573 | 67.553 | 968.5 | 1.76× | 1.154e-15 | 1.323e-13 |
| radial-linear-B | small | 120 | 14,856 | 129.278 | 1353.6 | 98.316 | 12.138 | 100.182 | 971.7 | 1.29× | 9.725e-16 | 1.436e-13 |
| contrast-smooth-B | small | 120 | 14,856 | 139.643 | 1353.7 | 112.148 | 10.842 | 72.802 | 987.0 | 1.92× | 2.354e-15 | 2.837e-13 |
| contrast-linear-M | small | 120 | 14,856 | 126.328 | 1352.8 | 99.103 | 15.997 | 100.192 | 968.1 | 1.26× | 2.293e-15 | 2.438e-13 |
| air-smooth-B | small | 120 | 14,856 | 125.269 | 1353.5 | 97.268 | 12.207 | 87.073 | 965.3 | 1.44× | 1.662e-15 | 1.467e-13 |
| constant-none-BV | small | 120 | 14,856 | 117.479 | 1342.9 | 88.675 | 4.078 | 65.035 | 967.4 | 1.81× | 1.861e-15 | 1.374e-13 |
| radial-linear-BV | small | 120 | 14,856 | 124.395 | 1354.9 | 96.716 | 5.365 | 67.593 | 967.8 | 1.84× | 1.479e-15 | 1.293e-13 |
| contrast-smooth-BV | small | 120 | 14,856 | 121.531 | 1343.3 | 93.614 | 8.119 | 61.240 | 966.1 | 1.98× | 2.368e-15 | 2.894e-13 |
| constant-none-B | small | 48 | 14,856 | 118.556 | 1343.2 | 92.288 | 5.000 | 68.944 | 953.9 | 1.72× | 1.038e-15 | 1.263e-13 |
| constant-none-B | small | 300 | 14,856 | 118.556 | 1343.2 | 92.288 | 13.521 | 77.207 | 998.0 | 1.54× | 1.261e-15 | 1.288e-13 |
| constant-none-B | span | 120 | 14,856 | 118.556 | 1343.2 | 92.288 | 10.031 | 70.791 | 989.2 | 1.67× | 1.158e-15 | 1.249e-13 |

## Separator sizes

Width includes all remaining edges incident on a subdomain. Pivots counts the largest eliminated set. Stored entries include dense diagonal factors and couplings needed for interior recovery. Growth reports the largest packed LU coefficient relative to the local diagonal block maximum. Pivot gives the smallest similarly scaled absolute diagonal of U. Pivoting is local to a front. An ill-conditioned separator still calls for another order or a different solver.

| Case | Split | Leaf | Fronts | Width | Pivots | Stored entries | Growth | Pivot |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| constant-none-B | small | 120 | 127 | 2,578 | 658 | 4,508,602 | 1.7 | 0.02483 |
| radial-linear-B | small | 120 | 127 | 2,578 | 658 | 4,508,602 | 3.11 | 0.01744 |
| contrast-smooth-B | small | 120 | 127 | 2,578 | 658 | 4,508,602 | 1.51 | 0.02765 |
| contrast-linear-M | small | 120 | 127 | 2,578 | 658 | 4,508,602 | 3.12 | 0.06264 |
| air-smooth-B | small | 120 | 127 | 2,578 | 658 | 4,508,602 | 1.8 | 0.006181 |
| constant-none-BV | small | 120 | 127 | 2,578 | 658 | 4,508,602 | 1.65 | 0.02498 |
| radial-linear-BV | small | 120 | 127 | 2,578 | 658 | 4,508,602 | 3.07 | 0.01753 |
| contrast-smooth-BV | small | 120 | 127 | 2,578 | 658 | 4,508,602 | 1.52 | 0.0278 |
| constant-none-B | small | 48 | 255 | 2,578 | 658 | 3,834,534 | 1.7 | 0.02483 |
| constant-none-B | small | 300 | 63 | 2,578 | 658 | 6,056,399 | 1.7 | 0.02483 |
| constant-none-B | span | 120 | 127 | 2,578 | 658 | 4,584,153 | 1.7 | 0.02483 |

## Against the series

The floor is −40 dB relative to the series peak. Use absolute leakage in meters at analytical zeros, including the complete air case. See [FEM](FEM.md) for sample counts. The [numeric archive](front_samples.npz) includes the exact fields, original fields and each new field. The prefix is the label in [the timing records](front_trials.jsonl).

| Case | Split | Leaf | Field | Within 1 dB | >3 | Max dB | Weak >3 | Max weak dB | Leakage m |
|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|
| constant-none-B | small | 120 | trace | 99.05% | 0 | 1.427 | 0 | 2.562 | 1.443e-05 |
| constant-none-B | small | 120 | volume | 99.68% | 0 | 1.146 | 0 | 1.583 | 1.004e-05 |
| constant-none-B | small | 120 | scattered | 99.68% | 0 | 1.169 | 0 | 1.551 | 8.187e-06 |
| constant-none-B | small | 120 | polarization | 99.68% | 0 | 1.087 | 0 | 1.722 | 7.895e-06 |
| radial-linear-B | small | 120 | trace | 96.54% | 0 | 1.443 | 0 | 1.073 | 4.212e-05 |
| radial-linear-B | small | 120 | volume | 95.60% | 0 | 1.492 | 0 | 1.353 | 4.907e-05 |
| radial-linear-B | small | 120 | scattered | 95.75% | 0 | 1.467 | 0 | 1.32 | 4.863e-05 |
| radial-linear-B | small | 120 | polarization | 96.23% | 0 | 1.368 | 0 | 1.217 | 4.152e-05 |
| contrast-smooth-B | small | 120 | trace | 98.42% | 0 | 2.239 | 3 | 6.076 | 0.0002481 |
| contrast-smooth-B | small | 120 | volume | 98.90% | 0 | 1.735 | 4 | 6.796 | 0.0002583 |
| contrast-smooth-B | small | 120 | scattered | 98.74% | 0 | 1.881 | 4 | 6.042 | 0.0002464 |
| contrast-smooth-B | small | 120 | polarization | 99.05% | 0 | 1.941 | 3 | 5.686 | 0.0002575 |
| contrast-linear-M | small | 120 | trace | 100.00% | 0 | 0.1794 | 0 | 0 | 0.0001696 |
| contrast-linear-M | small | 120 | volume | 100.00% | 0 | 0.2901 | 0 | 0 | 0.0001845 |
| contrast-linear-M | small | 120 | scattered | 100.00% | 0 | 0.2901 | 0 | 0 | 0.0001845 |
| contrast-linear-M | small | 120 | polarization | 100.00% | 0 | 0.4957 | 0 | 0 | 0.0001818 |
| air-smooth-B | small | 120 | trace | – | – | – | – | – | 0.0001214 |
| air-smooth-B | small | 120 | volume | – | – | – | – | – | 8.613e-05 |
| air-smooth-B | small | 120 | scattered | – | – | – | – | – | 8.631e-05 |
| air-smooth-B | small | 120 | polarization | – | – | – | – | – | 8.682e-05 |
| constant-none-BV | small | 120 | trace | 100.00% | 0 | 0.8784 | 0 | 1.433 | 1.47e-05 |
| constant-none-BV | small | 120 | volume | 100.00% | 0 | 0.5792 | 0 | 0.6271 | 1.024e-05 |
| constant-none-BV | small | 120 | scattered | 100.00% | 0 | 0.602 | 0 | 0.6848 | 8.349e-06 |
| constant-none-BV | small | 120 | polarization | 100.00% | 0 | 0.5115 | 0 | 0.6814 | 8.081e-06 |
| radial-linear-BV | small | 120 | trace | 100.00% | 0 | 0.6558 | 0 | 0.3908 | 2.926e-05 |
| radial-linear-BV | small | 120 | volume | 100.00% | 0 | 0.7138 | 0 | 0.6867 | 2.818e-05 |
| radial-linear-BV | small | 120 | scattered | 100.00% | 0 | 0.6079 | 0 | 0.6501 | 2.864e-05 |
| radial-linear-BV | small | 120 | polarization | 100.00% | 0 | 0.5116 | 0 | 0.538 | 2.162e-05 |
| contrast-smooth-BV | small | 120 | trace | 99.05% | 0 | 1.581 | 3 | 4.189 | 0.0002532 |
| contrast-smooth-BV | small | 120 | volume | 99.37% | 0 | 1.359 | 3 | 4.648 | 0.0002636 |
| contrast-smooth-BV | small | 120 | scattered | 99.53% | 0 | 1.571 | 3 | 4.026 | 0.0002509 |
| contrast-smooth-BV | small | 120 | polarization | 99.53% | 0 | 1.22 | 1 | 3.848 | 0.0002628 |
| constant-none-B | small | 48 | trace | 99.05% | 0 | 1.427 | 0 | 2.562 | 1.443e-05 |
| constant-none-B | small | 48 | volume | 99.68% | 0 | 1.146 | 0 | 1.583 | 1.004e-05 |
| constant-none-B | small | 48 | scattered | 99.68% | 0 | 1.169 | 0 | 1.551 | 8.187e-06 |
| constant-none-B | small | 48 | polarization | 99.68% | 0 | 1.087 | 0 | 1.722 | 7.895e-06 |
| constant-none-B | small | 300 | trace | 99.05% | 0 | 1.427 | 0 | 2.562 | 1.443e-05 |
| constant-none-B | small | 300 | volume | 99.68% | 0 | 1.146 | 0 | 1.583 | 1.004e-05 |
| constant-none-B | small | 300 | scattered | 99.68% | 0 | 1.169 | 0 | 1.551 | 8.187e-06 |
| constant-none-B | small | 300 | polarization | 99.68% | 0 | 1.087 | 0 | 1.722 | 7.895e-06 |
| constant-none-B | span | 120 | trace | 99.05% | 0 | 1.427 | 0 | 2.562 | 1.443e-05 |
| constant-none-B | span | 120 | volume | 99.68% | 0 | 1.146 | 0 | 1.583 | 1.004e-05 |
| constant-none-B | span | 120 | scattered | 99.68% | 0 | 1.169 | 0 | 1.551 | 8.187e-06 |
| constant-none-B | span | 120 | polarization | 99.68% | 0 | 1.087 | 0 | 1.722 | 7.895e-06 |

## Repeat

Run the [FEM](FEM.md) sweeps first and keep the raw scratch fields. For a replay from the retained pairs use only the last command without `--collect`.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.front_trial constant --leaf 120 --order small --level 3 || exit
  python -m checks.front_trial radial --leaf 120 --order small --level 3 || exit
  python -m checks.front_trial contrast --leaf 120 --order small --level 3 || exit
  python -m checks.front_trial contrast --leaf 120 --order small --level 3 --mono || exit
  python -m checks.front_trial air --leaf 120 --order small --level 3 || exit
  python -m checks.front_trial constant --leaf 120 --order small --level 3 --rescale || exit
  python -m checks.front_trial radial --leaf 120 --order small --level 3 --rescale || exit
  python -m checks.front_trial contrast --leaf 120 --order small --level 3 --rescale || exit
  python -m checks.front_trial constant --leaf 48 --order small --level 3 || exit
  python -m checks.front_trial constant --leaf 300 --order small --level 3 || exit
  python -m checks.front_trial constant --leaf 120 --order span --level 3 || exit
) >results/front_trials.jsonl
python -m checks.front_report --collect
~~~
