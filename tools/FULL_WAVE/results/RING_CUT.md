# End-to-end test of the smooth PEC correction

The public `ring_extrapolate` run returns a corrected complex field or the direct fine field with an alert. Check its two input grids and its output against [the independent circular solutions](FAMILY_ANGLE.md) at 80 panels per wavelength for the weak 2 GHz can and spindle examples.

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One low-priority worker per process with concurrent jobs. Wall and process CPU seconds cover both grids, error checks and extrapolation. Memory is peak process RSS. Flags count point and additional nearby-direction warnings on the pair. Alerts count all frequency-level alerts.

| Shape | GHz | Currents | Wall s | CPU s | MiB | Scale | Applied | Flags | Alerts |
|:---|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| can | 2 | 19008 + 40176 | 55.506 | 40.704 | 441.8 | 1.18182 | True | 27 | 2 |
| spindle | 2 | 41040 + 95904 | 181.701 | 110.191 | 1164.2 | 0.760057 | True | 18 | 5 |

Through counts samples within 40 dB of the peak of the circular control. Weak includes every other nonzero reference. Give the cross-polar leakage at exact symmetry zeros in meters. Quiet counts errors over 3 dB in either group at directions with no local warning for that channel, even if the overall frequency raised an alert. None of the alerts give an error bound. [All discrepancies above 1 dB](ring_cut_misses.csv) and [fields with diagnostics](ring_cut.jsonl) include the azimuths and weaker returns.

| Shape | Field | Through | ≤1 | >3 | Worst dB | Weak | >3 | Worst weak dB | Quiet | Leakage m | Max ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| can | standard | 2150 | 2148 | 0 | 1.0831 | 366 | 4 | 11.595 | 0 | 3.29426e-05 | 0.0037109 |
| can | fine | 2150 | 2150 | 0 | 0.53819 | 366 | 4 | 4.3206 | 0 | 1.22086e-05 | 0.0017356 |
| can | output | 2150 | 2150 | 0 | 0.15329 | 366 | 0 | 1.2529 | 0 | 1.54814e-05 | 0.00062649 |
| spindle | standard | 1815 | 1809 | 0 | 2.1324 | 701 | 13 | 14.054 | 2 | 2.00724e-05 | 0.011005 |
| spindle | fine | 1815 | 1815 | 0 | 0.63779 | 701 | 4 | 3.7207 | 0 | 5.38023e-06 | 0.003479 |
| spindle | output | 1815 | 1815 | 0 | 0.49998 | 701 | 0 | 2.5749 | 0 | 1.06462e-05 | 0.002253 |

## Rerun with the motion advisory

These four solves preceded the new geometry alert. Replay them under the same conditions, including the tip examples, and require exact equality of every stored real and imaginary component on both grids and after correction. The error of each new field relative to the original run is zero. The advisory can still change the frequency warnings.

| Body | GHz | Wall s | CPU s | MiB | Alerts before | After | Added |
|:---|---:|---:|---:|---:|---:|---:|:---|
| can | 2 | 71.697 | 28.599 | 442.4 | 2 | 3 | Geometry sensitivity at 33 samples near larger returns. Check HH at az 10, el 30 degrees and inspect fullwave.review --motion |
| spindle | 2 | 112.515 | 83.713 | 1160.4 | 5 | 6 | Geometry sensitivity at 6 samples near larger returns. Check HV at az -71, el 10 degrees and inspect fullwave.review --motion |
| cone | 2.4 | 46.261 | 41.091 | 558.7 | 1 | 2 | Geometry sensitivity at 1 sample near larger returns. Check VV at az 0, el -12 degrees and inspect fullwave.review --motion |
| ogive | 2.4 | 88.024 | 54.216 | 660.4 | 0 | 0 | — |

## Reproduce

Use [the same fixture and GHOST commands](FAMILY_ANGLE.md). The first four rows of ring_cut predate the motion advisory. A fresh run of the full loop already contains the added alerts.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for name in can spindle cone ogive short tall twin pocket flared truncated; do
  nice -n 19 python -m checks.ring_cut "$name" || exit
done >results/ring_cut.jsonl
for name in can spindle cone ogive; do
  nice -n 19 python -m checks.ring_cut "$name" || exit
done >results/ring_repeat.jsonl
python -m checks.ring_cut_report --pilot --repeat
~~~
