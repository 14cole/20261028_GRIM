# A stationary reaction with inexact currents

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, 4 BLAS threads. The 4 GHz full-rank diagonals and compressed strips are frozen at the input of [the factorization experiment](TREES.md), with 18,756 currents in the largest loaded sector and 128 right sides. This is a test of the inverse on one sector. The reaction is only one contribution to a coherent sum. It cannot certify a sweep on the full mesh. A short lower-priority report check shared the host during the first two cases.

## Test

Write A for the stored transpose-symmetric sector including the orbit weights. For monostatic excitation and the same analyzed polarization the receive vector equals the weighted right side b. With y approximating x = A⁻¹b, set r = b − Ay. The error in bᵀy is xᵀr. The error in bᵀy + yᵀr is (x − y)ᵀ A (x − y). There is no conjugation. The second expression can be accurate with a much coarser factor. It still requires a product with the original A. A weak reaction is sensitive even to this quadratic error.

For a positive tolerance t, remove as many trailing directions of each strip Q V as leave the omitted rows of V with at most t/2 of its Frobenius norm. Keep at least one direction. The row test is a heuristic on this representation. Use t as the tolerance in the subsequent merges. Zero retains the original input and its merge tolerance. Attempt a packed transpose-symmetric diagonal factor at 768 unknowns and fall back to full pivoted LU within the leaf. All solves use single-precision factors. Retain an untouched copy of all strips for the residual. Multiply either in single or in double.

## Cost of the factor

Each trial is a fresh process. Wall and CPU start after reading the input and control. Setup includes truncation and factorization. MB is decimal, total for the original strips and the inverse separately. Peak MiB is process high water, including duplicate input and the final independent all-row audit after the timed steps. Defect is that audit in double at the last step.

| t | Products | Batch | Strip columns kept | Setup s | CPU s | Input MB | Factor MB | Max rank | MiB | Defect |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | single | 96 | all | 18.696 | 73.835 | 584.8 | 584.6 | 1,283 | 1809.0 | 2.93e-07 |
| 0.0003 | single | 96 | 4,305/7,155 | 9.926 | 38.515 | 584.8 | 431.8 | 864 | 1687.0 | 2.93e-07 |
| 0.002 | single | 96 | 2,806/7,155 | 5.777 | 22.305 | 584.8 | 317.6 | 573 | 1587.5 | 2.94e-07 |
| 0.01 | single | 96 | 2,009/7,155 | 7.636 | 28.887 | 584.8 | 263.0 | 414 | 1541.1 | 2.93e-07 |
| 0.03 | single | 96 | 1,551/7,155 | 2.973 | 11.483 | 584.8 | 236.9 | 334 | 1571.3 | 1.11e-06 |
| 0.08 | single | 96 | 1,209/7,155 | 3.849 | 14.895 | 584.8 | 214.3 | 267 | 1532.4 | 4.88e-05 |
| 0.002 | double | 96 | 2,806/7,155 | 4.718 | 18.348 | 584.8 | 317.6 | 573 | 1587.9 | 2.08e-10 |
| 0.03 | double | 96 | 1,551/7,155 | 3.541 | 13.573 | 584.8 | 236.9 | 334 | 1571.2 | 1.09e-06 |

## All reactions

Step zero starts from the first solve. Each extra step solves for the most recent residual, adds the correction in double precision and applies the complete stored matrix again. Solve and evaluation columns give the current step. Total and CPU are cumulative from the start of setup. RSS through the step includes the retained strips. Report the maximum relative residual and current change per incident column. Compare raw and corrected magnitudes to the original reference in [TREES](TREES.md). Split the columns at 40 dB below its joint peak. Δ is maximum absolute complex error relative to that peak for the stationary value.

| t | Product | Step | Solve s | Eval s | Total s | CPU s | MiB | Residual | Current | Raw dB | Weak raw | Stationary dB | Weak stationary | Δ |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | single | 0 | 1.837 | 1.801 | 22.339 | 87.055 | 1546.8 | 1.14e-06 | 2.37e-06 | 8.493e-06 | 0.001365 | 1.342e-05 | 0.001863 | 9.509e-08 |
| 0 | single | 1 | 1.409 | 1.108 | 24.898 | 97.235 | 1546.8 | 2.52e-07 | 3.66e-06 | 1.342e-05 | 0.001863 | 1.447e-05 | 0.001858 | 8.836e-08 |
| 0 | single | 2 | 0.990 | 0.792 | 26.744 | 104.530 | 1546.8 | 2.04e-07 | 3.66e-06 | 1.447e-05 | 0.001858 | 1.487e-05 | 0.001944 | 8.902e-08 |
| 0.0003 | single | 0 | 0.736 | 1.255 | 11.923 | 46.480 | 1497.4 | 6.61e-05 | 0.000204 | 0.0007905 | 0.02618 | 1.456e-05 | 0.001806 | 9.222e-08 |
| 0.0003 | single | 1 | 0.852 | 0.830 | 13.638 | 53.320 | 1497.4 | 3.75e-07 | 3.65e-06 | 1.456e-05 | 0.001806 | 1.366e-05 | 0.001937 | 9.108e-08 |
| 0.0003 | single | 2 | 0.640 | 0.869 | 15.182 | 59.476 | 1497.4 | 2.18e-07 | 3.66e-06 | 1.366e-05 | 0.001937 | 1.345e-05 | 0.001828 | 8.833e-08 |
| 0.002 | single | 0 | 0.478 | 0.925 | 7.182 | 27.897 | 1497.2 | 0.000491 | 0.00139 | 0.006681 | 0.1835 | 1.329e-05 | 0.001655 | 9.259e-08 |
| 0.002 | single | 1 | 0.450 | 0.787 | 8.446 | 32.938 | 1497.2 | 4.94e-07 | 3.81e-06 | 1.329e-05 | 0.001655 | 1.356e-05 | 0.001795 | 8.732e-08 |
| 0.002 | single | 2 | 0.445 | 0.766 | 9.676 | 37.853 | 1497.2 | 2.28e-07 | 3.66e-06 | 1.356e-05 | 0.001796 | 1.407e-05 | 0.001874 | 8.763e-08 |
| 0.01 | single | 0 | 0.647 | 1.027 | 9.312 | 35.569 | 1497.3 | 0.00278 | 0.00708 | 0.02914 | 3.576 | 9.016e-05 | 0.01104 | 4.52e-07 |
| 0.01 | single | 1 | 0.720 | 1.368 | 11.423 | 43.667 | 1497.3 | 1.06e-05 | 3.3e-05 | 9.016e-05 | 0.01105 | 1.592e-05 | 0.001849 | 8.945e-08 |
| 0.01 | single | 2 | 0.547 | 1.231 | 13.223 | 50.830 | 1497.3 | 3.28e-07 | 3.66e-06 | 1.602e-05 | 0.001827 | 1.453e-05 | 0.001929 | 8.699e-08 |
| 0.03 | single | 0 | 0.360 | 0.858 | 4.193 | 16.348 | 1497.4 | 0.00817 | 0.021 | 0.1134 | 9.29 | 0.001667 | 0.05499 | 4.094e-06 |
| 0.03 | single | 1 | 0.376 | 1.296 | 5.905 | 23.165 | 1497.4 | 8.28e-05 | 0.000251 | 0.001667 | 0.05499 | 1.287e-05 | 0.001823 | 9.116e-08 |
| 0.03 | single | 2 | 0.505 | 0.944 | 7.380 | 29.031 | 1497.4 | 1.13e-06 | 4.82e-06 | 2.623e-05 | 0.00122 | 1.387e-05 | 0.001897 | 8.912e-08 |
| 0.08 | single | 0 | 1.096 | 0.983 | 5.930 | 23.190 | 1497.1 | 0.0233 | 0.0655 | 0.2088 | 5.409 | 0.00573 | 0.9755 | 3.817e-05 |
| 0.08 | single | 1 | 0.388 | 0.864 | 7.217 | 28.329 | 1497.1 | 0.000843 | 0.00254 | 0.00573 | 0.9755 | 5.046e-05 | 0.001923 | 2.339e-07 |
| 0.08 | single | 2 | 0.366 | 0.910 | 8.516 | 33.500 | 1497.1 | 4.88e-05 | 0.000258 | 0.0004842 | 0.02106 | 1.498e-05 | 0.001984 | 8.799e-08 |
| 0.002 | double | 0 | 0.443 | 1.655 | 6.817 | 26.726 | 1497.3 | 0.000491 | 0.00139 | 0.006681 | 0.1835 | 1.41e-05 | 0.001653 | 9.377e-08 |
| 0.002 | double | 1 | 0.445 | 1.911 | 9.197 | 36.122 | 1497.3 | 3.22e-07 | 3.68e-06 | 1.409e-05 | 0.001653 | 1.348e-05 | 0.001852 | 9.021e-08 |
| 0.002 | double | 2 | 0.515 | 2.461 | 12.199 | 48.035 | 1497.3 | 2.08e-10 | 3.54e-06 | 1.348e-05 | 0.001852 | 1.348e-05 | 0.001852 | 9.021e-08 |
| 0.03 | double | 0 | 0.568 | 1.832 | 5.943 | 23.145 | 1497.2 | 0.00817 | 0.021 | 0.1134 | 9.29 | 0.001665 | 0.05513 | 4.097e-06 |
| 0.03 | double | 1 | 0.433 | 1.765 | 8.196 | 32.076 | 1497.2 | 8.28e-05 | 0.000251 | 0.001665 | 0.05513 | 1.337e-05 | 0.001853 | 9.034e-08 |
| 0.03 | double | 2 | 0.375 | 2.123 | 10.722 | 42.143 | 1497.2 | 1.09e-06 | 4.73e-06 | 2.733e-05 | 0.00125 | 1.348e-05 | 0.001852 | 9.021e-08 |

## Cost at a common reaction threshold

Take the first step passing each limit for each factor. Require both dB maxima to pass. This comparison has the benefit of a known reaction. A field calculation would have to choose a stopping rule without that information. Changes in the current columns still matter for interior fields and transferred waves. The raw times include the full check and quadratic update at the end of each step, even when reporting the uncorrected amplitude.

| Limit dB | Quantity | Fastest t | Product | Step | Time s | MiB | Worst dB | Weak dB | Residual |
|---:|:---|---:|:---|---:|---:|---:|---:|---:|---:|
| 0.1 | raw | 0.03 | single | 1 | 5.905 | 1497.4 | 0.001667 | 0.05499 | 8.28e-05 |
| 0.1 | stationary | 0.03 | single | 0 | 4.193 | 1497.4 | 0.001667 | 0.05499 | 0.00817 |
| 0.01 | raw | 0.03 | single | 2 | 7.380 | 1497.4 | 2.623e-05 | 0.00122 | 1.13e-06 |
| 0.01 | stationary | 0.03 | single | 1 | 5.905 | 1497.4 | 1.287e-05 | 0.001823 | 8.28e-05 |
| 0.001 | raw | No pass | – | – | – | – | – | – | – |
| 0.001 | stationary | No pass | – | – | – | – | – | – | – |

## Reproduce

Prepare the sector and original reaction from [RESPONSE](RESPONSE.md). The last command reads the committed measurements.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.stationary scratch/tree4.npz 0 --corrections 2 --precision single --reference current --batch 96 || exit
  python -m checks.stationary scratch/tree4.npz 0.0003 --corrections 2 --precision single --reference current --batch 96 || exit
  python -m checks.stationary scratch/tree4.npz 0.002 --corrections 2 --precision single --reference current --batch 96 || exit
  python -m checks.stationary scratch/tree4.npz 0.01 --corrections 2 --precision single --reference current --batch 96 || exit
  python -m checks.stationary scratch/tree4.npz 0.03 --corrections 2 --precision single --reference current --batch 96 || exit
  python -m checks.stationary scratch/tree4.npz 0.08 --corrections 2 --precision single --reference current --batch 96 || exit
  python -m checks.stationary scratch/tree4.npz 0.002 --corrections 2 --precision double --reference current --batch 96 || exit
  python -m checks.stationary scratch/tree4.npz 0.03 --corrections 2 --precision double --reference current --batch 96 || exit
) >results/stationary.jsonl
python -m checks.stationary_report results/stationary.jsonl
~~~
