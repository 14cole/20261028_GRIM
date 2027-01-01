# New frequency, repeated monostatic direction

Run 24 direct frequencies per body. Retain all four transmit and receive channels at each requested azimuth. The [angular sampler](VOLUME_ORBITS.md) chooses a periodic grid and additional direct checks at each frequency. The [predictor](VOLUME_SERIES.md) supplies an initial polarization to GMRES only for a matching source direction, polarization and volume grid. It uses no data from other angles. The operator and residual are evaluated at the physical frequency in every case.

Cold starts at zero. Trial budgets one history per polarization for each training and check direction, including those which may become redundant by symmetry. Reset the histories on a sample count change. Additional fallbacks can use the remaining capacity. Keep the ordinary cap on extrapolation gain and the cold retry. A predicted column must satisfy the same true residual criterion.

## Physical controls

The sphere has εᵣ = 2.5 − 0.1j, μᵣ = 1. Mapped has a full, spatially varying εᵣ and μᵣ given by the [linear transformation](TENSORS.md) of the uniform virtual sphere, εᵣ = 2.25 − 0.08j and μᵣ = 1.18 − 0.035j. Compute the analytic Mie fields for both. Tilted is the [triaxial ellipsoid](ELLIPSOIDS.md) with different axes for shape, permittivity and permeability. For its very small k₀a use the analytic static-limit dipoles and the actual origin phase. Include faceting error of a three-times-subdivided icosahedral input. The coarse fixed grids are stress tests. There is no extrapolation in cell width.

| body | azimuths | elevation, degrees | grid | first k₀a | last k₀a |
|---|---:|---:|---:|---:|---:|
| sphere | 1,440 | 14 | 8 | 1.1 | 1.61 |
| mapped | 720 | 27 | 8 | 1.06 | 0.39 |
| tilted | 360 | 19 | 10 | 2e-08 | 4e-08 |

## Entire runs

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, one worker with single-threaded BLAS. NumPy 2.3.5, SciPy 1.17.0. One fresh, low-priority process per row sharing the machine with other jobs. Time the complete solve, excluding file I/O and the physical control. Count requested, evaluated and independent directions before multiplying by the number of polarizations. Give the distinct angular training counts. Predictions and retries count individual columns. The ratio is the product count divided by the cold count. Report maximum residual, largest angular holdout difference relative to peak before any fallback, number of cuts reverting to full evaluation, errors over 3 dB against the physical control and number of frequencies with alerts.

| body | method | requested | training | evaluated | independent | predicted/retry | products | ratio | wall s | CPU s | MiB | residual | holdout | fallback | >3 dB | alerts |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sphere | cold | 34,560 | 48,52,56 | 2,384 | 2,384 | 0/0 | 76,431 | 1.000 | 167.625 | 133.109 | 74.1 | 1.99e-08 | 9.76e-09 | 0 | 0/0 | 24 |
| sphere | trial | 34,560 | 48,52,56 | 2,384 | 2,384 | 2,762/0 | 56,753 | 0.743 | 181.105 | 107.388 | 87.0 | 1.98e-08 | 6.87e-12 | 0 | 0/0 | 24 |
| sphere | release | 34,560 | 48,52,56 | 2,384 | 2,384 | 2,762/0 | 56,753 | 0.743 | 311.859 | 124.149 | 87.0 | 1.98e-08 | 6.87e-12 | 0 | 0/0 | 24 |
| mapped | cold | 17,280 | 40,44,48 | 1,719 | 1,719 | 0/0 | 49,651 | 1.000 | 263.727 | 168.118 | 74.0 | 2e-08 | 4.89e-09 | 0 | 0/0 | 24 |
| mapped | trial | 17,280 | 40,44,48 | 1,719 | 1,719 | 2,442/0 | 34,649 | 0.698 | 192.350 | 96.702 | 97.0 | 2e-08 | 3.46e-09 | 0 | 0/0 | 24 |
| mapped | release | 17,280 | 40,44,48 | 1,719 | 1,719 | 2,442/0 | 34,649 | 0.698 | 451.711 | 149.207 | 96.8 | 2e-08 | 3.46e-09 | 0 | 0/0 | 24 |
| tilted | cold | 8,640 | 28 | 984 | 984 | 0/0 | 27,648 | 1.000 | 161.062 | 113.327 | 74.2 | 7.34e-09 | 1.76e-10 | 0 | 192/144 | 24 |
| tilted | trial | 8,640 | 28 | 984 | 984 | 1,886/0 | 4,924 | 0.178 | 53.261 | 24.956 | 93.2 | 7.65e-09 | 1.76e-10 | 0 | 192/144 | 24 |
| tilted | release | 8,640 | 28 | 984 | 984 | 1,886/0 | 4,924 | 0.178 | 119.425 | 31.773 | 93.2 | 7.65e-09 | 1.76e-10 | 0 | 192/144 | 24 |

## All complex samples

Use a separate reference peak for each frequency. Main includes returns down to −40 dB. Track weaker finite samples separately. Leak gives the maximum absolute field in meters on reference zeros (at most 1e−12 of peak). Omit those zeros from dB comparisons. ΔF gives the maximum complex change normalized by peak. The last two comparisons use cold as the control, keeping the physical masks. See the [fields](volume_cuts.npz) and [samples](volume_cuts.csv) over 1 dB from the analytic control or 0.05 dB from the cold result.

| body | method | main | weak | main % in 1 dB | worst dB main/weak | >3 dB | leak m | ΔF | change dB main/weak | ΔF vs cold |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sphere | cold | 69,120 | 0 | 99.85 | 1.0026/– | 0/0 | 7.12e-05 | 0.2623 | 0/– | 0 |
| sphere | trial | 69,120 | 0 | 99.85 | 1.0026/– | 0/0 | 7.12e-05 | 0.2623 | 2.3048e-07/– | 6.039e-08 |
| sphere | release | 69,120 | 0 | 99.85 | 1.0026/– | 0/0 | 7.12e-05 | 0.2623 | 2.3048e-07/– | 6.039e-08 |
| mapped | cold | 34,560 | 0 | 100.00 | 0.22821/– | 0/0 | 9.66e-05 | 0.02701 | 0/– | 0 |
| mapped | trial | 34,560 | 0 | 100.00 | 0.22821/– | 0/0 | 9.66e-05 | 0.02701 | 7.2092e-08/– | 2.67e-08 |
| mapped | release | 34,560 | 0 | 100.00 | 0.22821/– | 0/0 | 9.66e-05 | 0.02701 | 7.2092e-08/– | 2.67e-08 |
| tilted | cold | 34,416 | 144 | 97.77 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 0/0 | 0 |
| tilted | trial | 34,416 | 144 | 97.77 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 2.9115e-10/3.889e-10 | 1.484e-11 |
| tilted | release | 34,416 | 144 | 97.77 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 2.9115e-10/3.889e-10 | 1.484e-11 |

Release is the predictor installed at `bbf9f6a`, before the [geometry changes](TIES.md). The full complex arrays were exactly equal to the pilot for sphere, mapped, tilted. Strong agreement here checks the implementation. The forced small grid on the tilted case still fails the physical test even though the iterative and angular residuals are small.


## Repeat from the tool directory

Omit `--collect` to rescore the stored fields.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/cut_control
git archive b0e92a1 -- fullwave | tar -xf - -C scratch/cut_control
export PYTHONPATH="$PWD/scratch/cut_control:$PWD"
for c in sphere mapped tilted; do
  nice -n 18 python -P -m checks.volume_cuts "$c" cold || exit
done >results/v_cuts_cold.jsonl
for c in sphere mapped tilted; do
  nice -n 18 python -P -m checks.volume_cuts "$c" trial || exit
done >results/v_cuts_trial.jsonl
mkdir -p scratch/cut_release
git archive bbf9f6a -- fullwave | tar -xf - -C scratch/cut_release
export PYTHONPATH="$PWD/scratch/cut_release:$PWD"
for c in sphere mapped tilted; do
  nice -n 18 python -P -m checks.volume_cuts "$c" release || exit
done >results/v_cuts_release.jsonl
unset PYTHONPATH
python -m checks.volume_cuts_report --collect --release
```
