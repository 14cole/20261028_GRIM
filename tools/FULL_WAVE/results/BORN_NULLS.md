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

## Tilted ellipsoids by surface currents

Use the [static triaxial solution](ELLIPSOIDS.md) at k₀a = 2e−8. Keep the geometry rotations and the fixed 168-look receive cut. The surface records include the installed diagnostic. Verify every stored selection count and the affected sample of greatest amplitude. The last number of each case is minimum panels.

Linux x64, AMD EPYC 9V74 80-Core Processor, NumPy 2.3.5, SciPy 1.17.0. One worker on a shared four-core quota. Report the peak MiB of one process per row, wall and CPU seconds for the complete solve.

| case | null | selected | zeros | within 3 dB | caught | missed | worst dB | over 3 dB | ΔF | unknowns | wall s | CPU s | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| surface oblique / slant / 180 | 64 | 64 | 0 | 30 | 34 | 0 | 0.23888/18.849 | 0/34 | 0.02707 | 600 | 57.295 | 9.321 | 94.5 |
| surface magnetic / slant / 180 | 64 | 64 | 0 | 30 | 34 | 0 | 0.23888/18.849 | 0/34 | 0.02707 | 600 | 7.036 | 5.277 | 95.0 |
| surface flat / blade / 180 | 64 | 64 | 0 | 63 | 1 | 0 | 0.35058/16.604 | 0/1 | 0.03952 | 792 | 76.382 | 17.734 | 109.8 |
| surface rod / long / 180 | 64 | 64 | 0 | 1 | 63 | 0 | 0.22172/54.094 | 0/63 | 0.02492 | 672 | 20.395 | 8.888 | 100.6 |
| surface dual / slant / 180 | 74 | 74 | 2 | 28 | 44 | 0 | 0.2406/24.445 | 0/44 | 0.02707 | 600 | 24.669 | 8.073 | 94.4 |
| surface mixed / long / 180 | 28 | 28 | 0 | 28 | 0 | 0 | 0.23575/2.8487 | 0/0 | 0.02492 | 672 | 13.402 | 9.710 | 100.1 |
| surface oblique / slant / 500 | 64 | 64 | 0 | 64 | 0 | 0 | 0.12315/2.0934 | 0/0 | 0.01405 | 1440 | 54.752 | 20.991 | 190.9 |
| surface magnetic / slant / 500 | 64 | 64 | 0 | 64 | 0 | 0 | 0.12315/2.0941 | 0/0 | 0.01405 | 1440 | 108.633 | 23.927 | 190.6 |
| surface flat / blade / 500 | 64 | 64 | 0 | 64 | 0 | 0 | 0.14986/0.7247 | 0/0 | 0.01706 | 1680 | 106.669 | 40.131 | 231.4 |
| surface rod / long / 500 | 64 | 64 | 0 | 3 | 61 | 0 | 0.13191/51.687 | 0/61 | 0.0149 | 1512 | 144.110 | 30.550 | 201.5 |
| surface dual / slant / 500 | 74 | 74 | 2 | 52 | 20 | 0 | 0.12412/22.954 | 0/20 | 0.01404 | 1440 | 87.945 | 26.302 | 190.9 |
| surface mixed / long / 500 | 28 | 28 | 0 | 28 | 0 | 0 | 0.1391/2.5776 | 0/0 | 0.0149 | 1512 | 70.291 | 25.069 | 201.5 |

| law | εᵣ | μᵣ |
|---|---:|---:|
| oblique | (1.0001-1e-05j) | 1.0 |
| magnetic | 1.0 | (1.0001-1e-05j) |
| flat | (1.003-0.0005j) | 1.0 |
| rod | (1.00002-1e-05j) | 1.0 |
| dual | (1.0001-1e-05j) | (1.0001-1e-05j) |
| mixed | (1.002-0.0001j) | (1.0003-6e-05j) |

## Tilted ellipsoids by volume currents

Use the [static triaxial solution](ELLIPSOIDS.md) at k₀a = 2e−8. Keep the geometry rotations and the fixed 168-look receive cut. Apply the polarization check offline to the independent volume run. The volume solver has no transparent auxiliary solve. The last number of each case is the explicit grid size.

Linux x64, AMD EPYC 9V74 80-Core Processor, NumPy 2.3.5, SciPy 1.17.0. One worker on a shared four-core quota. Report the peak MiB of one process per row, wall and CPU seconds for the complete solve.

| case | null | selected | zeros | within 3 dB | caught | missed | worst dB | over 3 dB | ΔF | unknowns | wall s | CPU s | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| volume oblique / slant / 16 | 64 | 64 | 0 | 64 | 0 | 0 | 0.075126/0.47511 | 0/0 | 0.008606 | 5574 | 0.383 | 0.308 | 76.8 |
| volume magnetic / slant / 16 | 64 | 64 | 0 | 64 | 0 | 0 | 0.075126/0.47511 | 0/0 | 0.008606 | 11148 | 1.383 | 0.509 | 82.8 |
| volume flat / blade / 16 | 64 | 64 | 0 | 63 | 1 | 0 | 0.078054/9.5774 | 0/1 | 0.008654 | 2820 | 0.659 | 0.331 | 76.2 |
| volume rod / long / 16 | 64 | 64 | 0 | 63 | 1 | 0 | 0.075104/3.5315 | 0/1 | 0.008606 | 2028 | 1.578 | 0.304 | 74.8 |
| volume dual / slant / 16 | 74 | 72 | 0 | 72 | 0 | 0 | 0.075174/1.4209 | 0/0 | 0.008606 | 11148 | 0.211 | 0.203 | 82.6 |
| volume mixed / long / 16 | 28 | 28 | 0 | 28 | 0 | 0 | 0.090448/0.90548 | 0/0 | 0.00861 | 4056 | 0.281 | 0.230 | 76.8 |
| volume oblique / slant / 32 | 64 | 64 | 0 | 64 | 0 | 0 | 0.075101/0.26148 | 0/0 | 0.008606 | 38790 | 0.994 | 0.795 | 119.8 |
| volume magnetic / slant / 32 | 64 | 64 | 0 | 64 | 0 | 0 | 0.075101/0.26148 | 0/0 | 0.008606 | 77580 | 7.246 | 3.202 | 133.5 |
| volume flat / blade / 32 | 64 | 64 | 0 | 63 | 1 | 0 | 0.076513/6.6081 | 0/1 | 0.008627 | 17244 | 8.473 | 1.874 | 104.7 |
| volume rod / long / 32 | 64 | 64 | 0 | 64 | 0 | 0 | 0.07509/2.7554 | 0/0 | 0.008606 | 12912 | 1.466 | 0.810 | 92.8 |
| volume dual / slant / 32 | 74 | 72 | 0 | 72 | 0 | 0 | 0.075125/0.66064 | 0/0 | 0.008606 | 77580 | 3.618 | 2.890 | 133.8 |
| volume mixed / long / 32 | 28 | 28 | 0 | 28 | 0 | 0 | 0.082626/0.55981 | 0/0 | 0.008608 | 25824 | 3.272 | 1.257 | 112.1 |

## Repeat from the tool directory

The sphere check requires the stored radial coefficients and projected fields.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/gradient_control
git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control
export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"
for i in {0..11}; do
  nice -n 19 python -P -m checks.weak_ellipsoid surface "$i" || exit
done >results/weak_surface.jsonl
for i in {0..11}; do
  nice -n 19 python -P -m checks.weak_ellipsoid volume "$i" || exit
done >results/weak_volume.jsonl
unset PYTHONPATH
python -m checks.born_report --surface --volume
```
