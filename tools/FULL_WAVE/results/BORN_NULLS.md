# First-order bistatic polarization nulls

Check a geometry-independent necessary precaution for very low contrast. For each scalar medium evaluate the coefficient multiplying its [spatial Fourier integral](../METHOD.md#a-transparent-reference). If the magnitude is below 1e−12 times the sum of electric and magnetic contrast magnitudes for every medium, count one first-order null. Select it for a warning if the computed field exceeds 1e−12 of the calculated peak. The contribution can come from real multiple scattering, mesh asymmetry or roundoff. The code keeps the field. It cannot certify how much of this amplitude is physical.

Selected samples split into three groups. Zeros lie below 1e−12 of the independent peak. Other selected samples are within 3 dB or caught misses above 3 dB. Missed counts all other errors above 3 dB in the cut. Separate main and weaker finite returns at 40 dB below reference peak. Give the maximum absolute complex error divided by peak (ΔF). [Per-channel list](born_nulls.csv) includes every selection and every finite error over 1 dB. Empty dB values mark reference zeros.

## Previously measured bistatic spheres

Apply the new warning offline to the weak-contrast [installed rotation checks](DUAL_ORBITS.md). Each case gives k₀a and minimum surface panels. Use the higher precision radial series.

| case | null | selected | zeros | within 3 dB | caught | missed | worst dB | over 3 dB | ΔF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sphere 0.02 / 180 | 64 | 64 | 28 | 0 | 36 | 0 | 0.31046/64.954 | 0/36 | 0.03511 |
| sphere 2e-08 / 180 | 64 | 64 | 64 | 0 | 0 | 0 | 0.31045/– | 0/0 | 0.03511 |
| sphere 0.02 / 500 | 64 | 64 | 28 | 0 | 36 | 0 | 0.094092/61.308 | 0/36 | 0.01077 |

## Repeat from the tool directory

The sphere check requires the stored radial coefficients and projected fields.

```bash
python -m checks.born_report
```
