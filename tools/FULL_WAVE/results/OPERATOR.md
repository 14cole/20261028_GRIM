# Dense sweeps with reused operators and factors

Linux x64 on AMD EPYC 9V74 80-Core Processor, 4 native and BLAS workers per case. Each case runs in a new process. Brief low-priority geometry and tip checks and report generation shared the host during parts of the sweep. Time covers geometry preparation inside `solve`, remeshing, assembly, factors, field synthesis and runtime checks. MiB is process peak resident memory through scoring. The same mesh at the band’s upper end, the same survey quadrature and the same angular settings apply across methods. The frequency order can differ. No result here measures operator reuse on a changing mesh.

Varying is a translated PEC box with one displaced corner. Bistatic is the rotated cuboid illuminated from a fixed direction. Film uses two of its facets as a resistive sheet in a bistatic cut. Wide is a PEC sphere and wall has a scalar surface impedance. See the [model builder](../checks/spectrum.py) and [material data](../checks/band_models.py).

## Strategies

* **Fresh** builds a complete matrix and a new LU at every frequency.
* **Matrix** stores six directly assembled operators near Chebyshev extrema. Interpolate fZ and divide by f. Independently reintegrate up to 18 complete rows per sector at every prediction. Reassemble if any row’s relative norm error exceeds 2e−7. Also apply these rows to every solved basis column. Scale the observed defect by the square root of the sector to sample size ratio and the reciprocal norm of the right-hand side. Rebuild when it exceeds 1e−6.
* **Nearby** retains the last LU of each sector. Iterate x ← x + LU⁻¹(b − Zx) up to six times with an early stop on slow convergence. Require a full relative residual below 5e−9 or build another LU.
* **Combined** applies nearby to the matrix method.
* **Fields** uses the public field schedule with tolerance 2e−4. Independent frequencies and a lower-order interpolation check must pass.
* **Joint** uses the field schedule and the eleven initial operators for matrix interpolation on later direct frequencies. It still integrates the sampled rows, but these field checks share an approximation with training. This is a limitation of joint.

## Same-mesh fields

Compare every polarization and angle to fresh. Through means within 40 dB of the largest reference amplitude per frequency. Weak excludes numerical zeros below 10⁻¹² times peak, for which the table gives maximum test magnitude in meters. ΔF includes phase. The [exception list](operator_misses.csv) includes all discrepancies above 1 dB outside numerical zeros. Speed divides fresh time by measured time, regardless of error.

| Model | Method | Currents | Frequencies solved | s | MiB | Speed | Through | ≤1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | Leak m | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| varying | fresh | 627 | 37/37 | 25.387 | 96.4 | 1.00× | 53,267 | 100.00% | 0 | 0 | 13 | 0 | 0 | 0 | 0 |
| varying | matrix | 627 | 37/37 | 10.436 | 132.4 | 2.43× | 53,267 | 100.00% | 0 | 3.34e-07 | 13 | 0 | 9.965e-07 | 0 | 9.472e-10 |
| varying | nearby | 627 | 37/37 | 25.652 | 97.8 | 0.99× | 53,267 | 100.00% | 0 | 1.074e-06 | 13 | 0 | 9.947e-07 | 0 | 3.328e-09 |
| varying | combined | 627 | 37/37 | 17.130 | 135.3 | 1.48× | 53,267 | 100.00% | 0 | 7.134e-07 | 13 | 0 | 1.817e-06 | 0 | 3.422e-09 |
| varying | fields | 627 | 19/37 | 10.205 | 96.4 | 2.49× | 53,267 | 100.00% | 0 | 6.363e-09 | 13 | 0 | 2.511e-08 | 0 | 7.081e-11 |
| varying | joint | 627 | 19/37 | 8.472 | 162.5 | 3.00× | 53,267 | 100.00% | 0 | 6.363e-09 | 13 | 0 | 2.511e-08 | 0 | 7.081e-11 |
| bistatic | fresh | 1,704 | 37/37 | 13.067 | 85.2 | 1.00× | 53,235 | 100.00% | 0 | 0 | 45 | 0 | 0 | 0 | 0 |
| bistatic | matrix | 1,704 | 37/37 | 10.244 | 116.7 | 1.28× | 53,235 | 100.00% | 0 | 7.043e-07 | 45 | 0 | 1.663e-06 | 0 | 1.596e-09 |
| bistatic | nearby | 1,704 | 37/37 | 9.637 | 91.3 | 1.36× | 53,235 | 100.00% | 0 | 1.403e-06 | 45 | 0 | 2.447e-06 | 0 | 3.61e-09 |
| bistatic | combined | 1,704 | 37/37 | 10.263 | 122.5 | 1.27× | 53,235 | 100.00% | 0 | 1.582e-06 | 45 | 0 | 3.872e-06 | 0 | 3.526e-09 |
| bistatic | fields | 1,704 | 19/37 | 4.979 | 85.5 | 2.62× | 53,235 | 100.00% | 0 | 1.138e-08 | 45 | 0 | 1.774e-08 | 0 | 1.925e-11 |
| bistatic | joint | 1,704 | 19/37 | 5.416 | 144.5 | 2.41× | 53,235 | 100.00% | 0 | 1.138e-08 | 45 | 0 | 1.774e-08 | 0 | 1.925e-11 |
| film | fresh | 876 | 37/37 | 7.758 | 78.0 | 1.00× | 53,267 | 100.00% | 0 | 0 | 13 | 0 | 0 | 0 | 0 |
| film | matrix | 876 | 37/37 | 6.528 | 94.9 | 1.19× | 53,267 | 100.00% | 0 | 6.346e-10 | 13 | 0 | 5.96e-11 | 0 | 6.913e-12 |
| film | nearby | 876 | 37/37 | 5.932 | 81.0 | 1.31× | 53,267 | 100.00% | 0 | 2.707e-07 | 13 | 0 | 4.106e-07 | 0 | 4.455e-09 |
| film | combined | 876 | 37/37 | 6.427 | 97.6 | 1.21× | 53,267 | 100.00% | 0 | 2.761e-07 | 13 | 0 | 5.319e-07 | 0 | 4.709e-09 |
| film | fields | 876 | 19/37 | 3.693 | 78.0 | 2.10× | 53,267 | 100.00% | 0 | 3.124e-13 | 13 | 0 | 2.478e-13 | 0 | 4.009e-14 |
| film | joint | 876 | 19/37 | 3.485 | 109.4 | 2.23× | 53,267 | 100.00% | 0 | 3.124e-13 | 13 | 0 | 2.478e-13 | 0 | 4.009e-14 |
| wide | fresh | 672 | 37/37 | 11.083 | 74.5 | 1.00× | 26,640 | 100.00% | 0 | 0 | 26,344 | 0 | 0 | 3.35e-18 | 0 |
| wide | matrix | 672 | 37/37 | 13.466 | 79.9 | 0.82× | 26,640 | 100.00% | 0 | 3.725e-06 | 26,344 | 0 | 0.003893 | 3.35e-18 | 7.537e-07 |
| wide | nearby | 672 | 37/37 | 31.911 | 76.2 | 0.35× | 26,640 | 100.00% | 0 | 7.092e-08 | 26,344 | 0 | 6.809e-05 | 3.35e-18 | 8.658e-09 |
| wide | combined | 672 | 37/37 | 38.517 | 81.2 | 0.29× | 26,640 | 100.00% | 0 | 3.748e-06 | 26,344 | 0 | 0.003842 | 3.35e-18 | 7.542e-07 |
| wide | fields | 672 | 37/37 | 12.742 | 75.4 | 0.87× | 26,640 | 100.00% | 0 | 0 | 26,344 | 0 | 0 | 3.35e-18 | 0 |
| wide | joint | 672 | 37/37 | 11.822 | 84.2 | 0.94× | 26,640 | 100.00% | 0 | 4.204e-13 | 26,344 | 0 | 7.438e-10 | 3.35e-18 | 5.928e-14 |
| wall | fresh | 552 | 37/37 | 13.002 | 74.3 | 1.00× | 26,640 | 100.00% | 0 | 0 | 26,344 | 0 | 0 | 2.19e-18 | 0 |
| wall | matrix | 552 | 37/37 | 12.204 | 77.4 | 1.07× | 26,640 | 100.00% | 0 | 5.093e-10 | 26,344 | 0 | 5.244e-10 | 2.19e-18 | 6.304e-11 |
| wall | nearby | 552 | 37/37 | 33.137 | 74.3 | 0.39× | 26,640 | 100.00% | 0 | 3.551e-08 | 26,344 | 0 | 5.403e-06 | 2.19e-18 | 5.157e-09 |
| wall | combined | 552 | 37/37 | 33.412 | 78.6 | 0.39× | 26,640 | 100.00% | 0 | 3.59e-08 | 26,344 | 0 | 1.307e-06 | 2.19e-18 | 4.458e-09 |
| wall | fields | 552 | 19/37 | 4.952 | 74.9 | 2.63× | 26,640 | 100.00% | 0 | 3.664e-14 | 26,344 | 0 | 1.516e-11 | 2.45e-18 | 5.042e-15 |
| wall | joint | 552 | 19/37 | 4.526 | 80.3 | 2.87× | 26,640 | 100.00% | 0 | 3.664e-14 | 26,344 | 0 | 1.516e-11 | 2.45e-18 | 5.042e-15 |

## At comparable accuracy

Require no change over 0.1 dB outside numerical zeros, including weak samples, and maximum complex change over peak at most 1e−4, both against fresh.

| Model | GHz | Looks | Pass | Fastest | s | Lowest RSS | MiB |
|:---|:---|---:|---:|:---|---:|:---|---:|
| varying | 0.87–0.93 | 360 | 6 | joint | 8.472 | fields | 96.4 |
| bistatic | 0.56–0.62 | 360 | 6 | fields | 4.979 | fresh | 85.2 |
| film | 0.6–0.64 | 360 | 6 | joint | 3.485 | fields | 78.0 |
| wide | 1.21–1.43 | 360 | 6 | fresh | 11.083 | fresh | 74.5 |
| wall | 0.6–0.64 | 360 | 6 | joint | 4.526 | nearby | 74.3 |

## Against the sphere series

This comparison includes discretization error. The two cross channels should vanish. A good algebraic check does not bound this physical error.

| Model | Method | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | Cross m | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| wide | fresh | 26,640 | 100.00% | 0 | 0.13889 | 0 | 0 | 0 | 8.36e-05 | 0.03985 |
| wide | matrix | 26,640 | 100.00% | 0 | 0.13888 | 0 | 0 | 0 | 8.36e-05 | 0.03985 |
| wide | nearby | 26,640 | 100.00% | 0 | 0.13889 | 0 | 0 | 0 | 8.36e-05 | 0.03985 |
| wide | combined | 26,640 | 100.00% | 0 | 0.13888 | 0 | 0 | 0 | 8.36e-05 | 0.03985 |
| wide | fields | 26,640 | 100.00% | 0 | 0.13889 | 0 | 0 | 0 | 8.36e-05 | 0.03985 |
| wide | joint | 26,640 | 100.00% | 0 | 0.13889 | 0 | 0 | 0 | 8.36e-05 | 0.03985 |
| wall | fresh | 26,640 | 100.00% | 0 | 0.39288 | 0 | 0 | 0 | 0.000328 | 0.04751 |
| wall | matrix | 26,640 | 100.00% | 0 | 0.39288 | 0 | 0 | 0 | 0.000328 | 0.04751 |
| wall | nearby | 26,640 | 100.00% | 0 | 0.39288 | 0 | 0 | 0 | 0.000328 | 0.04751 |
| wall | combined | 26,640 | 100.00% | 0 | 0.39288 | 0 | 0 | 0 | 0.000328 | 0.04751 |
| wall | fields | 26,640 | 100.00% | 0 | 0.39288 | 0 | 0 | 0 | 0.000328 | 0.04751 |
| wall | joint | 26,640 | 100.00% | 0 | 0.39288 | 0 | 0 | 0 | 0.000328 | 0.04751 |

## Work and rejections

Storage is the extra operator and anchor allocation, in decimal MB. Rows counts distinct physical rows reintegrated, summed over all predictions. Row and defect peaks include rejections. LU applications counts correction steps. Accept and rebuild count attempts, one per incident basis and sector, excluding the initial LU.

| Model | Method | MB | Predicted | Rows | Row rejects | Defect rejects | Row peak | Defect peak | LU applications | Accept | Rebuild |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| varying | matrix | 37.74 | 31 | 558 | 0 | 0 | 1.46e-10 | 1.69e-09 | 0 | 0 | 0 |
| varying | nearby | 6.29 | 0 | 0 | 0 | 0 | 0 | 0 | 203 | 26 | 10 |
| varying | combined | 44.03 | 31 | 558 | 0 | 0 | 1.46e-10 | 5.35e-09 | 194 | 22 | 14 |
| varying | joint | 69.19 | 8 | 144 | 0 | 0 | 4.86e-13 | 1.64e-13 | 0 | 0 | 0 |
| bistatic | matrix | 34.91 | 31 | 3382 | 0 | 0 | 5.02e-11 | 1.9e-09 | 0 | 0 | 0 |
| bistatic | nearby | 5.82 | 0 | 0 | 0 | 0 | 0 | 0 | 1548 | 259 | 29 |
| bistatic | combined | 40.73 | 31 | 3382 | 0 | 0 | 5.02e-11 | 6.24e-09 | 1536 | 232 | 56 |
| bistatic | joint | 64.00 | 8 | 875 | 0 | 0 | 4.03e-15 | 9.93e-15 | 0 | 0 | 0 |
| film | matrix | 18.45 | 31 | 1989 | 0 | 0 | 2.17e-13 | 1.08e-11 | 0 | 0 | 0 |
| film | nearby | 3.07 | 0 | 0 | 0 | 0 | 0 | 0 | 764 | 138 | 6 |
| film | combined | 21.52 | 31 | 1989 | 0 | 0 | 2.17e-13 | 5.41e-09 | 771 | 130 | 14 |
| film | joint | 33.82 | 8 | 504 | 0 | 0 | 2.05e-15 | 8.85e-15 | 0 | 0 | 0 |
| wide | matrix | 5.46 | 31 | 2356 | 0 | 9 | 1.26e-07 | 1.81e-06 | 0 | 0 | 0 |
| wide | nearby | 0.91 | 0 | 0 | 0 | 0 | 0 | 0 | 1583 | 143 | 145 |
| wide | combined | 6.37 | 31 | 2356 | 0 | 9 | 1.26e-07 | 1.81e-06 | 1450 | 132 | 165 |
| wide | joint | 10.00 | 26 | 1976 | 0 | 0 | 5.28e-13 | 3.68e-13 | 0 | 0 | 0 |
| wall | matrix | 3.66 | 31 | 2147 | 0 | 0 | 8.68e-12 | 5.42e-11 | 0 | 0 | 0 |
| wall | nearby | 0.61 | 0 | 0 | 0 | 0 | 0 | 0 | 1500 | 277 | 11 |
| wall | combined | 4.27 | 31 | 2147 | 0 | 0 | 8.68e-12 | 5.6e-09 | 1523 | 262 | 26 |
| wall | joint | 6.70 | 8 | 560 | 0 | 0 | 9.43e-14 | 5.6e-14 | 0 | 0 | 0 |

## Timers and maximum linear residual

Times in seconds. Reuse includes unsuccessful iterations. Sample checks include reintegrating rows and applying them to computed columns. The residual column checks the matrix actually used for the solve.

| Model | Method | Assembly | Reduction | Combination | Checks | Factor | Solve | Reuse | Residual |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| varying | fresh | 18.415 | 0.000 | 0.000 | 0.000 | 2.137 | 0.461 | 0.000 | 8.55e-15 |
| varying | matrix | 2.259 | 0.000 | 1.072 | 2.380 | 0.837 | 0.265 | 0.000 | 9.03e-15 |
| varying | nearby | 16.341 | 0.000 | 0.000 | 0.000 | 0.892 | 0.167 | 5.527 | 4.74e-09 |
| varying | combined | 2.816 | 0.000 | 0.797 | 2.609 | 1.201 | 0.286 | 6.557 | 4.74e-09 |
| varying | fields | 8.093 | 0.000 | 0.000 | 0.000 | 0.365 | 0.136 | 0.000 | 8.55e-15 |
| varying | joint | 4.565 | 0.000 | 0.549 | 0.706 | 0.326 | 0.166 | 0.000 | 9.27e-15 |
| bistatic | fresh | 5.158 | 0.694 | 0.000 | 0.000 | 1.763 | 0.127 | 0.000 | 8.83e-15 |
| bistatic | matrix | 0.897 | 0.119 | 0.327 | 4.317 | 0.693 | 0.067 | 0.000 | 7.81e-15 |
| bistatic | nearby | 5.112 | 0.504 | 0.000 | 0.000 | 0.314 | 0.007 | 0.751 | 5e-09 |
| bistatic | combined | 0.903 | 0.111 | 0.443 | 4.197 | 0.704 | 0.032 | 0.871 | 4.99e-09 |
| bistatic | fields | 2.238 | 0.253 | 0.000 | 0.000 | 0.213 | 0.024 | 0.000 | 7.53e-15 |
| bistatic | joint | 1.278 | 0.149 | 0.066 | 1.094 | 0.219 | 0.028 | 0.000 | 7.53e-15 |
| film | fresh | 4.143 | 0.264 | 0.000 | 0.000 | 1.110 | 0.066 | 0.000 | 6.19e-15 |
| film | matrix | 0.689 | 0.046 | 0.188 | 2.702 | 0.560 | 0.029 | 0.000 | 5.9e-15 |
| film | nearby | 4.093 | 0.243 | 0.000 | 0.000 | 0.066 | 0.006 | 0.464 | 4.89e-09 |
| film | combined | 0.847 | 0.048 | 0.845 | 2.453 | 0.191 | 0.003 | 0.623 | 4.94e-09 |
| film | fields | 2.387 | 0.157 | 0.000 | 0.000 | 0.317 | 0.016 | 0.000 | 6.19e-15 |
| film | joint | 1.306 | 0.134 | 0.060 | 0.759 | 0.238 | 0.023 | 0.000 | 6.19e-15 |
| wide | fresh | 2.973 | 0.097 | 0.000 | 0.000 | 0.106 | 0.726 | 0.000 | 3e-15 |
| wide | matrix | 1.478 | 0.051 | 1.116 | 3.452 | 0.138 | 1.043 | 0.000 | 3.1e-15 |
| wide | nearby | 2.932 | 0.108 | 0.000 | 0.000 | 0.054 | 0.844 | 21.829 | 4.99e-09 |
| wide | combined | 1.398 | 0.036 | 1.040 | 3.644 | 0.050 | 0.904 | 23.627 | 4.99e-09 |
| wide | fields | 3.121 | 0.112 | 0.000 | 0.000 | 0.154 | 1.271 | 0.000 | 3e-15 |
| wide | joint | 1.014 | 0.023 | 0.890 | 2.835 | 0.104 | 1.013 | 0.000 | 3e-15 |
| wall | fresh | 2.861 | 0.086 | 0.000 | 0.000 | 0.116 | 1.378 | 0.000 | 2.02e-15 |
| wall | matrix | 0.527 | 0.010 | 0.020 | 3.280 | 0.076 | 1.018 | 0.000 | 1.86e-15 |
| wall | nearby | 2.737 | 0.073 | 0.000 | 0.000 | 0.010 | 0.102 | 24.562 | 5e-09 |
| wall | combined | 0.506 | 0.022 | 0.029 | 3.499 | 0.009 | 0.219 | 24.015 | 4.99e-09 |
| wall | fields | 1.534 | 0.090 | 0.000 | 0.000 | 0.037 | 0.475 | 0.000 | 1.74e-15 |
| wall | joint | 0.866 | 0.017 | 0.013 | 0.866 | 0.026 | 0.536 | 0.000 | 1.8e-15 |

## Alerts

* varying — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* film — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* wide — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* wall — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes

## Reproduce in tools/FULL_WAVE

Run fresh first for every model. Generate tables from the retained records by omitting `--collect` from the last command.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.operator_trials varying fresh --minimum 530 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials varying matrix --minimum 530 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials varying nearby --minimum 530 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials varying combined --minimum 530 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials varying fields --minimum 530 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials varying joint --minimum 530 --nodes 11 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials bistatic fresh --minimum 1240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials bistatic matrix --minimum 1240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials bistatic nearby --minimum 1240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials bistatic combined --minimum 1240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials bistatic fields --minimum 1240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials bistatic joint --minimum 1240 --nodes 11 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials film fresh --minimum 800 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials film matrix --minimum 800 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials film nearby --minimum 800 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials film combined --minimum 800 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials film fields --minimum 800 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials film joint --minimum 800 --nodes 11 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wide fresh --minimum 520 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wide matrix --minimum 520 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wide nearby --minimum 520 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wide combined --minimum 520 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wide fields --minimum 520 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wide joint --minimum 520 --nodes 11 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wall fresh --minimum 240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wall matrix --minimum 240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wall nearby --minimum 240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wall combined --minimum 240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wall fields --minimum 240 --nodes 6 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
  python -m checks.operator_trials wall joint --minimum 240 --nodes 11 --count 360 --nfreq 37 --threads 4 --threshold 2e-07 || exit
) >results/operator_tests.jsonl
python -m checks.operator_report --collect
~~~
