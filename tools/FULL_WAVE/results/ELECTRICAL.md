# Volume resolution in internal wavelengths

Use the same translated sphere triangulation for all jobs. The spheres have exact complex fields from the [radial series](TENSORS.md) for the smooth shape. Use three materials from the [cell testing trials](PULSE.md) and add an absorbing medium and a medium with both electric and magnetic contrast. Represent isotropic permittivities as diagonal tensors to force the volume method. Resolve the shape and material response together.

| Medium | k₀a | εᵣ | μᵣ | Index magnitude |
|:---|---:|:---|:---|---:|
| electric | 2.73 | 2.25 | 1.0 | 1.5 |
| magnetic | 2.73 | 2.25 | 1.18 | 1.6294 |
| dense | 2.73 | 3.75 | 1.0 | 1.9365 |
| loss | 2.21 | (4.5-0.16j) | (1.12-0.035j) | 2.2463 |
| mixed | 2.42 | 1.76 | 1.61 | 1.6833 |
| lossy_pair | 1.82 | (3.1-0.21j) | (1.31-0.1j) | 2.0204 |
| low_loss | 2.06 | 4.15 | 1.02 | 2.0574 |
| magnetic_high | 2.37 | 1.06 | 2.9 | 1.7533 |
| higher | 1.55 | (5.47-0.011j) | 1.0 | 2.3388 |
| faint | 2.91 | 1.18 | 1.07 | 1.1237 |

Release uses automatic settings, the packaged single-octant FFT and the target chosen on the first five media. The last five materials were reserved for this comparison.

Incident azimuth and elevation 23° and 17°, 24 receive azimuths by 7 elevations and all four channels. The maximum series change between orders 18 and 28 was 0 m. Report the actual resolution of the coarser grid in cells per internal wavelength. Zero for the request means a minimum of 16 cells across the diameter and 12 per external wavelength. The other trials increase the count if needed to meet the internal request as well. Multiply by 1.6 and round up for the second grid. Extrapolate linearly in cell width subject to the public correction check.

Linux x64 on AMD EPYC 9V74 80-Core Processor. Four-core quota shared with other CPU jobs. One worker, one BLAS thread. Wall and CPU seconds cover both direct solves and the extrapolation, with checks for lossless energy or passivity. Peak RSS includes interpreter and series evaluation. The fixed-count trials use the full-spectrum convolution at 1d99f87. Historical memory forecasts in raw diagnostics may differ from the measured full operator storage. Use the measured peak RSS here.

## Per-run costs and field errors

Within 1 dB and worst use reference amplitudes down to 40 dB below peak. Weak includes smaller finite returns. Count errors over 3 dB in each group. Exclude theoretical zeros below 1e−12 of peak and show the largest absolute leakage there. The last column includes all complex samples, normalized to the series peak.

| Medium | Request | Actual | Grids | Wall s | CPU s | MiB | Within 1 dB % | Worst dB | >3 | Weak dB | >3 weak | Null m | ΔF |
|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 0 | 12.27 | 16 → 26 | 18.71 | 6.64 | 134.4 | 100.000 | 0.52985 | 0 | 0.55676 | 0 | 0.0002527 | 0.01444 |
| magnetic | 0 | 11.30 | 16 → 26 | 30.83 | 10.98 | 168.4 | 99.518 | 1.1011 | 0 | 1.3431 | 0 | 0.0003017 | 0.0199 |
| dense | 0 | 9.51 | 16 → 26 | 45.39 | 15.25 | 134.3 | 86.164 | 4.8509 | 4 | 11.079 | 5 | 0.002366 | 0.03706 |
| loss | 0 | 10.13 | 16 → 26 | 73.18 | 20.14 | 170.7 | 99.068 | 1.9161 | 0 | 0 | 0 | 0.0007909 | 0.04374 |
| mixed | 0 | 12.34 | 16 → 26 | 35.17 | 11.55 | 167.1 | 100.000 | 0.43981 | 0 | 0.73032 | 0 | 8.028e-05 | 0.01879 |
| electric | 12 | 12.27 | 16 → 26 | 19.39 | 8.01 | 134.3 | 100.000 | 0.52985 | 0 | 0.55676 | 0 | 0.0002527 | 0.01444 |
| magnetic | 12 | 12.01 | 17 → 28 | 103.23 | 13.71 | 179.5 | 99.839 | 1.0352 | 0 | 1.2017 | 0 | 0.0002575 | 0.0172 |
| dense | 12 | 12.48 | 21 → 34 | 72.67 | 28.64 | 191.1 | 95.912 | 2.8328 | 0 | 8.9772 | 5 | 0.001349 | 0.02415 |
| loss | 12 | 12.02 | 19 → 31 | 87.78 | 37.07 | 230.2 | 99.534 | 1.3902 | 0 | 0 | 0 | 0.0006151 | 0.03028 |
| mixed | 12 | 12.34 | 16 → 26 | 38.14 | 9.12 | 167.5 | 100.000 | 0.43981 | 0 | 0.73032 | 0 | 8.028e-05 | 0.01879 |
| electric | 16 | 16.11 | 21 → 34 | 87.31 | 15.80 | 182.1 | 100.000 | 0.30616 | 0 | 0.36207 | 0 | 0.0001551 | 0.007886 |
| magnetic | 16 | 16.24 | 23 → 37 | 97.88 | 29.59 | 346.5 | 100.000 | 0.49522 | 0 | 0.62412 | 0 | 0.0001571 | 0.008957 |
| dense | 16 | 16.04 | 27 → 44 | 119.05 | 61.75 | 314.2 | 98.899 | 1.6466 | 0 | 6.5011 | 3 | 0.0007646 | 0.01432 |
| loss | 16 | 16.45 | 26 → 42 | 130.66 | 88.19 | 480.2 | 100.000 | 0.69054 | 0 | 0 | 0 | 0.0003517 | 0.01499 |
| mixed | 16 | 16.20 | 21 → 34 | 31.48 | 20.24 | 257.0 | 100.000 | 0.24732 | 0 | 0.37926 | 0 | 4.235e-05 | 0.01011 |
| electric | 20 | 20.71 | 27 → 44 | 18.91 | 16.63 | 294.7 | 100.000 | 0.1416 | 0 | 0.17593 | 0 | 9.421e-05 | 0.003946 |
| magnetic | 20 | 20.48 | 29 → 47 | 62.62 | 51.07 | 612.4 | 100.000 | 0.31592 | 0 | 0.37517 | 0 | 9.691e-05 | 0.005049 |
| dense | 20 | 20.20 | 34 → 55 | 88.37 | 81.12 | 574.5 | 99.843 | 1.0007 | 0 | 4.4574 | 3 | 0.0004794 | 0.007956 |
| loss | 20 | 20.25 | 32 → 52 | 113.15 | 107.32 | 823.6 | 100.000 | 0.44849 | 0 | 0 | 0 | 0.0002595 | 0.008952 |
| mixed | 20 | 20.05 | 26 → 42 | 33.03 | 25.00 | 433.3 | 100.000 | 0.15674 | 0 | 0.48241 | 0 | 3.17e-05 | 0.005767 |
| dense | 24 | 24.36 | 41 → 66 | 155.78 | 137.69 | 900.5 | 100.000 | 0.61651 | 0 | 2.9919 | 0 | 0.0003564 | 0.004394 |
| magnetic | 24 | 24.01 | 34 → 55 | 104.32 | 80.39 | 905.1 | 100.000 | 0.18356 | 0 | 0.23781 | 0 | 7.356e-05 | 0.003263 |
| electric | 24 | 24.55 | 32 → 52 | 31.71 | 31.49 | 472.6 | 100.000 | 0.090697 | 0 | 0.099096 | 0 | 6.757e-05 | 0.002232 |
| mixed | 24 | 24.68 | 32 → 52 | 49.93 | 49.24 | 737.0 | 100.000 | 0.090806 | 0 | 0.17782 | 0 | 1.773e-05 | 0.002949 |
| loss | 24 | 24.05 | 38 → 61 | 254.26 | 213.72 | 1205.3 | 100.000 | 0.28492 | 0 | 0 | 0 | 0.0001869 | 0.005782 |
| electric | release | 24.55 | 32 → 52 | 32.13 | 30.48 | 380.2 | 100.000 | 0.090697 | 0 | 0.099096 | 0 | 6.757e-05 | 0.002232 |
| magnetic | release | 24.01 | 34 → 55 | 64.60 | 63.89 | 745.7 | 100.000 | 0.18356 | 0 | 0.23781 | 0 | 7.356e-05 | 0.003263 |
| dense | release | 24.36 | 41 → 66 | 158.59 | 149.09 | 717.5 | 100.000 | 0.61651 | 0 | 2.9919 | 0 | 0.0003564 | 0.004394 |
| loss | release | 24.05 | 38 → 61 | 335.46 | 239.77 | 993.0 | 100.000 | 0.28492 | 0 | 0 | 0 | 0.0001869 | 0.005782 |
| mixed | release | 24.68 | 32 → 52 | 85.78 | 63.17 | 598.7 | 100.000 | 0.090806 | 0 | 0.17782 | 0 | 1.773e-05 | 0.002949 |
| lossy_pair | release | 24.78 | 29 → 47 | 147.88 | 58.88 | 508.2 | 100.000 | 0.2608 | 0 | 0.026405 | 0 | 3.708e-05 | 0.002543 |
| low_loss | release | 24.46 | 33 → 53 | 227.11 | 111.59 | 706.6 | 100.000 | 0.90193 | 0 | 0 | 0 | 0.0002372 | 0.008084 |
| magnetic_high | release | 24.19 | 32 → 52 | 238.19 | 88.50 | 671.3 | 100.000 | 0.24931 | 0 | 2.2008 | 0 | 0.0001124 | 0.003876 |
| higher | release | 24.27 | 28 → 45 | 61.70 | 46.89 | 289.8 | 100.000 | 0.083718 | 0 | 0 | 0 | 4.411e-05 | 0.005068 |
| faint | release | 24.02 | 25 → 40 | 71.33 | 19.04 | 291.4 | 100.000 | 0.11832 | 0 | 0.17901 | 0 | 2.514e-06 | 0.001732 |

## Direct fields, extrapolation and the local warning

Each pair is maximum absolute error in dB through the floor and in the weaker group. Use zero when there are no finite weak returns. Count samples where direct complex change divided by the stronger direct amplitude exceeds the equivalent of 1 dB in band or 3 dB below it, including nulls. There are 672 samples per run. Quiet counts finite errors over 3 dB in the returned field that did not trigger that per-sample condition. The residual is for the finer direct solve. See [all finite errors over 1 dB](electrical_misses.csv).

| Medium | Request | Coarse | Fine | Returned | Flags | Quiet | Quiet weak | Residual |
|:---|---:|:---|:---|:---|---:|---:|---:|---:|
| electric | 0 | 2.874 / 2.526 | 1.405 / 1.322 | 0.5299 / 0.5568 | 35 | 0 | 0 | 1.36e-07 |
| magnetic | 0 | 4.295 / 2.699 | 1.854 / 1.198 | 1.101 / 1.343 | 60 | 0 | 0 | 9.58e-08 |
| dense | 0 | 26.4 / 18.92 | 17.11 / 14.7 | 4.851 / 11.08 | 397 | 0 | 0 | 1.94e-07 |
| loss | 0 | 3.983 / 0 | 1.91 / 0 | 1.916 / 0 | 134 | 0 | 0 | 1.8e-07 |
| mixed | 0 | 0.6804 / 1.949 | 0.3388 / 1.033 | 0.4398 / 0.7303 | 25 | 0 | 0 | 1.85e-07 |
| electric | 12 | 2.874 / 2.526 | 1.405 / 1.322 | 0.5299 / 0.5568 | 35 | 0 | 0 | 1.36e-07 |
| magnetic | 12 | 3.845 / 2.389 | 1.665 / 1.07 | 1.035 / 1.202 | 53 | 0 | 0 | 9.69e-08 |
| dense | 12 | 18.28 / 16.4 | 9.061 / 12.58 | 2.833 / 8.977 | 254 | 0 | 0 | 1.91e-07 |
| loss | 12 | 2.711 / 0 | 1.552 / 0 | 1.39 / 0 | 57 | 0 | 0 | 1.63e-07 |
| mixed | 12 | 0.6804 / 1.949 | 0.3388 / 1.033 | 0.4398 / 0.7303 | 25 | 0 | 0 | 1.85e-07 |
| electric | 16 | 1.912 / 1.768 | 0.9964 / 0.9411 | 0.3062 / 0.3621 | 28 | 0 | 0 | 1.37e-07 |
| magnetic | 16 | 2.251 / 1.482 | 1.108 / 0.7248 | 0.4952 / 0.6241 | 32 | 0 | 0 | 9.61e-08 |
| dense | 16 | 14.86 / 14.41 | 6.09 / 10.66 | 1.647 / 6.501 | 127 | 0 | 0 | 1.96e-07 |
| loss | 16 | 1.91 / 0 | 1.126 / 0 | 0.6905 / 0 | 33 | 0 | 0 | 1.42e-07 |
| mixed | 16 | 0.458 / 1.403 | 0.2406 / 0.8986 | 0.2473 / 0.3793 | 23 | 0 | 0 | 1.71e-07 |
| electric | 20 | 1.336 / 1.262 | 0.7349 / 0.6958 | 0.1416 / 0.1759 | 28 | 0 | 0 | 1.65e-07 |
| magnetic | 20 | 1.574 / 0.9976 | 0.81 / 0.5408 | 0.3159 / 0.3752 | 28 | 0 | 0 | 9.62e-08 |
| dense | 20 | 9.061 / 12.58 | 4.522 / 9.165 | 1.001 / 4.457 | 90 | 0 | 0 | 1.72e-07 |
| loss | 20 | 1.535 / 0 | 0.9083 / 0 | 0.4485 / 0 | 30 | 0 | 0 | 1.54e-07 |
| mixed | 20 | 0.3388 / 1.033 | 0.1899 / 0.7991 | 0.1567 / 0.4824 | 20 | 0 | 0 | 1.63e-07 |
| dense | 24 | 6.797 / 11.17 | 3.645 / 8.07 | 0.6165 / 2.992 | 75 | 0 | 0 | 1.95e-07 |
| magnetic | 24 | 1.248 / 0.803 | 0.6731 / 0.4516 | 0.1836 / 0.2378 | 28 | 0 | 0 | 9.61e-08 |
| electric | 24 | 1.073 / 1.021 | 0.617 / 0.5828 | 0.0907 / 0.0991 | 28 | 0 | 0 | 1.54e-07 |
| mixed | 24 | 0.2588 / 0.994 | 0.1518 / 0.6463 | 0.09081 / 0.1778 | 24 | 0 | 0 | 1.53e-07 |
| loss | 24 | 1.247 / 0 | 0.7723 / 0 | 0.2849 / 0 | 28 | 0 | 0 | 1.6e-07 |
| electric | release | 1.073 / 1.021 | 0.617 / 0.5828 | 0.0907 / 0.0991 | 28 | 0 | 0 | 1.54e-07 |
| magnetic | release | 1.248 / 0.803 | 0.6731 / 0.4516 | 0.1836 / 0.2378 | 28 | 0 | 0 | 9.61e-08 |
| dense | release | 6.797 / 11.17 | 3.645 / 8.07 | 0.6165 / 2.992 | 75 | 0 | 0 | 1.95e-07 |
| loss | release | 1.247 / 0 | 0.7723 / 0 | 0.2849 / 0 | 28 | 0 | 0 | 1.6e-07 |
| mixed | release | 0.2588 / 0.994 | 0.1518 / 0.6463 | 0.09081 / 0.1778 | 24 | 0 | 0 | 1.53e-07 |
| lossy_pair | release | 0.4928 / 0.1511 | 0.3196 / 0.1049 | 0.2608 / 0.02641 | 28 | 0 | 0 | 1.68e-07 |
| low_loss | release | 5.032 / 0 | 2.515 / 0 | 0.9019 / 0 | 46 | 0 | 0 | 1.96e-07 |
| magnetic_high | release | 1.882 / 7.923 | 1.133 / 2.804 | 0.2493 / 2.201 | 36 | 0 | 0 | 1.02e-07 |
| higher | release | 0.3778 / 0 | 0.2353 / 0 | 0.08372 / 0 | 28 | 0 | 0 | 1.97e-07 |
| faint | release | 0.2382 / 0.6093 | 0.1563 / 0.3994 | 0.1183 / 0.179 | 27 | 0 | 0 | 2.93e-08 |

## Reproduce from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for ppw in 0 12 16 20; do
  for name in electric magnetic dense loss mixed; do
    nice -n 19 python -m checks.electrical_cells "$name" "$ppw" || exit
  done
done >results/electrical_cells.jsonl
for name in dense magnetic electric mixed loss; do
  nice -n 19 python -m checks.electrical_cells "$name" 24 || exit
done >results/electrical_finer.jsonl
for name in electric magnetic dense loss mixed lossy_pair low_loss magnetic_high higher faint; do
  nice -n 19 python -m checks.electrical_cells "$name" --release || exit
done >results/electrical_release.jsonl
python -m checks.electrical_report --release
~~~
