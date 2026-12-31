# Energy budget for all incident polarizations

Linux x64 on AMD EPYC 9V74 80-Core Processor, one native and BLAS thread. Each row runs in a new process. Wall time covers the original solve with the power check. Check time is the additional spherical integration, included in the wall time. CPU seconds include the original solve and check. Reference time is a separate full bistatic solve. Peak MiB covers the whole process. These accuracy checks ran at reduced priority, overlapping rim and tensor tests within a four-core quota.

Use [balance.py](../checks/balance.py) for the physical targets. M takes the first independent illumination of a monostatic run. B uses a fixed transmitter at 29° azimuth and 16° elevation. Record its actual direction and polarization vectors after all symmetry transformations. The check retains the two transmit currents and integrates a series of receive directions without a second factorization. It handles nonzero cross terms in the two Hermitian power matrices. See [the derivation](../METHOD.md#polarization-and-power).

Independently call the public bistatic API over a rotated product grid. At the forward direction the receive H vector points opposite the transmit H vector. Compute scalar powers for V, H, V+H and V+jH in the recorded basis. Recover both full matrices from these real powers. ΔE and ΔS measure the operator norm of each matrix difference divided by the larger extinction or scattering norm from the original call. These measure consistency, including reconstruction of physical currents from sectors. They do not measure physical RCS error.

| Target | Cut | GHz | Minimum | Algorithm | DOF | Rays | Wall s | Check s | CPU s | Ref s | MiB | ΔE | ΔS |
|:---|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pec | M | 0.69 | 360 | dense | 624 | 409 | 0.562 | 0.097 | 0.565 | 0.748 | 78.2 | 8.62e-16 | 3.21e-16 |
| mirror | M | 0.69 | 360 | dense | 744 | 409 | 0.710 | 0.267 | 0.709 | 1.095 | 79.9 | 4.7e-16 | 5.65e-16 |
| cyclic | M | 0.69 | 360 | cyclic | 1,836 | 409 | 1.192 | 0.666 | 1.187 | 2.582 | 158.7 | 4.78e-16 | 5.1e-16 |
| resistive | M | 0.69 | 360 | dense | 472 | 409 | 0.390 | 0.141 | 0.375 | 0.396 | 77.9 | 4.85e-16 | 3.54e-16 |
| loaded | M | 0.69 | 360 | dense | 1,248 | 409 | 0.549 | 0.146 | 0.534 | 0.625 | 92.4 | 4.63e-16 | 1.76e-16 |
| solid | M | 0.69 | 360 | dense | 1,248 | 409 | 1.010 | 0.257 | 0.981 | 1.166 | 95.9 | 1.01e-15 | 5.28e-16 |
| film | M | 0.69 | 360 | dense | 1,304 | 409 | 1.174 | 0.118 | 1.172 | 1.546 | 108.7 | 5.3e-16 | 6.81e-17 |
| layer | M | 0.69 | 360 | dense | 684 | 409 | 1.233 | 0.109 | 0.962 | 1.834 | 81.9 | 6.6e-16 | 1.23e-15 |
| tensor | M | 0.69 | 360 | volume | 2,448 | 409 | 0.168 | 0.018 | 0.168 | 0.198 | 65.8 | 6.34e-16 | 3.77e-16 |
| coupled | M | 0.69 | 360 | hybrid | 2,928 | 333 | 10.705 | 0.811 | 8.447 | 14.016 | 289.0 | 2.34e-16 | 1.11e-15 |
| chief | M | 0.69 | 360 | symmetric | 624 | 409 | 0.623 | 0.108 | 0.621 | 0.517 | 78.8 | 6.03e-16 | 2.69e-16 |
| axial | M | 0.69 | 360 | axial | 744 | 409 | 0.638 | 0.266 | 0.639 | 0.601 | 81.7 | 2.8e-16 | 3.76e-16 |
| symmetric | M | 0.69 | 360 | symmetric | 1,248 | 409 | 1.212 | 0.135 | 1.210 | 1.308 | 92.0 | 2.29e-16 | 3.51e-16 |
| mirror | B | 0.69 | 320 | dense | 672 | 409 | 0.389 | 0.123 | 0.389 | 0.435 | 78.4 | 1.96e-16 | 4.2e-16 |
| cyclic | B | 0.69 | 320 | cyclic | 1,836 | 409 | 0.868 | 0.401 | 0.863 | 0.893 | 158.6 | 9.14e-16 | 8.2e-16 |
| loaded | B | 0.69 | 320 | dense | 912 | 409 | 0.509 | 0.153 | 0.502 | 0.580 | 83.4 | 2.51e-16 | 3.58e-16 |
| solid | B | 0.69 | 320 | dense | 912 | 409 | 0.713 | 0.118 | 0.713 | 0.798 | 85.6 | 1.45e-15 | 1.02e-15 |
| film | B | 0.69 | 320 | dense | 1,140 | 409 | 1.225 | 0.166 | 1.155 | 1.388 | 100.7 | 1.02e-15 | 1.48e-16 |
| tensor | B | 0.69 | 320 | volume | 2,448 | 409 | 0.150 | 0.020 | 0.150 | 0.129 | 65.6 | 1.31e-15 | 7.56e-16 |
| coupled | B | 0.69 | 320 | hybrid | 2,928 | 333 | 9.252 | 0.449 | 8.208 | 6.592 | 288.6 | 1.15e-15 | 1.46e-15 |
| chief | B | 0.69 | 320 | symmetric | 456 | 409 | 0.337 | 0.060 | 0.337 | 0.340 | 76.1 | 8.65e-16 | 7.16e-16 |

## Energy errors

The smaller and larger absorption eigenvalues give the extrema over all unit Jones vectors. Units are square meters. A lossless model should give zero absorption. A passive one should have nonnegative absorption for every such vector. Violation and quadrature change use the same normalization as the matrix checks. The residual is the relative error in the linear solve or its independent projection. All alerts appear in the raw JSON records.

| Target | Cut | Minimum | Law | Least m² | Greatest m² | Scale m² | Violation | Quadrature change | Residual | Power alert |
|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|:---|
| pec | M | 360 | lossless | 1.577e-05 | 1.639e-05 | 0.04834 | 0.000339 | 1.01e-15 | 2.71e-15 | no |
| mirror | M | 360 | lossless | 7.707e-05 | 8.166e-05 | 0.1069 | 0.0007639 | 2.11e-12 | 2.65e-15 | no |
| cyclic | M | 360 | lossless | 4.814e-05 | 5.698e-05 | 0.107 | 0.0005323 | 2.98e-12 | 5.98e-15 | no |
| resistive | M | 360 | passive | 0.02531 | 0.03427 | 0.05889 | 0 | 5.43e-13 | 2.61e-15 | no |
| loaded | M | 360 | passive | 0.03912 | 0.03913 | 0.07019 | 0 | 1.01e-16 | 2.52e-15 | no |
| solid | M | 360 | lossless | -2.039e-08 | -1.919e-08 | 0.01059 | 1.925e-06 | 9.83e-16 | 4.6e-15 | no |
| film | M | 360 | passive | 0.01947 | 0.02286 | 0.0276 | 0 | 9.28e-16 | 2.33e-15 | no |
| layer | M | 360 | lossless | 1.559e-07 | 2.223e-07 | 0.06971 | 3.189e-06 | 4.26e-16 | 2.34e-15 | no |
| tensor | M | 360 | lossless | 2.793e-05 | 4.738e-05 | 0.009726 | 0.004871 | 1.79e-16 | 1.9e-07 | no |
| coupled | M | 360 | lossless | -6.38e-06 | -4.656e-06 | 0.03232 | 0.0001974 | 5.72e-11 | 1e-07 | no |
| chief | M | 360 | lossless | 1.697e-07 | 2.658e-07 | 0.04833 | 5.499e-06 | 1.45e-16 | 4.18e-06 | no |
| axial | M | 360 | lossless | 7.706e-05 | 8.168e-05 | 0.1069 | 0.000764 | 2.12e-12 | 1.16e-06 | no |
| symmetric | M | 360 | passive | 0.03912 | 0.03913 | 0.07019 | 0 | 2.47e-16 | 8.45e-07 | no |
| mirror | B | 320 | lossless | 8.925e-05 | 9.425e-05 | 0.1032 | 0.000913 | 2.12e-12 | 2.45e-15 | no |
| cyclic | B | 320 | lossless | 4.763e-05 | 5.671e-05 | 0.1033 | 0.0005489 | 2.16e-12 | 3.34e-15 | no |
| loaded | B | 320 | passive | 0.03899 | 0.03902 | 0.06996 | 0 | 2.98e-16 | 2.09e-15 | no |
| solid | B | 320 | lossless | -6.027e-08 | -5.313e-08 | 0.01046 | 5.765e-06 | 8.36e-16 | 3.29e-15 | no |
| film | B | 320 | passive | 0.01932 | 0.02286 | 0.02765 | 0 | 8.54e-16 | 2.39e-15 | no |
| tensor | B | 320 | lossless | 2.882e-05 | 4.743e-05 | 0.00974 | 0.00487 | 5.34e-16 | 1.92e-07 | no |
| coupled | B | 320 | lossless | -4.997e-06 | -1.89e-06 | 0.03414 | 0.0001464 | 4.87e-11 | 1.02e-07 | no |
| chief | B | 320 | lossless | 4.112e-07 | 7.48e-07 | 0.04817 | 1.553e-05 | 2.9e-16 | 1.8e-06 | no |


## Reproduce from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest checks.test_power
(
  nice -n 12 python -m checks.power_cases pec --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases mirror --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases cyclic --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases resistive --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases loaded --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases solid --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases film --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases layer --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases tensor --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases coupled --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases chief --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases axial --ghz 0.69 --minimum 360 --order 15 || exit
  nice -n 12 python -m checks.power_cases symmetric --ghz 0.69 --minimum 360 --order 15 || exit
) >results/power_mono.jsonl
(
  nice -n 12 python -m checks.power_cases mirror --ghz 0.69 --minimum 320 --order 15 --fixed || exit
  nice -n 12 python -m checks.power_cases cyclic --ghz 0.69 --minimum 320 --order 15 --fixed || exit
  nice -n 12 python -m checks.power_cases loaded --ghz 0.69 --minimum 320 --order 15 --fixed || exit
  nice -n 12 python -m checks.power_cases solid --ghz 0.69 --minimum 320 --order 15 --fixed || exit
  nice -n 12 python -m checks.power_cases film --ghz 0.69 --minimum 320 --order 15 --fixed || exit
  nice -n 12 python -m checks.power_cases tensor --ghz 0.69 --minimum 320 --order 15 --fixed || exit
  nice -n 12 python -m checks.power_cases coupled --ghz 0.69 --minimum 320 --order 15 --fixed || exit
  nice -n 12 python -m checks.power_cases chief --ghz 0.69 --minimum 320 --order 15 --fixed || exit
) >results/power_bi.jsonl
python -m checks.power_report results/power_mono.jsonl results/power_bi.jsonl
~~~
