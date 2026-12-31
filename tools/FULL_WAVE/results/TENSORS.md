# Variable anisotropic media with known exterior fields

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. One native worker and BLAS thread. Wall and CPU seconds cover the entire 3-D call. Process peak in MiB includes the small reference and earlier runs in each process. Low-priority error checks shared the host with other jobs. Timings include their influence.

Both ε and μ are spatially varying, full symmetric Cartesian tensors in the mapped cases. Use [the material generators](../checks/tensor_reference.py) and [the scattering experiment](../checks/tensor_cases.py). The physical sphere of radius 0.1 m is translated by (0.037, −0.083, 0.024) m. The analytic sphere and the faceted input differ slightly. The test includes that shape error. All transformations preserve the mathematical exterior solution. See [the radial equations](../METHOD.md#independent-tensor-controls).

A bistatic run (B) sends from azimuth 23° and elevation 17° to the Cartesian product of 24 azimuths separated by 15° and 7 elevations. Monostatic (M) uses four directions at elevation 11°. Each of the four channels counts independently. Each reference peak is shared across all directions and channels in that run. The weak column is below −40 dB. Values below 1e−12 of peak count as mathematical zeros with absolute leakage in meters. See [all nonzero changes over 1 dB](tensor_misses.csv).

## Control stability

Change the radial truncation from 14 to 22 orders and integration tolerance from 1e−9 to 1e−12. For the constant medium compare the spherical Bessel solution at the lower order to the integrated radial states at the higher one. Air is prescribed as exactly zero. Times include both reference calls. RSS is the peak of their containing process.

| Virtual profile | ka | GHz | Mode | Peak m | Max change m | Reference s | MiB |
|:---|---:|---:|:---|---:|---:|---:|---:|
| air | 1.32 | 0.6298176 | B | 0 | 0 | 0.181 | 76.4 |
| constant | 1.32 | 0.6298176 | B | 0.0817969 | 7.076e-17 | 0.392 | 76.0 |
| constant | 1.71 | 0.8159 | M | 0.00748353 | 1.365e-16 | 0.217 | 172.7 |
| contrast | 1.32 | 0.6298176 | B | 0.142469 | 5.509e-16 | 0.294 | 76.1 |
| contrast | 1.71 | 0.8159 | B | 0.188121 | 5.477e-15 | 0.686 | 172.5 |
| radial | 0.98 | 0.4675918 | M | 0.010458 | 4.351e-17 | 0.318 | 172.5 |
| radial | 1.32 | 0.6298176 | B | 0.0735381 | 1.816e-16 | 0.606 | 76.6 |
| radial | 2.03 | 0.9685831 | B | 0.156953 | 1.161e-15 | 0.335 | 91.6 |

## Volume solver

A numerical grid label is the requested number of cells across the diameter. Standard and fine use the automatic pair of grids. Both direct solves count in the time. Extrapolation is attempted after checking the change. ΔF / peak includes the phase of the translated solution. Residual is the largest relative linear residual on the returned grid before extrapolation.

| Profile | Map | ka | Mode | Grid | DOF | Wall s | CPU s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | Zeros | Leak m | ΔF / peak | Residual |
|:---|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| air | linear | 1.32 | B | 10 | 4,176 | 1.20 | 1.20 | 76.4 | – | – | – | – | – | – | – | 672 | 7.74e-05 | – | 3.7e-08 |
| air | linear | 1.32 | B | 16 | 16,080 | 1.29 | 1.29 | 91.8 | – | – | – | – | – | – | – | 672 | 4.7e-05 | – | 7.25e-08 |
| air | linear | 1.32 | B | standard | 63,312 | 6.64 | 6.34 | 172.1 | – | – | – | – | – | – | – | 672 | 2.83e-05 | – | 1.19e-07 |
| air | smooth | 1.32 | B | 10 | 4,176 | 0.99 | 0.98 | 76.5 | – | – | – | – | – | – | – | 672 | 0.000108 | – | 1.8e-07 |
| air | smooth | 1.32 | B | 16 | 16,080 | 1.48 | 1.48 | 91.4 | – | – | – | – | – | – | – | 672 | 4.27e-05 | – | 3.31e-08 |
| air | smooth | 1.32 | B | standard | 63,312 | 4.59 | 4.58 | 173.0 | – | – | – | – | – | – | – | 672 | 1.62e-05 | – | 4.76e-08 |
| constant | none | 1.32 | B | 10 | 4,176 | 1.08 | 1.07 | 76.0 | 632 | 92.25% | 1 | 3.121 | 12 | 3 | 7.083 | 28 | 4.37e-05 | 0.02374 | 1.28e-07 |
| constant | none | 1.32 | B | 16 | 16,080 | 1.68 | 1.59 | 92.1 | 632 | 97.31% | 0 | 2.163 | 12 | 2 | 3.809 | 28 | 3.76e-05 | 0.01164 | 1.83e-07 |
| constant | none | 1.32 | B | standard | 63,312 | 5.45 | 4.33 | 173.1 | 632 | 100.00% | 0 | 0.1475 | 12 | 0 | 0.1742 | 28 | 1.07e-05 | 0.003335 | 5.17e-08 |
| constant | linear | 1.32 | B | 10 | 4,176 | 0.99 | 0.94 | 76.5 | 632 | 91.77% | 1 | 3.315 | 12 | 3 | 8.168 | 28 | 0.000104 | 0.02527 | 1.12e-07 |
| constant | linear | 1.32 | B | 16 | 16,080 | 1.53 | 1.39 | 91.9 | 632 | 97.63% | 0 | 2.304 | 12 | 2 | 4.124 | 28 | 5.99e-05 | 0.01252 | 6.37e-08 |
| constant | linear | 1.32 | B | standard | 63,312 | 9.44 | 7.45 | 173.3 | 632 | 100.00% | 0 | 0.1827 | 12 | 0 | 0.3301 | 28 | 2.16e-05 | 0.003487 | 9.61e-08 |
| radial | none | 1.32 | B | 10 | 4,176 | 1.58 | 1.19 | 76.6 | 636 | 88.05% | 6 | 3.437 | 8 | 0 | 2.033 | 28 | 4.04e-05 | 0.02575 | 6.72e-08 |
| radial | none | 1.32 | B | 16 | 16,080 | 3.99 | 2.95 | 92.0 | 636 | 95.44% | 0 | 2.049 | 8 | 0 | 1.529 | 28 | 3.66e-05 | 0.0146 | 7.49e-08 |
| radial | none | 1.32 | B | standard | 63,312 | 7.35 | 5.70 | 174.1 | 636 | 100.00% | 0 | 0.2153 | 8 | 0 | 0.2306 | 28 | 6.44e-06 | 0.001626 | 9.31e-08 |
| radial | linear | 1.32 | B | 10 | 4,176 | 1.50 | 1.50 | 76.6 | 636 | 85.22% | 2 | 3.229 | 8 | 0 | 2.597 | 28 | 0.000189 | 0.02722 | 1.82e-07 |
| radial | linear | 1.32 | B | 16 | 16,080 | 1.55 | 1.55 | 91.6 | 636 | 93.87% | 0 | 1.871 | 8 | 0 | 1.756 | 28 | 0.000144 | 0.01546 | 1.04e-07 |
| radial | linear | 1.32 | B | standard | 63,312 | 5.16 | 5.15 | 172.7 | 636 | 100.00% | 0 | 0.3128 | 8 | 0 | 0.3564 | 28 | 2.63e-05 | 0.001856 | 1.74e-07 |
| contrast | smooth | 1.32 | B | 10 | 4,176 | 0.90 | 0.90 | 76.1 | 634 | 88.49% | 5 | 6.913 | 10 | 4 | 14.94 | 28 | 0.000367 | 0.04925 | 1.05e-07 |
| contrast | smooth | 1.32 | B | 16 | 16,080 | 1.49 | 1.49 | 91.8 | 634 | 96.69% | 2 | 4.804 | 10 | 4 | 12.37 | 28 | 0.000165 | 0.02256 | 1.14e-07 |
| contrast | smooth | 1.32 | B | standard | 63,312 | 6.29 | 6.25 | 173.1 | 634 | 100.00% | 0 | 0.484 | 10 | 0 | 0.3945 | 28 | 9.06e-05 | 0.009174 | 1.84e-07 |
| radial | smooth | 2.03 | B | 16 | 16,080 | 1.51 | 1.51 | 91.6 | 644 | 95.81% | 0 | 2.687 | 0 | 0 | 0 | 28 | 0.000312 | 0.01932 | 1.69e-07 |
| radial | smooth | 2.03 | B | standard | 63,312 | 5.30 | 5.29 | 172.7 | 644 | 100.00% | 0 | 0.4792 | 0 | 0 | 0 | 28 | 0.000108 | 0.006736 | 1.66e-07 |
| radial | smooth | 2.03 | B | fine | 204,210 | 15.57 | 15.49 | 359.2 | 644 | 100.00% | 0 | 0.2224 | 0 | 0 | 0 | 28 | 5.27e-05 | 0.002267 | 1.49e-07 |
| contrast | linear | 1.71 | B | standard | 63,312 | 14.27 | 10.14 | 172.5 | 630 | 100.00% | 0 | 0.4558 | 14 | 0 | 1.639 | 28 | 0.000129 | 0.01213 | 1.29e-07 |
| contrast | linear | 1.71 | B | fine | 204,210 | 25.21 | 20.41 | 377.7 | 630 | 100.00% | 0 | 0.1995 | 14 | 0 | 0.7368 | 28 | 5.53e-05 | 0.004817 | 1.79e-07 |
| radial | smooth | 0.98 | M | standard | 63,312 | 11.18 | 10.72 | 172.5 | 8 | 100.00% | 0 | 0.01134 | 0 | 0 | 0 | 8 | 2.05e-05 | 0.002039 | 1.9e-07 |
| constant | linear | 1.71 | M | standard | 63,312 | 15.59 | 14.03 | 172.7 | 8 | 100.00% | 0 | 0.1714 | 0 | 0 | 0 | 8 | 1.33e-05 | 0.02969 | 1.94e-07 |

## Results by selection

The series trials use ka = 1.32. The check set changes size and mapping and includes monostatic examples. It was run after fixing the grids. Mathematical zeros do not have a decibel error. For the two mapped-air calculations only the absolute leakage is meaningful.

| Set and grid | Above floor | >1 dB | >3 dB | Worst dB | Weak | Weak >3 dB | Weak worst dB | Zero count | Worst leakage m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| series 10 | 3,170 | 344 | 15 | 6.913 | 50 | 10 | 14.94 | 1,484 | 0.0003667 |
| series 16 | 3,170 | 121 | 2 | 4.804 | 50 | 8 | 12.37 | 1,484 | 0.0001651 |
| series standard | 3,170 | 0 | 0 | 0.484 | 50 | 0 | 0.3945 | 1,484 | 9.06e-05 |
| check 16 | 644 | 27 | 0 | 2.687 | 0 | 0 | 0 | 28 | 0.0003116 |
| check standard | 1,290 | 0 | 0 | 0.4792 | 14 | 0 | 1.639 | 72 | 0.0001286 |
| check fine | 1,274 | 0 | 0 | 0.2224 | 14 | 0 | 0.7368 | 56 | 5.532e-05 |

## Refusals and warnings

Every explicit single-grid run carries an experimental warning. For each automatic solve, and each refused case, the list below gives the individual outcome. Other alerts for the explicit grids remain in the raw records.

* air linear ka=1.32 B standard — Direct grid. 662 samples differ by over 1 dB under refinement. 6 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement. Complex field changed by more than 5% of peak under refinement. Volume extrapolation rejected. Correction exceeds half the refined peak
* air smooth ka=1.32 B standard — Direct grid. 670 samples differ by over 1 dB under refinement. Complex field changed by more than 5% of peak under refinement. Volume extrapolation rejected. Correction exceeds half the refined peak
* constant none ka=1.32 B standard — Applied extrapolation. 21 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* constant linear ka=1.32 B standard — Applied extrapolation. High-contrast volume model requires a convergence check. 20 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* radial none ka=1.32 B standard — Applied extrapolation. 18 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* radial linear ka=1.32 B standard — Applied extrapolation. High-contrast volume model requires a convergence check. 22 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* contrast smooth ka=1.32 B standard — Applied extrapolation. High-contrast volume model requires a convergence check. 1 samples differ by over 1 dB under refinement. 29 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* radial smooth ka=2.03 B standard — Applied extrapolation. High-contrast volume model requires a convergence check. 3 samples differ by over 1 dB under refinement. 28 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* radial smooth ka=2.03 B fine — Applied extrapolation. High-contrast volume model requires a convergence check. 27 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* contrast linear ka=1.71 B standard — Applied extrapolation. High-contrast volume model requires a convergence check. 27 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* contrast linear ka=1.71 B fine — Applied extrapolation. High-contrast volume model requires a convergence check. 26 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* radial smooth ka=0.98 M standard — Applied extrapolation. High-contrast volume model requires a convergence check. 8 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement
* constant linear ka=1.71 M standard — Applied extrapolation. High-contrast volume model requires a convergence check. 8 weak samples between 40 and 80 dB below peak differ by over 3 dB under refinement. Complex field changed by more than 5% of peak under refinement

## Reproduce from tools/FULL_WAVE

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest checks.test_tensor_reference
(
  nice -n 12 python -m checks.tensor_cases air linear --ka 1.32 --subdivision 4 --tag series --methods 10 16 standard || exit
  nice -n 12 python -m checks.tensor_cases air smooth --ka 1.32 --subdivision 4 --tag series --methods 10 16 standard || exit
  nice -n 12 python -m checks.tensor_cases constant none --ka 1.32 --subdivision 4 --tag series --methods 10 16 standard || exit
  nice -n 12 python -m checks.tensor_cases constant linear --ka 1.32 --subdivision 4 --tag series --methods 10 16 standard || exit
  nice -n 12 python -m checks.tensor_cases radial none --ka 1.32 --subdivision 4 --tag series --methods 10 16 standard || exit
  nice -n 12 python -m checks.tensor_cases radial linear --ka 1.32 --subdivision 4 --tag series --methods 10 16 standard || exit
  nice -n 12 python -m checks.tensor_cases contrast smooth --ka 1.32 --subdivision 4 --tag series --methods 10 16 standard || exit
) >results/tensor_trial.jsonl
(
  nice -n 12 python -m checks.tensor_cases radial smooth --ka 2.03 --subdivision 4 --tag check --methods 16 standard fine || exit
  nice -n 12 python -m checks.tensor_cases contrast linear --ka 1.71 --subdivision 4 --tag check --methods standard fine || exit
  nice -n 12 python -m checks.tensor_cases radial smooth --ka 0.98 --subdivision 4 --tag check --methods standard --mono || exit
  nice -n 12 python -m checks.tensor_cases constant linear --ka 1.71 --subdivision 4 --tag check --methods standard --mono || exit
) >results/tensor_hold.jsonl
python -m checks.tensor_report results/tensor_trial.jsonl results/tensor_hold.jsonl
~~~
