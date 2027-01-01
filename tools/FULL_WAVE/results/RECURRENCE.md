# Stress tests of volume recurrences

Linux x64, AMD EPYC 9V74 80-Core Processor. One native and one BLAS worker, fresh processes at low priority with competing tasks on a four-core quota. Interpret CPU time as well as wall time. Peak RSS includes the interpreter and the exact solution. The profile uses two incident columns, 168 receive directions and four channels. All media are homogeneous inside a faceted sphere. The exact pattern uses the smooth spherical interface. See [the volume solver study](KRYLOV.md) for operator and preconditioner details.

The first three cases bring electric and magnetic polarizations close to cancellation in the bilinear form. Discretization of the curved interface can lift a degeneracy. A successful solve here cannot exclude breakdown on a different grid. The small contrast case is close to vacuum. The higher contrasts test restarts and the largest grids test storage.

| Case | Grid | k₀a | εᵣ | μᵣ | Transmitter az/el in degrees |
|:---|---:|---:|---:|---:|---:|
| dual | 14 | 1.58 | 1.8 | 1.8 | 0/0 |
| close | 14 | 1.58 | 1.8 | 1.799999999 | 0/0 |
| oblique | 14 | 1.58 | 1.8 | 1.8 | 23/17 |
| small | 14 | 1.58 | 1.000002 | 1.0 | 23/17 |
| contrast | 18 | 2.3 | 5.9 | 1.05 | 23/17 |
| large | 40 | 2.73 | 3.75 | 1.0 | 23/17 |
| paired | 40 | 2.21 | (4.5-0.16j) | (1.12-0.035j) | 23/17 |

## Results

Products count the matrix actions in the iteration. Recompute the Euclidean residual of the original polarization system before accepting the field. ΔF is the peak absolute difference from GMRES divided by the GMRES peak. The next columns give the worst dB errors against the series through the −40 dB floor and below it, with zero if no finite weak values are present. Count errors over 3 dB on each side of the floor. Treat magnitudes at most 10⁻¹² of the series peak as nulls and report leakage there in meters.

| Case | Method | Unknowns | Wall s | CPU s | MiB | Products | Residual | ΔF | Worst dB | Weak dB | Above 3 dB | Null m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dual | gmres | 11,040 | 1.732 | 1.385 | 83.8 | 26 | 8.28e-08 | 0 | 0.37475 | 0.58352 | 0/0 | 7.03e-06 |
| dual | cocg | 11,040 | 2.959 | 2.353 | 82.0 | 28 | 7.523e-08 | 1.016e-08 | 0.37475 | 0.58353 | 0/0 | 7.03e-06 |
| dual | cocr | 11,040 | 1.255 | 0.985 | 81.6 | 28 | 8.636e-08 | 1.356e-08 | 0.37475 | 0.58353 | 0/0 | 7.03e-06 |
| dual | compact | 11,040 | 1.222 | 0.931 | 81.2 | 28 | 8.636e-08 | 1.356e-08 | 0.37475 | 0.58353 | 0/0 | 7.03e-06 |
| close | gmres | 11,040 | 1.323 | 1.056 | 84.0 | 26 | 8.28e-08 | 0 | 0.37475 | 123.58 | 0/2 | 8.62e-08 |
| close | cocg | 11,040 | 1.277 | 1.030 | 81.7 | 28 | 7.523e-08 | 1.017e-08 | 0.37475 | 123.58 | 0/2 | 8.66e-08 |
| close | cocr | 11,040 | 1.398 | 1.108 | 81.5 | 28 | 8.636e-08 | 1.357e-08 | 0.37475 | 123.58 | 0/2 | 8.66e-08 |
| close | compact | 11,040 | 1.534 | 1.240 | 81.6 | 28 | 8.636e-08 | 1.357e-08 | 0.37475 | 123.58 | 0/2 | 8.66e-08 |
| oblique | gmres | 11,040 | 0.845 | 0.652 | 84.3 | 26 | 1.005e-07 | 0 | 0.3922 | 0.4029 | 0/0 | 4.01e-05 |
| oblique | cocg | 11,040 | 7.365 | 2.115 | 81.7 | 30 | 1.697e-07 | 1.226e-07 | 0.3922 | 0.4029 | 0/0 | 4.01e-05 |
| oblique | cocr | 11,040 | 0.977 | 0.761 | 81.3 | 30 | 1.885e-07 | 1.508e-07 | 0.3922 | 0.40289 | 0/0 | 4.01e-05 |
| oblique | compact | 11,040 | 1.059 | 0.862 | 81.4 | 30 | 1.885e-07 | 1.508e-07 | 0.3922 | 0.40289 | 0/0 | 4.01e-05 |
| small | gmres | 5,520 | 2.036 | 0.803 | 80.9 | 6 | 3.393e-13 | 0 | 0.11085 | 0.43669 | 0/0 | 3.94e-16 |
| small | cocg | 5,520 | 1.064 | 0.861 | 80.6 | 4 | 5.329e-13 | 2.084e-13 | 0.11085 | 0.43669 | 0/0 | 3.94e-16 |
| small | cocr | 5,520 | 1.107 | 0.864 | 80.7 | 4 | 5.329e-13 | 2.084e-13 | 0.11085 | 0.43669 | 0/0 | 3.94e-16 |
| small | compact | 5,520 | 0.965 | 0.731 | 80.9 | 4 | 5.329e-13 | 2.084e-13 | 0.11085 | 0.43669 | 0/0 | 3.94e-16 |
| contrast | gmres | 22,608 | 32.816 | 19.968 | 98.4 | 608 | 1.966e-07 | 0 | 23.811 | 0 | 417/0 | 0.0325 |
| contrast | cocg | 22,608 | 10.167 | 7.584 | 91.7 | 226 | 1.375e-07 | 8.938e-07 | 23.811 | 0 | 417/0 | 0.0325 |
| contrast | cocr | 22,608 | 10.256 | 6.978 | 91.7 | 208 | 1.715e-07 | 9.346e-07 | 23.811 | 0 | 417/0 | 0.0325 |
| contrast | compact | 22,608 | 18.772 | 12.350 | 91.9 | 208 | 1.72e-07 | 9.344e-07 | 23.811 | 0 | 417/0 | 0.0325 |
| large | gmres | 111,672 | 57.705 | 30.547 | 215.1 | 143 | 1.871e-07 | 0 | 7.0687 | 11.336 | 16/8 | 0.0018 |
| large | cocg | 111,672 | 83.368 | 23.749 | 188.9 | 121 | 7.739e-08 | 2.498e-07 | 7.0688 | 11.336 | 16/8 | 0.0018 |
| large | cocr | 111,672 | 98.687 | 24.997 | 189.5 | 120 | 1.045e-07 | 2.499e-07 | 7.0688 | 11.336 | 16/8 | 0.0018 |
| large | compact | 111,672 | 65.650 | 29.807 | 189.3 | 120 | 1.045e-07 | 2.499e-07 | 7.0688 | 11.336 | 16/8 | 0.0018 |
| paired | gmres | 223,344 | 82.810 | 62.322 | 365.3 | 120 | 1.388e-07 | 0 | 1.1843 | 0 | 0/0 | 0.000487 |
| paired | cocg | 223,344 | 108.787 | 49.626 | 271.3 | 108 | 1.772e-07 | 9.083e-08 | 1.1843 | 0 | 0/0 | 0.000487 |
| paired | cocr | 223,344 | 114.774 | 43.961 | 273.0 | 104 | 1.836e-07 | 1.337e-07 | 1.1843 | 0 | 0/0 | 0.000487 |
| paired | compact | 223,344 | 109.724 | 48.891 | 273.5 | 104 | 1.836e-07 | 1.337e-07 | 1.1843 | 0 | 0/0 | 0.000487 |

## Comparison

Take totals over successful cases. Compute CPU and RSS ratios against GMRES separately in each case, then take the median. The dB change excludes series nulls.

| Method | Runs | Products | CPU ratio | RSS ratio | Max ΔF | Max change dB |
|:---|---:|---:|---:|---:|---:|---:|
| gmres | 7 | 955 | 1.000 | 1.000 | 0 | 0 |
| cocg | 7 | 545 | 0.976 | 0.969 | 8.938e-07 | 0.0003571 |
| cocr | 7 | 522 | 0.818 | 0.965 | 9.346e-07 | 0.0003545 |
| compact | 7 | 522 | 0.911 | 0.966 | 9.344e-07 | 0.0003545 |

## Compact setting

The compact solver uses the production breakdown checks and the same independent residual test. The backup uses restarted GMRES with a basis of twelve. Counts below are per incident column. Planning covers all cells before the solver locates the material. Peak memory covers the occupied grid, spectral workspace and preparation.

| Case | Accepted COCR | GMRES fallbacks | GMRES plan MiB | Compact plan MiB | Measured RSS saving MiB |
|:---|---:|---:|---:|---:|---:|
| dual | 2 | 0 | 131.7 | 128.0 | 2.6 |
| close | 2 | 0 | 131.7 | 128.0 | 2.4 |
| oblique | 2 | 0 | 131.7 | 128.0 | 2.9 |
| small | 2 | 0 | 131.7 | 128.0 | 0.0 |
| contrast | 2 | 0 | 151.3 | 143.3 | 6.4 |
| large | 2 | 0 | 526.4 | 438.5 | 25.8 |
| paired | 2 | 0 | 526.4 | 438.5 | 91.8 |

## Repeat from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.krylov_profile dual 14 gmres || exit
  nice -n 19 python -m checks.krylov_profile dual 14 cocg || exit
  nice -n 19 python -m checks.krylov_profile dual 14 cocr || exit
  nice -n 19 python -m checks.krylov_profile close 14 cocg || exit
  nice -n 19 python -m checks.krylov_profile close 14 cocr || exit
  nice -n 19 python -m checks.krylov_profile close 14 gmres || exit
  nice -n 19 python -m checks.krylov_profile oblique 14 cocr || exit
  nice -n 19 python -m checks.krylov_profile oblique 14 gmres || exit
  nice -n 19 python -m checks.krylov_profile oblique 14 cocg || exit
  nice -n 19 python -m checks.krylov_profile small 14 gmres || exit
  nice -n 19 python -m checks.krylov_profile small 14 cocg || exit
  nice -n 19 python -m checks.krylov_profile small 14 cocr || exit
  nice -n 19 python -m checks.krylov_profile contrast 18 cocg || exit
  nice -n 19 python -m checks.krylov_profile contrast 18 cocr || exit
  nice -n 19 python -m checks.krylov_profile contrast 18 gmres || exit
  nice -n 19 python -m checks.krylov_profile large 40 cocr || exit
  nice -n 19 python -m checks.krylov_profile large 40 gmres || exit
  nice -n 19 python -m checks.krylov_profile large 40 cocg || exit
  nice -n 19 python -m checks.krylov_profile paired 40 gmres || exit
  nice -n 19 python -m checks.krylov_profile paired 40 cocg || exit
  nice -n 19 python -m checks.krylov_profile paired 40 cocr || exit
) >results/krylov_stress.jsonl
(
  nice -n 19 python -m checks.krylov_profile dual 14 compact || exit
  nice -n 19 python -m checks.krylov_profile close 14 compact || exit
  nice -n 19 python -m checks.krylov_profile oblique 14 compact || exit
  nice -n 19 python -m checks.krylov_profile small 14 compact || exit
  nice -n 19 python -m checks.krylov_profile contrast 18 compact || exit
  nice -n 19 python -m checks.krylov_profile large 40 compact || exit
  nice -n 19 python -m checks.krylov_profile paired 40 compact || exit
) >results/krylov_compact.jsonl
python -m checks.krylov_stress_report --release
~~~
