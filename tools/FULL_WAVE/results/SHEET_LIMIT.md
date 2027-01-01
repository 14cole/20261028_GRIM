# Low-frequency pilot with free sheet resistance

Linux x64, AMD EPYC 9V74 80-Core Processor, one core with NumPy 2.3.5 and SciPy 1.17.0.
Each row runs in a fresh process. Other work shared the machine.
Measure assembly, change of basis, LU, both incident columns and
all four receive and transmit pairs over the bistatic cut.
Omit mesh creation and the subsequent condition and residual tests.
Peak MiB is process-wide. This dense prototype compares stability.
Small time differences here cannot select a faster implementation.

The load is 2e+06 Ω per square. Sphere is entirely resistive.
Split replaces the lower half with PEC. Fin is a resistive annulus
joined to a conducting drum, with a three-way edge. Use a = 0.1 m
for the electrical size of each fixture. The panel grids are fixed.
All methods split the scalar and vector potentials before scaling.

* Ordinary uses unweighted fundamental cycles of a breadth-first forest.
* Scaled attenuates each of those cycles touching a resistive panel.
* Tree prioritizes unloaded arcs of the triangle graph before scaling.
* Star also chooses the least loaded panel as the common half of each
  junction. The other bases use resistive panels first.
* SVD separates the null space of the loaded half currents before
  multiplying by the large load coefficient. Set the resulting exact
  zeros explicitly. This provides the algebraic control.

The measured reciprocal condition number is an estimate in the
one-norm. The residual is relative in the Frobenius norm. Field error
means max |ΔF| divided by the largest amplitude of the corresponding
SVD field. All controls share the discretization.

| method | least rcond | largest residual | largest field error |
|---|---:|---:|---:|
| ordinary | 3.103e-20 | 0.08177 | 0.01311 |
| scaled | 3.023e-18 | 1.851e-08 | 0.00565 |
| tree | 4.814e-18 | 6.641e-09 | 0.0009004 |
| star | 3.972e-07 | 2e-14 | 5.931e-13 |
| svd | 3.923e-07 | 4.558e-13 | 0 |

## Check the control against the sphere series

For the regular Riccati function u and outgoing function h use
u′²/(ζ + u′h′) and u²/(ζ + uh) for the TM and TE coefficient.
Here ζ is sheet impedance divided by the free-space wave impedance.
Continuity of the tangential electric field and the current jump give
these forms after using uh′ − hu′ = −i. The normalized complex difference
at zero load from the PEC reference is 1.999e-15. The difference
from the separate radial jump determinant on monostatic returns is 1.265e-15.
Run `check_series` in this script for the test frequencies and loads.

The raw prototype stores the two-by-two reaction matrix in row order
(VV, VH, HV, HH). Reorder to VV, HH, VH, HV before scoring the sphere.
The first group includes nonzero amplitudes within 40 dB of the peak.
Weak includes all smaller amplitudes down to 1e−12 of peak. The last
column reports absolute leakage at the remaining analytic zeros.

| k₀a | currents | % within 1 dB through floor | worst dB | weak dB | over 3 dB | weak over 3 dB | peak field error | leakage m |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.09 | 480 | 100.000 | 0.1994 | 0.2828 | 0 | 0 | 0.02269 | 1.204e-15 |
| 2e-06 | 480 | 100.000 | 0.2988 | 0.4326 | 0 | 0 | 0.03381 | 3.037e-28 |
| 2e-10 | 480 | 100.000 | 0.2988 | 0 | 0 | 0 | 0.03381 | 2.286e-35 |

## Per-run measurements

Loaded is the number of cycles with nonzero load out of the cycle count.
The SVD reports the rank of the half-current restriction.

| case | k₀a | basis | loaded | rcond | residual | field error | wall s | CPU s | peak MiB |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| sphere | 0.09 | ordinary | 161/161 | 2.03e-09 | 9.73e-14 | 2.11e-15 | 4.789 | 2.277 | 104.7 |
| sphere | 0.09 | scaled | 161/161 | 0.00016 | 7.67e-15 | 4.68e-15 | 4.661 | 1.970 | 105.4 |
| sphere | 0.09 | tree | 161/161 | 2.34e-05 | 1.37e-14 | 3.46e-15 | 2.168 | 1.262 | 104.9 |
| sphere | 0.09 | star | 161/161 | 2.34e-05 | 1.37e-14 | 3.46e-15 | 2.644 | 1.291 | 105.6 |
| sphere | 0.09 | svd | 161/161 | 1.65e-05 | 8.26e-15 | 0 | 4.333 | 2.210 | 113.3 |
| sphere | 2e-06 | ordinary | 161/161 | 3.1e-16 | 6.46e-11 | 4.84e-15 | 6.739 | 2.542 | 104.7 |
| sphere | 2e-06 | scaled | 161/161 | 2.94e-06 | 6.64e-15 | 4.58e-15 | 1.447 | 1.282 | 104.9 |
| sphere | 2e-06 | tree | 161/161 | 3.97e-07 | 2e-14 | 5.23e-15 | 3.027 | 1.553 | 105.7 |
| sphere | 2e-06 | star | 161/161 | 3.97e-07 | 2e-14 | 5.23e-15 | 3.656 | 1.744 | 105.0 |
| sphere | 2e-06 | svd | 161/161 | 5.32e-06 | 8.68e-15 | 0 | 5.047 | 2.135 | 113.1 |
| sphere | 2e-10 | ordinary | 161/161 | 3.1e-20 | 6.41e-11 | 3.89e-16 | 2.584 | 1.346 | 104.8 |
| sphere | 2e-10 | scaled | 161/161 | 2.97e-06 | 5e-15 | 3.89e-16 | 3.039 | 2.480 | 105.2 |
| sphere | 2e-10 | tree | 161/161 | 3.99e-07 | 9.82e-15 | 3.31e-15 | 3.260 | 2.025 | 105.3 |
| sphere | 2e-10 | star | 161/161 | 3.99e-07 | 9.82e-15 | 3.31e-15 | 3.187 | 2.206 | 104.8 |
| sphere | 2e-10 | svd | 161/161 | 5.52e-06 | 5.03e-15 | 0 | 5.893 | 2.175 | 113.0 |
| split | 0.09 | ordinary | 105/161 | 2.43e-11 | 4.45e-10 | 3.68e-11 | 2.499 | 1.118 | 104.2 |
| split | 0.09 | scaled | 105/161 | 7.51e-10 | 3.84e-12 | 2.6e-11 | 2.577 | 1.209 | 104.3 |
| split | 0.09 | tree | 88/161 | 1.44e-06 | 1.55e-15 | 5.81e-13 | 2.235 | 1.706 | 105.0 |
| split | 0.09 | star | 88/161 | 1.6e-06 | 1.58e-15 | 5.81e-13 | 2.083 | 1.379 | 104.2 |
| split | 0.09 | svd | 88/161 | 3.92e-07 | 2.82e-13 | 0 | 3.750 | 1.694 | 106.9 |
| split | 2e-06 | ordinary | 105/161 | 3.76e-16 | 9.5e-06 | 1.16e-06 | 2.522 | 1.924 | 104.5 |
| split | 2e-06 | scaled | 105/161 | 3.23e-14 | 2.85e-10 | 1.65e-06 | 2.664 | 1.942 | 104.7 |
| split | 2e-06 | tree | 88/161 | 1.17e-06 | 1.56e-15 | 5.26e-15 | 6.087 | 1.118 | 104.3 |
| split | 2e-06 | star | 88/161 | 1.3e-06 | 1.66e-15 | 7.59e-15 | 4.467 | 1.529 | 104.5 |
| split | 2e-06 | svd | 88/161 | 6.21e-06 | 1.51e-15 | 0 | 3.301 | 1.758 | 106.5 |
| split | 2e-10 | ordinary | 105/161 | 3.76e-20 | 0.0818 | 0.0131 | 3.412 | 1.591 | 104.6 |
| split | 2e-10 | scaled | 105/161 | 3.02e-18 | 1.85e-08 | 0.00565 | 9.105 | 2.800 | 104.1 |
| split | 2e-10 | tree | 88/161 | 1.17e-06 | 1.47e-15 | 3.05e-15 | 2.538 | 1.955 | 104.8 |
| split | 2e-10 | star | 88/161 | 1.31e-06 | 1.13e-15 | 3.77e-15 | 9.347 | 1.905 | 104.4 |
| split | 2e-10 | svd | 88/161 | 6.39e-06 | 1.32e-15 | 0 | 2.330 | 1.932 | 106.9 |
| fin | 0.09 | ordinary | 38/65 | 1.52e-10 | 2.84e-10 | 2.49e-11 | 3.348 | 0.923 | 77.5 |
| fin | 0.09 | scaled | 38/65 | 6.69e-10 | 2.24e-12 | 2.81e-11 | 1.536 | 1.131 | 76.8 |
| fin | 0.09 | tree | 31/65 | 8e-10 | 1.64e-12 | 1.69e-11 | 4.533 | 1.738 | 77.3 |
| fin | 0.09 | star | 16/65 | 1.06e-05 | 1.31e-15 | 5.93e-13 | 3.751 | 1.476 | 77.0 |
| fin | 0.09 | svd | 16/65 | 7.4e-07 | 4.56e-13 | 0 | 1.404 | 0.987 | 77.2 |
| fin | 2e-06 | ordinary | 38/65 | 2.84e-15 | 6.09e-06 | 1.53e-06 | 6.352 | 2.115 | 77.3 |
| fin | 2e-06 | scaled | 38/65 | 1.21e-13 | 9.05e-11 | 1.82e-06 | 2.281 | 1.703 | 76.9 |
| fin | 2e-06 | tree | 31/65 | 6.96e-14 | 9.18e-11 | 2.28e-07 | 5.597 | 1.942 | 77.5 |
| fin | 2e-06 | star | 16/65 | 0.000118 | 1.04e-15 | 1.18e-15 | 2.674 | 1.195 | 77.8 |
| fin | 2e-06 | svd | 16/65 | 2.41e-05 | 1.16e-15 | 0 | 8.735 | 1.644 | 77.4 |
| fin | 2e-10 | ordinary | 38/65 | 2.84e-19 | 0.0813 | 0.00984 | 23.035 | 1.424 | 77.0 |
| fin | 2e-10 | scaled | 38/65 | 1.26e-17 | 1.32e-08 | 0.00249 | 8.665 | 1.573 | 77.5 |
| fin | 2e-10 | tree | 31/65 | 4.81e-18 | 6.64e-09 | 0.0009 | 9.037 | 1.635 | 77.4 |
| fin | 2e-10 | star | 16/65 | 0.000118 | 9.36e-16 | 9.06e-16 | 2.411 | 1.603 | 77.3 |
| fin | 2e-10 | svd | 16/65 | 2.47e-05 | 9.24e-16 | 0 | 2.241 | 1.799 | 78.4 |

## Repeat from tools/FULL_WAVE

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for name in sphere split fin; do
  for x in .09 2.e-6 2.e-10; do
    for m in ordinary scaled tree star svd; do
      nice -n 19 python -m checks.loaded_loops "$name" "$x" "$m" || exit
    done
  done
done >results/loop_pilot.jsonl
python -m checks.loaded_report_low
```
