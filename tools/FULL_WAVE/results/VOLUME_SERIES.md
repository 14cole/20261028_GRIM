# Repeated work in direct volume frequency sweeps

Keep the grid rule and every sample. Each solve uses six physical frequencies, two transmitted polarizations and all four complex channels. Use the [tensor sphere setup](TENSORS.md) and its independent exterior series. Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, one native and BLAS worker, NumPy 2.3.5, SciPy 1.17.0. Each row is a fresh process at low priority sharing the machine with a larger calculation. Times run from the call to the returned fields. Peak process RSS includes Python. Compare counts of convolution products alongside elapsed and CPU seconds. The second count column divides by the original call count. Shared-host timings can vary substantially between processes.

## Bodies

Use k₀a = [0.56, 0.61, 0.66, 0.71, 0.76, 0.81] with 168 receivers at a fixed transmitter. The monostatic test uses four directions. The weak bistatic case uses k₀a = [0.04, 0.07, 0.1, 0.13, 0.16, 0.19] and [high-precision coefficients](RADIAL_PRECISION.md). Use an icosahedral sphere with three subdivisions in that case, four in all others. The dielectric glass has εᵣ = 2.25. The ferrite has εᵣ = 1.74 − 0.04j and μᵣ = 1.35 − 0.08j. At f GHz the tabulated law interpolates εᵣ = 2.2 + 0.28 f − 0.03j and μᵣ = 1.12 − 0.1 f − 0.01j on [0.1, 0.5]. The mapped and graded cases are the constant and radial profiles in [the polarization study](PULSE.md) pulled back under the linear and smooth maps. The weak case has εᵣ = 1.0001 − 0.00001j. The monostatic case has εᵣ = 1.93. Omitted relative permeabilities are one.

Use fixed volume counts across the diameter except for automatic selection on the weak case. The order gives the initial and finer count where the volume solver extrapolates. The smaller grids deliberately include inaccurate cases.

| test | diameter cells |
|---|---|
| glass | 16, 26 |
| ferrite | 18 |
| table | 14 |
| mapped | 14, 23 |
| graded | 14 |
| weak | 16, 26 |
| mono | 12 |

## Initial current experiments

Start each column of GMRES from the last solved polarization (carry) or a Lagrange prediction in frequency using up to three preceding solves (quadratic). For rotate and quartic, first remove the incident phase at every active cell, predict with at most three or five preceding solutions, then apply the new phase. Drop old nodes when the absolute weights sum above 32. Match the grid, direction and source polarization. Retain the same residual test. An initial guess adds an operator product before the first step. Count that product and the independent final check.

## Reuse the clipped mesh

Cells keeps the original starting values. Keep the full polarization tensors for uniform, nondispersive properties. For the table, mapped and graded cases keep only the geometry and resample the material. The clipping kernel ran once on each distinct grid in this experiment. The reporter requires every complex value to equal the original one.

## Installed current prediction

Warm combines the clipped-grid cache with up to five earlier solutions, per-cell phase removal and the public guards. All columns after the first frequency obtained a prediction. The independent linear residual test accepted all of them without a cold retry. Peak memory includes all retained polarizations. The prototype uses division by the phase, the installed solver multiplication by its complex conjugate.

## Whole sweeps

Grid and product CPU seconds are subsets of the total. Nearest-facet projection is part of grid time. The maximum residual covers both resolutions. Separate the samples through −40 dB from each frequency peak and those below. Give the percentage of the former within 1 dB. The leak column gives the largest returned amplitude in meters at reference zeros (at most 1e−12 of peak), which are excluded from dB errors. A zero weak maximum can indicate no finite weak samples. ΔF and Δcold are maximum complex differences relative to peak against the independent reference and before respectively. Alerts count all messages on the returned grids. See [samples](volume_series.csv) for reference zeros, discrepancies over 1 dB and changes over 0.05 dB from the original fields.

| case | mode | products | ratio | wall s | CPU s | grid CPU | projection CPU | product CPU | MiB | residual | main % in 1 dB | worst dB main/weak | >3 dB | leak m | ΔF | Δcold | alerts |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| glass | before | 288 | 1.000 | 39.104 | 22.069 | 3.842 | 2.021 | 11.723 | 113.4 | 1.41e-07 | 100.00 | 0.077592/0.088722 | 0/0 | 1.37e-06 | 0.001627 | 0 | 6 |
| ferrite | before | 128 | 1.000 | 24.192 | 7.624 | 1.166 | 0.518 | 3.908 | 94.9 | 1.85e-07 | 100.00 | 0.13988/0.18479 | 0/0 | 3.04e-06 | 0.004272 | 0 | 6 |
| table | before | 148 | 1.000 | 4.249 | 3.291 | 0.284 | 0.122 | 1.696 | 83.6 | 1.67e-07 | 100.00 | 0.21502/0.21895 | 0/0 | 6.98e-06 | 0.005268 | 0 | 6 |
| mapped | before | 321 | 1.000 | 20.714 | 16.150 | 2.245 | 0.831 | 9.862 | 122.9 | 1.96e-07 | 100.00 | 0.090938/0 | 0/0 | 3.77e-06 | 0.001368 | 0 | 16 |
| graded | before | 158 | 1.000 | 5.509 | 4.393 | 0.663 | 0.238 | 1.722 | 83.2 | 1.66e-07 | 100.00 | 0.96097/1.48 | 0/0 | 3.68e-05 | 0.007058 | 0 | 12 |
| weak | before | 120 | 1.000 | 11.797 | 9.539 | 2.147 | 0.000 | 3.592 | 111.2 | 4.68e-15 | 100.00 | 0.075065/0.21391 | 0/0 | 7e-17 | 0.008605 | 0 | 0 |
| mono | before | 528 | 1.000 | 4.181 | 3.457 | 0.245 | 0.109 | 1.394 | 80.3 | 9.37e-08 | 100.00 | 0.057575/0 | 0/0 | 1.63e-06 | 0.006615 | 0 | 6 |
| glass | quadratic | 224 | 0.778 | 18.032 | 14.167 | 2.648 | 1.398 | 7.191 | 118.7 | 8.98e-08 | 100.00 | 0.077591/0.088722 | 0/0 | 1.37e-06 | 0.001627 | 2.374e-08 | 6 |
| ferrite | quadratic | 98 | 0.766 | 5.843 | 4.665 | 0.660 | 0.329 | 2.008 | 98.7 | 1.49e-07 | 100.00 | 0.13988/0.18479 | 0/0 | 3.04e-06 | 0.004272 | 3.88e-08 | 6 |
| table | quadratic | 112 | 0.757 | 2.818 | 2.237 | 0.249 | 0.106 | 0.814 | 83.8 | 1.53e-07 | 100.00 | 0.21502/0.21895 | 0/0 | 6.98e-06 | 0.005268 | 4.143e-08 | 6 |
| mapped | quadratic | 247 | 0.769 | 20.421 | 16.460 | 2.364 | 0.871 | 9.299 | 129.4 | 1.97e-07 | 100.00 | 0.090946/0 | 0/0 | 3.77e-06 | 0.001368 | 5.615e-08 | 16 |
| graded | quadratic | 122 | 0.772 | 5.200 | 4.100 | 0.544 | 0.161 | 1.362 | 85.3 | 1.77e-07 | 100.00 | 0.96097/1.48 | 0/0 | 3.68e-05 | 0.007058 | 5.45e-08 | 12 |
| weak | quadratic | 120 | 1.000 | 11.963 | 9.199 | 2.078 | 0.000 | 3.536 | 115.9 | 3.99e-12 | 100.00 | 0.075065/0.21391 | 0/0 | 7e-17 | 0.008605 | 6.179e-13 | 0 |
| mono | quadratic | 408 | 0.773 | 7.837 | 6.256 | 0.609 | 0.182 | 1.999 | 80.4 | 1.76e-07 | 100.00 | 0.057575/0 | 0/0 | 1.63e-06 | 0.006615 | 3.42e-08 | 6 |
| glass | rotate | 220 | 0.764 | 30.679 | 15.987 | 2.675 | 1.484 | 7.660 | 118.4 | 1.86e-07 | 100.00 | 0.077593/0.088722 | 0/0 | 1.37e-06 | 0.001627 | 2.37e-08 | 6 |
| ferrite | rotate | 96 | 0.750 | 6.282 | 4.582 | 0.694 | 0.268 | 1.916 | 99.2 | 1.78e-07 | 100.00 | 0.13988/0.18479 | 0/0 | 3.04e-06 | 0.004272 | 4.649e-08 | 6 |
| table | rotate | 112 | 0.757 | 5.021 | 4.106 | 0.468 | 0.202 | 1.269 | 84.9 | 1.93e-07 | 100.00 | 0.21503/0.21895 | 0/0 | 6.98e-06 | 0.005268 | 4.969e-08 | 6 |
| mapped | rotate | 246 | 0.766 | 20.216 | 16.593 | 2.279 | 0.833 | 9.413 | 132.1 | 1.69e-07 | 100.00 | 0.090941/0 | 0/0 | 3.77e-06 | 0.001368 | 5.247e-08 | 16 |
| graded | rotate | 120 | 0.759 | 4.216 | 3.331 | 0.518 | 0.156 | 1.152 | 84.9 | 1.89e-07 | 100.00 | 0.96097/1.48 | 0/0 | 3.68e-05 | 0.007058 | 4.98e-08 | 12 |
| weak | rotate | 100 | 0.833 | 8.212 | 6.614 | 1.316 | 0.000 | 2.646 | 116.2 | 1.41e-11 | 100.00 | 0.075065/0.21391 | 0/0 | 7e-17 | 0.008605 | 6.955e-12 | 0 |
| mono | rotate | 392 | 0.742 | 5.727 | 4.581 | 0.572 | 0.197 | 1.541 | 80.5 | 1.83e-07 | 100.00 | 0.057575/0 | 0/0 | 1.63e-06 | 0.006615 | 2.337e-08 | 6 |
| glass | carry | 268 | 0.931 | 17.713 | 14.056 | 2.594 | 1.304 | 7.153 | 115.6 | 1.07e-07 | 100.00 | 0.07759/0.088722 | 0/0 | 1.37e-06 | 0.001627 | 2.389e-08 | 6 |
| ferrite | carry | 120 | 0.938 | 6.766 | 5.477 | 0.712 | 0.343 | 2.852 | 96.3 | 1.49e-07 | 100.00 | 0.13988/0.18479 | 0/0 | 3.04e-06 | 0.004272 | 3.88e-08 | 6 |
| table | carry | 134 | 0.905 | 4.743 | 3.756 | 0.743 | 0.235 | 1.486 | 84.2 | 1.75e-07 | 100.00 | 0.21502/0.21895 | 0/0 | 6.98e-06 | 0.005268 | 3.939e-08 | 6 |
| mapped | carry | 292 | 0.910 | 24.620 | 18.177 | 3.251 | 1.288 | 10.189 | 124.6 | 1.71e-07 | 100.00 | 0.090947/0 | 0/0 | 3.77e-06 | 0.001368 | 7.412e-08 | 16 |
| graded | carry | 146 | 0.924 | 7.282 | 4.842 | 0.751 | 0.209 | 1.790 | 83.4 | 1.16e-07 | 100.00 | 0.96097/1.48 | 0/0 | 3.68e-05 | 0.007058 | 2.549e-08 | 12 |
| weak | carry | 120 | 1.000 | 14.214 | 7.867 | 1.408 | 0.000 | 3.641 | 112.4 | 4.02e-12 | 100.00 | 0.075065/0.21391 | 0/0 | 7e-17 | 0.008605 | 6.977e-13 | 0 |
| mono | carry | 488 | 0.924 | 7.722 | 3.704 | 0.371 | 0.157 | 1.812 | 80.2 | 1.69e-07 | 100.00 | 0.057575/0 | 0/0 | 1.63e-06 | 0.006615 | 2.889e-08 | 6 |
| glass | quartic | 208 | 0.722 | 42.592 | 13.287 | 2.695 | 1.570 | 6.335 | 121.9 | 1.86e-07 | 100.00 | 0.07759/0.088722 | 0/0 | 1.37e-06 | 0.001627 | 9.282e-08 | 6 |
| ferrite | quartic | 92 | 0.719 | 6.419 | 4.446 | 0.728 | 0.328 | 1.825 | 101.0 | 1.78e-07 | 100.00 | 0.13988/0.18479 | 0/0 | 3.04e-06 | 0.004272 | 4.894e-08 | 6 |
| table | quartic | 108 | 0.730 | 3.185 | 2.649 | 0.414 | 0.186 | 0.945 | 86.0 | 1.85e-07 | 100.00 | 0.21502/0.21895 | 0/0 | 6.98e-06 | 0.005268 | 2.911e-08 | 6 |
| mapped | quartic | 233 | 0.726 | 14.493 | 11.461 | 1.762 | 0.617 | 5.901 | 135.0 | 1.82e-07 | 100.00 | 0.090936/0 | 0/0 | 3.77e-06 | 0.001368 | 6.094e-08 | 16 |
| graded | quartic | 112 | 0.709 | 5.502 | 4.505 | 0.727 | 0.256 | 1.971 | 85.5 | 1.89e-07 | 100.00 | 0.96097/1.48 | 0/0 | 3.68e-05 | 0.007058 | 4.98e-08 | 12 |
| weak | quartic | 100 | 0.833 | 14.895 | 8.985 | 2.574 | 0.000 | 2.538 | 117.4 | 1.41e-11 | 100.00 | 0.075065/0.21391 | 0/0 | 7e-17 | 0.008605 | 6.955e-12 | 0 |
| mono | quartic | 376 | 0.712 | 4.390 | 3.184 | 0.264 | 0.128 | 1.271 | 80.4 | 1.83e-07 | 100.00 | 0.057575/0 | 0/0 | 1.63e-06 | 0.006615 | 4.978e-08 | 6 |
| glass | cells | 288 | 1.000 | 25.600 | 16.228 | 0.464 | 0.242 | 10.452 | 114.7 | 1.41e-07 | 100.00 | 0.077592/0.088722 | 0/0 | 1.37e-06 | 0.001627 | 0 | 6 |
| ferrite | cells | 128 | 1.000 | 8.426 | 5.890 | 0.082 | 0.038 | 3.821 | 96.1 | 1.85e-07 | 100.00 | 0.13988/0.18479 | 0/0 | 3.04e-06 | 0.004272 | 0 | 6 |
| table | cells | 148 | 1.000 | 8.698 | 4.186 | 0.271 | 0.026 | 2.211 | 83.3 | 1.67e-07 | 100.00 | 0.21502/0.21895 | 0/0 | 6.98e-06 | 0.005268 | 0 | 6 |
| mapped | cells | 321 | 1.000 | 15.249 | 13.788 | 1.622 | 0.276 | 8.600 | 121.3 | 1.96e-07 | 100.00 | 0.090938/0 | 0/0 | 3.77e-06 | 0.001368 | 0 | 16 |
| graded | cells | 158 | 1.000 | 5.143 | 4.009 | 0.343 | 0.050 | 1.884 | 83.5 | 1.66e-07 | 100.00 | 0.96097/1.48 | 0/0 | 3.68e-05 | 0.007058 | 0 | 12 |
| weak | cells | 120 | 1.000 | 15.247 | 12.101 | 1.028 | 0.000 | 6.102 | 112.3 | 4.68e-15 | 100.00 | 0.075065/0.21391 | 0/0 | 7e-17 | 0.008605 | 0 | 0 |
| mono | cells | 528 | 1.000 | 4.898 | 3.967 | 0.074 | 0.034 | 1.608 | 80.6 | 9.37e-08 | 100.00 | 0.057575/0 | 0/0 | 1.63e-06 | 0.006615 | 0 | 6 |
| glass | warm | 208 | 0.722 | 20.554 | 16.340 | 0.500 | 0.273 | 9.828 | 121.2 | 1.86e-07 | 100.00 | 0.07759/0.088722 | 0/0 | 1.37e-06 | 0.001627 | 9.282e-08 | 6 |
| ferrite | warm | 92 | 0.719 | 5.970 | 4.704 | 0.160 | 0.094 | 2.678 | 100.7 | 1.78e-07 | 100.00 | 0.13988/0.18479 | 0/0 | 3.04e-06 | 0.004272 | 4.894e-08 | 6 |
| table | warm | 108 | 0.730 | 2.829 | 2.241 | 0.172 | 0.025 | 0.937 | 84.9 | 1.85e-07 | 100.00 | 0.21502/0.21895 | 0/0 | 6.98e-06 | 0.005268 | 2.911e-08 | 6 |
| mapped | warm | 233 | 0.726 | 26.465 | 14.181 | 1.753 | 0.127 | 8.491 | 133.1 | 1.82e-07 | 100.00 | 0.090936/0 | 0/0 | 3.77e-06 | 0.001368 | 6.094e-08 | 16 |
| graded | warm | 112 | 0.709 | 2.935 | 2.325 | 0.236 | 0.022 | 0.895 | 84.6 | 1.89e-07 | 100.00 | 0.96097/1.48 | 0/0 | 3.68e-05 | 0.007058 | 4.98e-08 | 12 |
| weak | warm | 100 | 0.833 | 8.548 | 6.663 | 0.488 | 0.000 | 2.856 | 117.6 | 1.41e-11 | 100.00 | 0.075065/0.21391 | 0/0 | 7e-17 | 0.008605 | 6.955e-12 | 0 |
| mono | warm | 376 | 0.712 | 5.328 | 4.013 | 0.040 | 0.019 | 1.856 | 80.3 | 1.83e-07 | 100.00 | 0.057575/0 | 0/0 | 1.63e-06 | 0.006615 | 4.978e-08 | 6 |

## Totals across the seven sweeps

Report the highest memory in any process. For predictions the final column is the largest sum of retained solution bytes in the prototypes. The public solver instead reports the memory it reserved, including temporary work. The before and after fields can differ even when both pass the same linear residual test.

| mode | products | change, % | grid CPU s | field CPU s | wall s | CPU s | CPU change, % | peak MiB | saved columns MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| before | 1,691 | +0.00 | 10.592 | 46.877 | 109.746 | 66.523 | +0.00 | 122.9 | – |
| quadratic | 1,331 | -21.29 | 9.151 | 37.109 | 72.114 | 57.083 | -14.19 | 129.4 | 5.17 |
| rotate | 1,286 | -23.95 | 8.523 | 36.079 | 80.353 | 55.794 | -16.13 | 132.1 | 5.17 |
| carry | 1,568 | -7.27 | 9.831 | 39.235 | 83.060 | 57.879 | -12.99 | 124.6 | 1.72 |
| quartic | 1,229 | -27.32 | 9.165 | 30.618 | 91.476 | 48.518 | -27.07 | 135.0 | 8.61 |
| cells | 1,691 | +0.00 | 3.884 | 47.156 | 83.262 | 60.170 | -9.55 | 121.3 | – |
| warm | 1,229 | -27.32 | 3.350 | 38.358 | 72.628 | 50.468 | -24.14 | 133.1 | – |

## Repeat from the tool directory

To regenerate the independent exterior fields install mpmath 1.3.0 and add `--make` to the reporting command. The retained fields can be scored with the usual runtime packages alone.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/direct_sweeps
git archive a577fd0 -- fullwave | tar -xf - -C scratch/direct_sweeps
export PYTHONPATH="$PWD/scratch/direct_sweeps:$PWD"
for c in glass ferrite table mapped graded weak mono; do
  nice -n 17 python -P -m checks.volume_series "$c" before || exit
done >results/v_series_before.jsonl
for c in glass ferrite table mapped graded weak mono; do
  nice -n 18 python -P -m checks.volume_start "$c" quadratic || exit
done >results/v_series_quadratic.jsonl
for c in glass ferrite table mapped graded weak mono; do
  nice -n 18 python -P -m checks.volume_start "$c" rotate || exit
done >results/v_series_rotate.jsonl
for c in glass ferrite table mapped graded weak mono; do
  nice -n 18 python -P -m checks.volume_start "$c" carry || exit
done >results/v_series_carry.jsonl
for c in glass ferrite table mapped graded weak mono; do
  nice -n 18 python -P -m checks.volume_start "$c" quartic || exit
done >results/v_series_quartic.jsonl
unset PYTHONPATH
mkdir -p scratch/series_cells
git archive de96a2f -- fullwave | tar -xf - -C scratch/series_cells
export PYTHONPATH="$PWD/scratch/series_cells:$PWD"
for c in glass ferrite table mapped graded weak mono; do
  nice -n 17 python -P -m checks.volume_series "$c" cells || exit
done >results/v_series_cells.jsonl
unset PYTHONPATH
for c in glass ferrite table mapped graded weak mono; do
  nice -n 17 python -m checks.volume_series "$c" warm || exit
done >results/v_series_warm.jsonl
python -m checks.volume_series_report quadratic rotate carry quartic cells warm
```
