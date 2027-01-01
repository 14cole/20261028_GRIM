# Transmission through electrically small regions

These kernel comparisons use the surface solver at `3b26c84`. For the later treatment of exact input rotations see [the public repeat](DUAL_ORBITS.md#public-solver-check).

Compare the [balanced surface equations](../METHOD.md#low-frequency-transmission) to [spherical expansions](RADIAL_PRECISION.md). The expansion gives the reference for the continuous sphere. Start from a translated icosphere with three subdivisions. Use the public mesher for each problem. For the shell cases give only the metal core and specify layer thicknesses. Use the automatic algorithm below k₀D = 0.001 and request `loop_tree` explicitly at larger sizes. Use transparent subtraction on the weak case. The run label gives material, k₀a and the user-specified mesh minimum or default. Each material profile is in the reference table.

For a transmitter at 23° azimuth and 17° elevation compare all four channels at 168 receive directions. Separate main and weak returns at 40 dB below the global reference peak. Give the main count first and the weak count second. Use a dash for empty groups. Count values at or below 1e−12 of peak separately and give maximum computed leakage there. Normalize leakage and maximum complex difference by peak. Dipole is the relative power difference from the leading radiation moments. Alerts are counted per run. They need not identify the affected channel.

| material / size / minimum | currents | samples | main % in 1 dB | worst dB | over 3 dB | field error | nulls | leakage | residual | dipole | alerts |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| solid / 2e-08 / 180 | 600 | 644/0 | 100.00 | 0.41238/– | 0/0 | 0.03587 | 28 | 0.0005905 | 2.004e-15 | 3.423e-09 | 2 |
| magnetic / 2e-08 / 180 | 600 | 608/0 | 100.00 | 0.34881/– | 0/0 | 0.03628 | 64 | 0.0009615 | 1.462e-15 | 8.502e-10 | 2 |
| weak / 2e-08 / 180 | 600 | 608/0 | 100.00 | 0.3105/– | 0/0 | 0.03511 | 64 | 7.877e-07 | 1.357e-15 | 1.457e-15 | 2 |
| matched / 2e-08 / 180 | 600 | 594/4 | 100.00 | 0.69791/0.85154 | 0/0 | 0.03499 | 74 | 0.0006167 | 1.778e-15 | 5.374e-09 | 2 |
| strong / 2e-08 / 180 | 600 | 624/20 | 99.68 | 1.4059/0.31657 | 0/0 | 0.03684 | 28 | 0.001462 | 1.89e-15 | 5.806e-10 | 2 |
| shell / 2e-08 / 180 | 432 | 638/6 | 92.79 | 3.6159/4.5147 | 8/3 | 0.0687 | 28 | 0.004656 | 1.06e-15 | 3.124e-10 | 2 |
| double / 2e-08 / 180 | 360 | 644/0 | 1.86 | 5.5468/– | 6/0 | 0.1421 | 28 | 0.00289 | 1.367e-15 | 3.231e-10 | 2 |
| solid / 0.2 / 180 | 600 | 644/0 | 100.00 | 0.404/– | 0/0 | 0.03616 | 28 | 0.0006003 | 2.198e-15 | 0.1094 | 2 |
| solid / 2e-10 / 180 | 600 | 644/0 | 100.00 | 0.41238/– | 0/0 | 0.03587 | 28 | 0.0005905 | 1.531e-15 | 3.423e-11 | 2 |
| weak / 0.02 / 180 | 600 | 608/36 | 100.00 | 0.3105/73.708 | 0/36 | 0.03511 | 28 | 7.855e-07 | 2.032e-15 | 0.0002485 | 1 |
| matched / 0.02 / 180 | 600 | 594/4 | 100.00 | 0.69787/0.85138 | 0/0 | 0.03499 | 74 | 0.0006166 | 1.657e-15 | 0.002985 | 2 |
| shell / 0.2 / 500 | 972 | 636/8 | 100.00 | 0.84134/0.56214 | 0/0 | 0.02049 | 28 | 5.255e-06 | 1.478e-15 | 0.04384 | 2 |
| shell / 2e-10 / 500 | 972 | 638/6 | 100.00 | 0.6115/0.77881 | 0/0 | 0.02032 | 28 | 3.703e-06 | 1.525e-15 | 2.249e-12 | 2 |
| double / 2e-08 / 650 | 1,380 | 644/0 | 99.07 | 2.3844/– | 0/0 | 0.0257 | 28 | 0.001772 | 2.076e-15 | 2.783e-10 | 2 |
| solid / 2e-08 / default | 5,712 | 644/0 | 100.00 | 0.073822/– | 0/0 | 0.00841 | 28 | 9.97e-07 | 3.068e-15 | 2.436e-09 | 1 |
| strong / 2e-08 / default | 5,712 | 624/20 | 100.00 | 0.073746/0.074505 | 0/0 | 0.008404 | 28 | 4.483e-07 | 3.457e-15 | 2.292e-10 | 1 |
| double / 2e-08 / default | 4,560 | 644/0 | 100.00 | 0.39807/– | 0/0 | 0.01139 | 28 | 6.017e-05 | 2.67e-15 | 9.276e-11 | 1 |

See [all misses over 1 dB and all reclassified zeros](transmission_misses.csv). The dipole power check and a small linear residual cannot bound an individual amplitude. At k₀a = 0.2 higher multipoles and phase across the body also affect the power check.

## What failed

With the original double reference the weak material at k₀a = 2e−8 had a worst weak difference of 103.9811 dB. The higher precision calculation puts those returns below the numerical threshold. The absolute leakage remains. In contrast the weak material at k₀a = 0.02 has a +73.708 dB discrepancy in VH at (8°, 0°). The actual complex error is 7.89899e-16 m. This sample stays above the numerical cutoff.

Coarse shells also miss main returns. On the two-layer example the maximum moves from 5.5468 to 2.3844 and then 0.39807 dB as resolution increases. Assess physical thickness, discretization and weak responses independently.

## Two native builds

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, one native and BLAS worker (NumPy 2.3.5, SciPy 1.17.0). These low-priority runs shared the host. Forecast comes from the planner with the separate build. Wall and process CPU seconds cover the call to solve including power checks. RSS includes Python and the reference, and is cumulative over the first seven cases in each group. Each subsequent case starts in a fresh process. Separate compiles the static-free integrands in another source file. Branch puts them in the ordinary kernel. Both solve the same input. Give maximum field change relative to peak.

| material / size / minimum | plan s | plan MiB | separate s | CPU s | MiB | branch s | CPU s | MiB | change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| solid / 2e-08 / 180 | 9.9 | 210.7 | 35.42 | 6.79 | 91.8 | 40.64 | 7.66 | 91.6 | 4.645e-15 |
| magnetic / 2e-08 / 180 | 9.9 | 210.7 | 20.13 | 5.77 | 95.4 | 45.15 | 7.93 | 94.8 | 3.244e-15 |
| weak / 2e-08 / 180 | 19.6 | 210.7 | 29.52 | 7.32 | 95.4 | 64.14 | 11.17 | 94.9 | 5.475e-11 |
| matched / 2e-08 / 180 | 9.9 | 210.7 | 29.70 | 5.07 | 95.5 | 37.92 | 9.36 | 94.9 | 4.323e-15 |
| strong / 2e-08 / 180 | 9.9 | 210.7 | 27.88 | 7.82 | 95.5 | 38.18 | 8.22 | 94.9 | 2.509e-15 |
| shell / 2e-08 / 180 | 8.0 | 182.7 | 28.06 | 7.39 | 95.5 | 40.24 | 11.01 | 94.9 | 1.698e-15 |
| double / 2e-08 / 180 | 8.8 | 172.2 | 21.20 | 8.80 | 95.5 | 33.46 | 7.90 | 94.9 | 8.495e-16 |
| solid / 0.2 / 180 | 9.9 | 210.7 | 30.76 | 6.48 | 92.1 | 30.07 | 7.04 | 91.9 | 5.362e-15 |
| solid / 2e-10 / 180 | 9.9 | 210.7 | 28.09 | 6.98 | 91.9 | 13.30 | 6.40 | 92.1 | 5.394e-15 |
| weak / 0.02 / 180 | 19.6 | 210.7 | 33.53 | 10.46 | 94.1 | 17.23 | 10.24 | 94.0 | 4.813e-11 |
| matched / 0.02 / 180 | 9.9 | 210.7 | 13.75 | 7.01 | 91.2 | 11.14 | 5.67 | 91.8 | 4.754e-15 |
| shell / 0.2 / 500 | 14.6 | 291.2 | 45.57 | 17.00 | 131.2 | 50.32 | 16.34 | 131.6 | 1.159e-15 |
| shell / 2e-10 / 500 | 14.6 | 291.2 | 62.31 | 17.89 | 132.3 | 36.64 | 13.90 | 131.3 | 1.005e-15 |
| double / 2e-08 / 650 | 28.2 | 408.7 | 97.38 | 22.35 | 186.6 | 52.31 | 26.62 | 186.8 | 1.8e-15 |
| solid / 2e-08 / default | 169.2 | 3529.1 | 397.20 | 118.00 | 1728.7 | 400.10 | 128.89 | 1728.6 | 1.435e-14 |
| strong / 2e-08 / default | 169.2 | 3529.1 | 518.44 | 129.23 | 1728.9 | 543.82 | 123.84 | 1728.5 | 6.068e-15 |
| double / 2e-08 / default | 155.2 | 2366.7 | 379.23 | 116.08 | 1128.8 | 245.13 | 102.25 | 1128.7 | 4.842e-15 |

## Repeat from the tool directory

Use the [stored coefficients](RADIAL_PRECISION.md) or regenerate them first. For the previous design use the scratch build of the combined kernel from `checks.remainder_build` with Zig 0.13.0. Use `3b26c84` for the solver and field generator to recover this rotational treatment.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m checks.remainder_build --combined
mkdir -p scratch/dual_control
git archive 3b26c84 -- fullwave | tar -xf - -C scratch/dual_control
export PYTHONPATH="$PWD/scratch/dual_control:$PWD"
pilot='import sys,runpy,fullwave.native as n; n.__file__="scratch/remainder/native.py"; sys.argv=sys.argv[1:]; runpy.run_module(sys.argv[0],run_name="__main__",alter_sys=True)'
for c in "all 2e-8 180" "solid 0.2 180" "solid 2e-10 180" "weak 0.02 180" "matched 0.02 180" "shell 0.2 500" "shell 2e-10 500" "double 2e-08 650" "solid 2e-08 0" "strong 2e-08 0" "double 2e-08 0"; do
  nice -n 19 python -P -c "$pilot" checks.dual_series $c || exit
done >results/dual_series.jsonl
for c in "all 2e-8 180" "solid 0.2 180" "solid 2e-10 180" "weak 0.02 180" "matched 0.02 180" "shell 0.2 500" "shell 2e-10 500" "double 2e-08 650" "solid 2e-08 0" "strong 2e-08 0" "double 2e-08 0"; do
  nice -n 19 python -P -m checks.dual_series $c || exit
done >results/dual_delivery.jsonl
```

From the report revision run `python -m checks.dual_series_report`.
