# End-to-end test of the smooth PEC correction

The public `ring_extrapolate` run returns a corrected complex field or the direct fine field with an alert. Check its two input grids and its output against [the independent circular solutions](FAMILY_ANGLE.md) at 80 panels per wavelength for the weak 2 GHz can and spindle examples. For [the pointed examples](POINTS.md) use the finer GHOST fields from the meridian study. Those profiles have different slopes, rims and tips. They were excluded from selection of the extrapolation order.

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One low-priority worker per process with concurrent jobs. Wall and process CPU seconds cover both grids, error checks and extrapolation. Memory is peak process RSS. Flags count point and additional nearby-direction warnings on the pair. Alerts count all frequency-level alerts.

| Shape | GHz | Currents | Wall s | CPU s | MiB | Scale | Applied | Flags | Alerts |
|:---|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| can | 2 | 19008 + 40176 | 55.506 | 40.704 | 441.8 | 1.18182 | True | 27 | 2 |
| spindle | 2 | 41040 + 95904 | 181.701 | 110.191 | 1164.2 | 0.760057 | True | 18 | 5 |
| cone | 2.4 | 34560 + 48384 | 81.797 | 58.995 | 557.9 | 1.18182 | True | 1 | 1 |
| ogive | 2.4 | 42048 + 58752 | 117.205 | 85.015 | 663.4 | 1.18182 | True | 0 | 0 |
| short | 1.31 | 21024 + 58752 | 101.055 | 51.431 | 650.9 | 1.18182 | True | 0 | 0 |
| tall | 3.11 | 34560 + 74304 | 97.357 | 70.848 | 695.3 | 0.979352 | True | 5 | 3 |
| twin | 2.9 | 33984 + 46656 | 82.313 | 45.656 | 524.0 | 1.18182 | True | 0 | 1 |
| pocket | 2.22 | 29376 + 40896 | 49.487 | 34.474 | 471.9 | 1.18182 | True | 0 | 1 |
| flared | 2.53 | 23040 + 49248 | 96.256 | 35.656 | 492.5 | 1.18182 | True | 1 | 2 |
| truncated | 2.02 | 29952 + 41472 | 144.482 | 42.498 | 474.9 | 1.18182 | True | 0 | 0 |

Through counts samples within 40 dB of the peak of the circular control. Weak includes every other nonzero reference. Give the cross-polar leakage at exact symmetry zeros in meters. Quiet counts errors over 3 dB in either group at directions with no local warning for that channel, even if the overall frequency raised an alert. None of the alerts give an error bound. [All discrepancies above 1 dB](ring_cut_misses.csv) and [fields with diagnostics](ring_cut.jsonl) include the azimuths and weaker returns.

| Shape | Field | Through | ≤1 | >3 | Worst dB | Weak | >3 | Worst weak dB | Quiet | Leakage m | Max ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| can | standard | 2150 | 2148 | 0 | 1.0831 | 366 | 4 | 11.595 | 0 | 3.29426e-05 | 0.0037109 |
| can | fine | 2150 | 2150 | 0 | 0.53819 | 366 | 4 | 4.3206 | 0 | 1.22086e-05 | 0.0017356 |
| can | output | 2150 | 2150 | 0 | 0.15329 | 366 | 0 | 1.2529 | 0 | 1.54814e-05 | 0.00062649 |
| spindle | standard | 1815 | 1809 | 0 | 2.1324 | 701 | 13 | 14.054 | 2 | 2.00724e-05 | 0.011005 |
| spindle | fine | 1815 | 1815 | 0 | 0.63779 | 701 | 4 | 3.7207 | 0 | 5.38023e-06 | 0.003479 |
| spindle | output | 1815 | 1815 | 0 | 0.49998 | 701 | 0 | 2.5749 | 0 | 1.06462e-05 | 0.002253 |
| cone | standard | 360 | 360 | 0 | 0.8637 | 2 | 1 | 4.2741 | 0 | 1.01202e-05 | 0.022262 |
| cone | fine | 360 | 360 | 0 | 0.40166 | 2 | 0 | 1.8614 | 0 | 5.48011e-06 | 0.010199 |
| cone | output | 360 | 360 | 0 | 0.17368 | 2 | 0 | 0.51247 | 0 | 1.9467e-06 | 0.004063 |
| ogive | standard | 361 | 360 | 0 | 1.1276 | 1 | 0 | 0.26075 | 0 | 1.04923e-05 | 0.0068958 |
| ogive | fine | 361 | 361 | 0 | 0.68131 | 1 | 0 | 0.064905 | 0 | 5.75843e-06 | 0.0040363 |
| ogive | output | 361 | 361 | 0 | 0.1393 | 1 | 0 | 0.1403 | 0 | 2.13567e-06 | 0.00075069 |
| short | standard | 362 | 362 | 0 | 0.16233 | 0 | 0 | 0 | 0 | 3.11947e-06 | 0.0044461 |
| short | fine | 362 | 362 | 0 | 0.081937 | 0 | 0 | 0 | 0 | 9.08829e-07 | 0.0025133 |
| short | output | 362 | 362 | 0 | 0.052989 | 0 | 0 | 0 | 0 | 1.88914e-06 | 0.00074348 |
| tall | standard | 361 | 358 | 0 | 1.3273 | 1 | 0 | 2.0501 | 0 | 1.69092e-05 | 0.026616 |
| tall | fine | 361 | 361 | 0 | 0.70973 | 1 | 0 | 0.96123 | 0 | 6.1123e-06 | 0.011721 |
| tall | output | 361 | 361 | 0 | 0.2029 | 1 | 0 | 0.23408 | 0 | 5.46507e-06 | 0.0028684 |
| twin | standard | 361 | 361 | 0 | 0.544 | 1 | 0 | 0.031138 | 0 | 4.32e-07 | 0.012772 |
| twin | fine | 361 | 361 | 0 | 0.2453 | 1 | 0 | 0.063759 | 0 | 3.1315e-07 | 0.0058453 |
| twin | output | 361 | 361 | 0 | 0.10893 | 1 | 0 | 0.10242 | 0 | 6.39695e-07 | 0.0023456 |
| pocket | standard | 359 | 359 | 0 | 0.29278 | 3 | 0 | 0.81507 | 0 | 1.42276e-05 | 0.0047229 |
| pocket | fine | 359 | 359 | 0 | 0.1631 | 3 | 0 | 0.45021 | 0 | 6.74579e-06 | 0.0022347 |
| pocket | output | 359 | 359 | 0 | 0.043057 | 3 | 0 | 0.059376 | 0 | 5.36138e-06 | 0.0012577 |
| flared | standard | 361 | 361 | 0 | 0.269 | 1 | 0 | 0.52031 | 0 | 2.20878e-05 | 0.0038227 |
| flared | fine | 361 | 361 | 0 | 0.16873 | 1 | 0 | 0.081547 | 0 | 7.80907e-06 | 0.0018183 |
| flared | output | 361 | 361 | 0 | 0.11168 | 1 | 0 | 0.41936 | 0 | 1.00962e-05 | 0.00056636 |
| truncated | standard | 362 | 362 | 0 | 0.11117 | 0 | 0 | 0 | 0 | 3.36081e-06 | 0.0028146 |
| truncated | fine | 362 | 362 | 0 | 0.058098 | 0 | 0 | 0 | 0 | 1.93955e-06 | 0.0015901 |
| truncated | output | 362 | 362 | 0 | 0.045131 | 0 | 0 | 0 | 0 | 8.15714e-07 | 0.00043473 |

## Rerun with the motion advisory

These four solves preceded the new geometry alert. Replay them under the same conditions, including the tip examples, and require exact equality of every stored real and imaginary component on both grids and after correction. The error of each new field relative to the original run is zero. The advisory can still change the frequency warnings.

| Body | GHz | Wall s | CPU s | MiB | Alerts before | After | Added |
|:---|---:|---:|---:|---:|---:|---:|:---|
| can | 2 | 71.697 | 28.599 | 442.4 | 2 | 3 | Geometry sensitivity at 33 samples near larger returns. Check HH at az 10, el 30 degrees and inspect fullwave.review --motion |
| spindle | 2 | 112.515 | 83.713 | 1160.4 | 5 | 6 | Geometry sensitivity at 6 samples near larger returns. Check HV at az -71, el 10 degrees and inspect fullwave.review --motion |
| cone | 2.4 | 46.261 | 41.091 | 558.7 | 1 | 2 | Geometry sensitivity at 1 sample near larger returns. Check VV at az 0, el -12 degrees and inspect fullwave.review --motion |
| ogive | 2.4 | 88.024 | 54.216 | 660.4 | 0 | 0 | — |

## Reproduce

Use [the same fixture and GHOST commands](FAMILY_ANGLE.md). Also reproduce [the tip controls](POINTS.md). The first four rows of ring_cut predate the motion advisory. A fresh run of the full loop already contains the added alerts.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for name in can spindle cone ogive short tall twin pocket flared truncated; do
  nice -n 19 python -m checks.ring_cut "$name" || exit
done >results/ring_cut.jsonl
for name in can spindle cone ogive; do
  nice -n 19 python -m checks.ring_cut "$name" || exit
done >results/ring_repeat.jsonl
python -m checks.ring_cut_report --repeat
~~~
