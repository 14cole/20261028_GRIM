# Rotation tests on low-frequency material regions

For an icosahedral input, confirm all signed coordinate cycles used here map the complete triangle set to itself. The input has one label and uniform material in each layer. The working panels need not be identical after a rotation. Illuminate at every rotated direction and evaluate the corresponding receive bases using a single pair of surface currents per excitation. Restore the incident and receive phases of the original origin. Average complex amplitudes, including the transparent companion when used.

One is the ordinary solve on the working grid. Three cycles the Cartesian axes without sign changes. Twelve adds even sign changes, and 24 also includes inversion. Each column gives worst dB through 40 dB below peak and then weaker returns. A dash denotes no weaker finite samples. Use the [higher precision series](RADIAL_PRECISION.md) with a 1e−12 amplitude threshold relative to peak. Include every channel at 168 bistatic receive directions. The row labels give material, k₀a, and the custom mesh minimum. [Misses over 1 dB](orbit_misses.csv) include each of these calculations.

Linux x64, AMD EPYC 9V74 80-Core Processor, one BLAS and native worker on a shared four-core quota, NumPy 2.3.5, SciPy 1.17.0. Wall and CPU seconds include all rotations, factorization and solution. RSS is the peak of a fresh process per row. Compare all variants within a row to control for changes of mesh and numerical integration.

| case | currents | 1 | 3 | 12 | 24 | wall s | CPU s | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| weak / 0.02 / 180 | 600 | 0.3105/73.708 | 0.31046/64.954 | 0.31042/64.068 | 0.31042/41.473 | 75.46 | 17.99 | 94.4 |
| weak / 2e-08 / 180 | 600 | 0.3105/– | 0.31045/– | 0.31041/– | 0.31041/– | 124.31 | 19.90 | 94.3 |
| matched / 2e-08 / 180 | 600 | 0.69791/0.85154 | 0.31065/0.31093 | 0.30976/0.30976 | 0.30976/0.30976 | 48.71 | 12.79 | 91.9 |
| magnetic / 2e-08 / 180 | 600 | 0.34881/– | 0.3079/– | 0.30792/– | 0.30792/– | 25.44 | 13.72 | 92.3 |
| strong / 2e-08 / 180 | 600 | 1.4059/0.31657 | 0.31016/0.3114 | 0.30969/0.30969 | 0.30969/0.30969 | 23.95 | 10.53 | 92.4 |
| solid / 2e-08 / 180 | 600 | 0.41238/– | 0.31073/– | 0.31001/– | 0.31001/– | 34.67 | 9.54 | 92.0 |
| shell / 2e-08 / 180 | 432 | 3.6159/4.5147 | 1.3424/1.5857 | 1.3417/1.5856 | 1.3417/1.5856 | 20.28 | 8.73 | 84.9 |
| double / 2e-08 / 180 | 360 | 5.5468/– | 3.7205/– | 3.7203/– | 3.7203/– | 23.80 | 9.24 | 84.8 |
| double / 2e-08 / 650 | 1380 | 2.3844/– | 1.1757/– | 1.1752/– | 1.1752/– | 60.99 | 34.51 | 185.8 |
| shell / 0.2 / 500 | 972 | 0.84134/0.56214 | 0.83862/0.56348 | 0.83838/0.56358 | 0.83842/0.56362 | 42.70 | 22.19 | 132.3 |
| weak / 0.02 / 500 | 1440 | 0.094101/58.2 | 0.094092/61.308 | 0.094076/55.771 | 0.094076/29.353 | 152.83 | 42.70 | 189.5 |

Three frames remove most of the main-return error attributable to axis choice in this study. More frames lower leakage in deep minima but cannot rescue the weak-contrast example at k₀a = 0.02. Even the larger projected space misses main samples for the coarsest double layer. Retain the three-frame test and a warning when the projection changes a return substantially. Verify a new object with finer panels and consider a volume comparison for low contrast.


## Repeat from the tool directory

For the unprojected values in `dual_series.jsonl` use the legacy experiment in `checks.dual_series_report`. The report also needs the saved high precision coefficients.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for i in {0..10}; do
  nice -n 19 python -m checks.dual_orbits "$i" || exit
done >results/dual_orbits.jsonl
python -m checks.dual_orbits_report
```
