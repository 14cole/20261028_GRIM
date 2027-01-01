# Automatic weak bistatic scattering

For small electrical sizes and one weak constant scalar medium in air, automatic bistatic jobs can use [volume polarization](MEAN_FIELDS.md) with a surface integral for the mean static response. The corrected transmission surface solve remains accessible with `air_reference=true`. This test includes that override for a sphere with otherwise automatic settings. See [explicit surface grids](BORN_NULLS.md) for the other controls.

The [weak sphere](DUAL_ORBITS.md) has k₀a = 0.02. The same radial series evaluated at 2e−8 gives the static row. Both are compared on the three-times-subdivided icosahedron. Six [tilted bodies](BORN_NULLS.md) use the analytic static response of the smooth ellipsoid. This comparison includes faceting error. The final group uses an independent finite-frequency reference on the same polyhedral geometry.

## Unseen prisms

Use the [displacement integral](WEAK_BOXES.md) and its absolute Neumann remainder with material increment 1e-06 (1−0.2j). D here is the diagonal. Compare quadrature orders 18 and 26. Show the maximum change in dB over all nonzero samples. The allowance in the solver table bounds the omitted terms in exact arithmetic and excludes roundoff and quadrature errors. These three cases were chosen after installing the selection rule.

| prism | widths, m | rotation x, y, z in degrees | property | kD | reference change, dB |
|---|---|---|---|---:|---:|
| wafer | (0.165, 0.104, 0.039) | (29.0, -51.0, 40.0) | eps | 0.31 | 1.6394e-14 |
| pin | (0.174, 0.051, 0.056) | (-20.0, 31.0, 73.0) | mu | 0.45 | 7.7146e-13 |
| block | (0.151, 0.128, 0.102) | (-38.0, 17.0, -61.0) | eps | 0.47 | 1.3308e-13 |

## All polarizations

Linux x64, AMD EPYC 9V74 80-Core Processor, NumPy 2.3.5, SciPy 1.17.0. One native and BLAS worker sharing a four-core quota with a higher-priority task. Fresh process per row. Time from the solve request to the returned field includes passive power checks. Peak process RSS includes Python. Unknowns refer to the last grid. Standard and fine use two grids. The survey grid is single and carries a warning.

Score all four channels at each of 168 receive directions. Separate the samples down through −40 dB and the weaker returns. Report the percentage within 1 dB in the first group. Track the largest absolute computed field in meters at numerical zeros (reference at most 1e−12 of peak), excluded from the dB columns. ΔF uses every sample and the reference peak. The allowance column gives the worst dB difference after expanding the interval by the series remainder. Count alerts on the returned grid. See [individual samples](weak_dispatch.csv) for first-order cancellations above the numerical floor in the result, reference zeros and discrepancies above 1 dB. The JSON lines retain the complete fields.

| case | mode | unknowns | wall s | CPU s | MiB | main % in 1 dB | max dB main/weak | >3 dB main/weak | leak m | ΔF | with allowance dB | alerts |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sphere | standard | 32016 | 2.2858 | 2.0044 | 113.1 | 100.00 | 0.075073/0.21395 | 0/0 | 8.656e-21 | 0.008606 | – | 0 |
| static | standard | 32016 | 3.5159 | 2.8600 | 112.8 | 100.00 | 0.075076/– | 0/0 | 9.748e-37 | 0.008606 | – | 0 |
| oblique | standard | 21576 | 5.6361 | 4.0221 | 99.9 | 100.00 | 0.075076/0.079317 | 0/0 | 0 | 0.008606 | – | 0 |
| magnetic | standard | 43152 | 4.2431 | 3.1783 | 125.0 | 100.00 | 0.075076/0.079317 | 0/0 | 0 | 0.008606 | – | 0 |
| flat | standard | 65394 | 15.9099 | 11.1948 | 231.6 | 100.00 | 0.075077/0.075076 | 0/0 | 0 | 0.008606 | – | 0 |
| rod | standard | 27720 | 6.8904 | 2.4006 | 120.0 | 100.00 | 0.075076/0.15514 | 0/0 | 0 | 0.008606 | – | 0 |
| dual | standard | 43152 | 5.0726 | 3.5061 | 125.1 | 100.00 | 0.075076/0.079317 | 0/0 | 1.1e-37 | 0.008606 | – | 0 |
| mixed | standard | 55440 | 6.6170 | 4.2284 | 163.2 | 100.00 | 0.075086/0.084308 | 0/0 | 0 | 0.008606 | – | 0 |
| wafer | standard | 46818 | 7.1572 | 4.0339 | 175.6 | 100.00 | 0.00011948/0.00050047 | 0/0 | 0 | 1.364e-05 | 0.00061891 | 0 |
| pin | standard | 88896 | 8.0958 | 4.9081 | 238.5 | 100.00 | 0.00023428/0.011625 | 0/0 | 0 | 2.681e-05 | 0.026224 | 0 |
| block | standard | 30018 | 1.7652 | 1.4768 | 124.6 | 100.00 | 0.00061454/0.067468 | 0/0 | 0 | 7.011e-05 | 0.071038 | 0 |
| sphere | survey | 2160 | 1.0355 | 0.9711 | 74.6 | 100.00 | 0.075102/0.60177 | 0/0 | 2.155e-20 | 0.008608 | – | 1 |
| static | survey | 2160 | 0.6322 | 0.5163 | 74.5 | 100.00 | 0.075076/– | 0/0 | 3.536e-37 | 0.008606 | – | 1 |
| oblique | survey | 1590 | 1.8819 | 1.5347 | 73.9 | 100.00 | 0.075076/0.079322 | 0/0 | 0 | 0.008606 | – | 1 |
| magnetic | survey | 3180 | 1.5494 | 1.3310 | 74.8 | 100.00 | 0.075076/0.079322 | 0/0 | 0 | 0.008606 | – | 1 |
| flat | survey | 2820 | 1.9138 | 1.5181 | 76.4 | 100.00 | 0.075077/0.075372 | 0/0 | 0 | 0.008606 | – | 1 |
| rod | survey | 1221 | 1.1308 | 0.9150 | 75.0 | 100.00 | 0.075076/0.15519 | 0/0 | 0 | 0.008606 | – | 1 |
| dual | survey | 3180 | 1.6624 | 1.3171 | 74.7 | 100.00 | 0.075076/0.079322 | 0/0 | 5.966e-38 | 0.008606 | – | 1 |
| mixed | survey | 2442 | 1.1187 | 1.0049 | 75.0 | 100.00 | 0.07509/0.084943 | 0/0 | 0 | 0.008606 | – | 1 |
| wafer | survey | 2154 | 0.4126 | 0.3113 | 74.1 | 100.00 | 0.00077329/0.0042056 | 0/0 | 0 | 8.829e-05 | 0.0042618 | 1 |
| pin | survey | 3852 | 0.3921 | 0.3250 | 76.7 | 100.00 | 0.0015395/0.21847 | 0/0 | 0 | 0.0001761 | 0.23307 | 1 |
| block | survey | 1563 | 0.1880 | 0.1509 | 72.4 | 100.00 | 0.0036868/0.30648 | 0/0 | 0 | 0.0004205 | 0.30913 | 1 |
| sphere | fine | 103029 | 9.6420 | 7.6217 | 160.4 | 100.00 | 0.075074/0.16179 | 0/0 | 3.177e-21 | 0.008606 | – | 0 |
| static | fine | 103029 | 8.8869 | 6.8880 | 160.1 | 100.00 | 0.075076/– | 0/0 | 2.479e-36 | 0.008606 | – | 0 |
| oblique | fine | 68220 | 8.7073 | 6.4664 | 137.4 | 100.00 | 0.075076/0.07932 | 0/0 | 0 | 0.008606 | – | 0 |
| magnetic | fine | 136440 | 9.4176 | 7.4415 | 210.0 | 100.00 | 0.075076/0.07932 | 0/0 | 0 | 0.008606 | – | 0 |
| flat | fine | 198240 | 31.0986 | 24.3075 | 451.8 | 100.00 | 0.075077/0.075118 | 0/0 | 0 | 0.008606 | – | 0 |
| rod | fine | 79482 | 12.9528 | 9.3262 | 175.2 | 100.00 | 0.075076/0.15334 | 0/0 | 0 | 0.008606 | – | 0 |
| dual | fine | 136440 | 13.3206 | 6.3213 | 209.7 | 100.00 | 0.075076/0.07932 | 0/0 | 6.613e-38 | 0.008606 | – | 0 |
| mixed | fine | 158964 | 18.8809 | 14.7114 | 298.8 | 100.00 | 0.075087/0.084093 | 0/0 | 0 | 0.008606 | – | 0 |
| wafer | fine | 146796 | 19.9730 | 15.8929 | 404.0 | 100.00 | 5.3587e-05/0.00022008 | 0/0 | 0 | 6.119e-06 | 0.00046255 | 0 |
| pin | fine | 260964 | 23.2561 | 18.5121 | 530.6 | 100.00 | 0.00011037/0.0073548 | 0/0 | 0 | 1.263e-05 | 0.021954 | 0 |
| block | fine | 99672 | 11.6654 | 9.3396 | 248.4 | 100.00 | 0.0002652/0.027911 | 0/0 | 0 | 3.026e-05 | 0.030561 | 0 |
| sphere | surface | 5712 | 16.8518 | 13.1562 | 226.6 | 100.00 | 0.073349/34.21 | 0/36 | 2.749e-17 | 0.008409 | – | 2 |

## Repeat from the tool directory

Keep the high-precision coefficients in `results/radial_precision.jsonl`.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
for q in standard survey fine; do
  for i in {0..10}; do
    nice -n 19 python -m checks.weak_dispatch "$i" "$q" || exit
  done
done
nice -n 19 python -m checks.weak_dispatch 0 surface || exit
) >results/weak_dispatch.jsonl
nice -n 19 python -m checks.weak_dispatch_report
```
