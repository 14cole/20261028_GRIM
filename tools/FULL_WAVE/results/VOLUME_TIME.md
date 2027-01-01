# Volume time forecast

Linux x64, AMD EPYC 9V74 80-Core Processor. The [electrical resolution study](ELECTRICAL.md) used one native worker and one BLAS worker on a shared four-core quota. Use process CPU time as a proxy for wall time with a dedicated core. A competing load can make actual wall time much longer. Peak RSS includes the interpreter and the sphere control. Each problem solves two incident polarizations on each of two grids, checks radiated power and returns all four channels at 168 directions.

Estimate the excess center-to-edge optical phase η = π D (n − 1)/λ₀, with D the longest side of the box and n the predicted material index magnitude, floored at one. For these spheres η = k₀a (n − 1). Compute least squares against the larger of the two fine-grid iteration counts. Give each of the original 25 jobs the same weight. They use five constant media. With the intercept and quadratic coefficient rounded separately, retain the previous allowance of 20 steps as a lower limit and use the maximum of 300 steps in a single attempt as an upper limit.

Fit 2.1677 + 8.073 η². Round and take ceil(2 + 8 η²) before clipping. The per-product FFT timing, geometry allowance and power estimates are unchanged. This empirical estimate describes the primary attempt. Retries, sharp resonances, hidden material contrast, an elongated model or an interface occupying only a small part of the box can change it substantially. Unknown properties are omitted at planning time.

## Error of the forecast

Factor is the larger of estimate/measurement and measurement/estimate. Ratios below one are optimistic. Compare both the historical and revised estimates with process CPU time and actual elapsed time.

| Group | Estimate | Time | Median factor | Worst factor | Ratio range | Factor over two |
|:---|:---|:---|---:|---:|---:|---:|
| Calibration | old | cpu | 1.58 | 3.73 | 0.268–1.28 | 8/25 |
| Calibration | old | wall | 3.64 | 12.4 | 0.0807–1.12 | 19/25 |
| Calibration | new | cpu | 1.28 | 1.65 | 0.608–1.28 | 0/25 |
| Calibration | new | wall | 3.13 | 10.9 | 0.0917–1.12 | 14/25 |
| Automatic, same media | old | cpu | 1.37 | 3.44 | 0.291–1.14 | 2/5 |
| Automatic, same media | old | wall | 1.86 | 4.81 | 0.208–1.08 | 2/5 |
| Automatic, same media | new | cpu | 1.15 | 1.39 | 0.722–1.14 | 0/5 |
| Automatic, same media | new | wall | 1.22 | 1.94 | 0.516–1.08 | 0/5 |
| Automatic, other media | old | cpu | 1.92 | 2.51 | 0.398–1.17 | 2/5 |
| Automatic, other media | old | wall | 4.54 | 5.16 | 0.194–0.311 | 5/5 |
| Automatic, other media | new | cpu | 1.46 | 1.73 | 0.578–1.17 | 0/5 |
| Automatic, other media | new | wall | 3.21 | 4.1 | 0.244–0.44 | 5/5 |
| High contrast, COCR | old | cpu | 4.54 | 4.54 | 0.22–0.22 | 1/1 |
| High contrast, COCR | old | wall | 7.81 | 7.81 | 0.128–0.128 | 1/1 |
| High contrast, COCR | new | cpu | 1.26 | 1.26 | 0.793–0.793 | 0/1 |
| High contrast, COCR | new | wall | 2.17 | 2.17 | 0.461–0.461 | 1/1 |

## Individual runs

Grid is the diameter count in the finer grid. Show maxima of inner iterations on the coarse and fine grids, then the predicted steps per column. Times in seconds, both grids together. Field errors are the largest dB departures from smooth-sphere truth through −40 dB and at weaker finite samples, with zero when there are none.

| Name | Request | Grid | η | Steps | Predicted | Old s | New s | CPU s | Wall s | MiB | Worst dB | Weak dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| electric | 0 | 26 | 1.365 | 22/22 | 20 | 5.98 | 5.98 | 6.64 | 18.71 | 134.4 | 0.52985 | 0.55676 |
| magnetic | 0 | 26 | 1.718 | 24/25 | 26 | 7.60 | 8.67 | 10.98 | 30.83 | 168.4 | 1.1011 | 1.3431 |
| dense | 0 | 26 | 2.557 | 60/64 | 55 | 5.98 | 9.33 | 15.25 | 45.39 | 134.3 | 4.8509 | 11.079 |
| loss | 0 | 26 | 2.754 | 56/57 | 63 | 7.06 | 14.67 | 20.14 | 73.18 | 170.7 | 1.9161 | 0 |
| mixed | 0 | 26 | 1.654 | 18/18 | 24 | 7.32 | 8.03 | 11.55 | 35.17 | 167.1 | 0.43981 | 0.73032 |
| electric | 12 | 26 | 1.365 | 22/22 | 20 | 5.98 | 5.98 | 8.01 | 19.39 | 134.3 | 0.52985 | 0.55676 |
| magnetic | 12 | 28 | 1.718 | 24/25 | 26 | 8.33 | 9.47 | 13.71 | 103.23 | 179.5 | 1.0352 | 1.2017 |
| dense | 12 | 34 | 2.557 | 65/64 | 55 | 11.03 | 18.74 | 28.64 | 72.67 | 191.1 | 2.8328 | 8.9772 |
| loss | 12 | 31 | 2.754 | 57/58 | 63 | 10.58 | 23.48 | 37.07 | 87.78 | 230.2 | 1.3902 | 0 |
| mixed | 12 | 26 | 1.654 | 18/18 | 24 | 7.32 | 8.03 | 9.12 | 38.14 | 167.5 | 0.43981 | 0.73032 |
| electric | 16 | 34 | 1.365 | 22/22 | 20 | 11.03 | 11.03 | 15.80 | 87.31 | 182.1 | 0.30616 | 0.36207 |
| magnetic | 16 | 37 | 1.718 | 25/25 | 26 | 18.14 | 21.19 | 29.59 | 97.88 | 346.5 | 0.49522 | 0.62412 |
| dense | 16 | 44 | 2.557 | 64/63 | 55 | 21.27 | 37.52 | 61.75 | 119.05 | 314.2 | 1.6466 | 6.5011 |
| loss | 16 | 42 | 2.754 | 57/58 | 63 | 23.64 | 56.34 | 88.19 | 130.66 | 480.2 | 0.69054 | 0 |
| mixed | 16 | 34 | 1.654 | 19/18 | 24 | 14.14 | 15.77 | 20.24 | 31.48 | 257.0 | 0.24732 | 0.37926 |
| electric | 20 | 44 | 1.365 | 22/21 | 20 | 21.27 | 21.27 | 16.63 | 18.91 | 294.7 | 0.1416 | 0.17593 |
| magnetic | 20 | 47 | 1.718 | 25/25 | 26 | 37.16 | 44.04 | 51.07 | 62.62 | 612.4 | 0.31592 | 0.37517 |
| dense | 20 | 55 | 2.557 | 64/63 | 55 | 40.99 | 74.96 | 81.12 | 88.37 | 574.5 | 1.0007 | 4.4574 |
| loss | 20 | 52 | 2.754 | 58/58 | 63 | 44.10 | 108.44 | 107.32 | 113.15 | 823.6 | 0.44849 | 0 |
| mixed | 20 | 42 | 1.654 | 18/18 | 24 | 24.74 | 27.79 | 25.00 | 33.03 | 433.3 | 0.15674 | 0.48241 |
| dense | 24 | 66 | 2.557 | 64/62 | 55 | 70.02 | 129.71 | 137.69 | 155.78 | 900.5 | 0.61651 | 2.9919 |
| magnetic | 24 | 55 | 1.718 | 25/25 | 26 | 57.49 | 68.27 | 80.39 | 104.32 | 905.1 | 0.18356 | 0.23781 |
| electric | 24 | 52 | 1.365 | 21/22 | 20 | 34.68 | 34.68 | 31.49 | 31.71 | 472.6 | 0.090697 | 0.099096 |
| mixed | 24 | 52 | 1.654 | 18/18 | 24 | 46.18 | 52.16 | 49.24 | 49.93 | 737.0 | 0.090806 | 0.17782 |
| loss | 24 | 61 | 2.754 | 58/58 | 63 | 69.80 | 173.02 | 213.72 | 254.26 | 1205.3 | 0.28492 | 0 |
| electric | release | 52 | 1.365 | 21/22 | 20 | 34.68 | 34.68 | 30.48 | 32.13 | 380.2 | 0.090697 | 0.099096 |
| magnetic | release | 55 | 1.718 | 25/25 | 26 | 57.49 | 68.27 | 63.89 | 64.60 | 745.7 | 0.18356 | 0.23781 |
| dense | release | 66 | 2.557 | 64/62 | 55 | 70.02 | 129.71 | 149.09 | 158.59 | 717.5 | 0.61651 | 2.9919 |
| loss | release | 61 | 2.754 | 58/58 | 63 | 69.80 | 173.02 | 239.77 | 335.46 | 993.0 | 0.28492 | 0 |
| mixed | release | 52 | 1.654 | 18/18 | 24 | 46.18 | 52.16 | 63.17 | 85.78 | 598.7 | 0.090806 | 0.17782 |
| lossy_pair | release | 47 | 1.857 | 25/25 | 30 | 32.54 | 44.02 | 58.88 | 147.88 | 508.2 | 0.2608 | 0.026405 |
| low_loss | release | 53 | 2.178 | 42/43 | 40 | 45.68 | 76.39 | 111.59 | 227.11 | 706.6 | 0.90193 | 0 |
| magnetic_high | release | 52 | 1.785 | 28/28 | 28 | 46.18 | 58.15 | 88.50 | 238.19 | 671.3 | 0.24931 | 2.2008 |
| higher | release | 45 | 2.075 | 39/39 | 37 | 18.65 | 27.12 | 46.89 | 61.70 | 289.8 | 0.083718 | 0 |
| faint | release | 40 | 0.360 | 8/8 | 20 | 22.22 | 22.22 | 19.04 | 71.33 | 291.4 | 0.11832 | 0.17901 |
| contrast | compact | 71 | 3.425 | 106/101 | 96 | 121.60 | 437.70 | 551.80 | 949.61 | 1081.7 | 8.8754 | 0 |

## Repeat from tools/FULL_WAVE

Use the archived single-worker timings. New timings vary with host load and library versions. The calibration uses iteration counts, which can also change with the discretization and linear algebra.

~~~bash
python -m checks.iteration_budget --contrast --release
~~~
