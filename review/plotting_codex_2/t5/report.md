PLOTTING INVESTIGATION (Codex): T5, Measurement errors that survive a good-looking image

Investigated `86a884201a89e25cbbef3b55376a9099884b41f6`. Scripts and [results](https://github.com/14cole/20261028_GRIM/tree/74d8b01e08a72e5e5446b412363648e33b2b9086/review/plotting_codex_2/t5) on `review/plotting-codex-2`, `review/plotting_codex_2/t5`, commit `74d8b01e08a72e5e5446b412363648e33b2b9086`. Linux x86-64, Python 3.12.14, pinned requirements, Qt offscreen. One command from repository root after setup repeats T5.1–T5.4.

```sh
export PYTHONPATH="$PWD:$PWD/tools/GHOST" OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen D=review/plotting_codex_2/t5 && .venv/bin/python "$D/measure.py" && .venv/bin/python "$D/threshold.py" && .venv/bin/python "$D/check.py"
```

**Answer**

Register the complex runs and compare per-look differences before trusting an image peak or sector average. Record a repeat with the same support, a second standard and a polarization isolation check. Check the image at the known position as well as at its brightest pixel. Move the gate edges and inspect residuals on the original band. Treat the following thresholds as sensitivity examples specific to this scene.

**Common experiment.** Two isotropic points at (0.20,0.02) and (−0.15,0) m, amplitudes 1 and 0.65j. Sum exp(−4πj f range/c) times amplitude, with plane-wave range x sin a + y cos a. 41 × 81, ±10°, 8–12 GHz. Hann coherent backprojection, fixed mask x [−0.27,0.32], y [−0.13,0.15] m. Expected change zero. Compare nominal primary pixel and global image peak to clean image, full-grid linear statistics in dB to clean statistics. Cut column is P90 absolute dB change vs **clean cut** at surviving inner 80% coordinates. The clean cut itself had 0.88 dB P90 error vs true field. Total errors are separate in `sweep.csv`. Noise rows use medians of five seeds.

**First tested input reaching 1 / 3 dB**, in the units of each row. A dash means neither crossed within the tested range. See [curves](https://github.com/14cole/20261028_GRIM/blob/74d8b01e08a72e5e5446b412363648e33b2b9086/review/plotting_codex_2/t5/levels.png), `first.csv` for total and incremental crossings and `sweep.csv` for signed changes. Nonmonotone responses are common. These are grid crossings, not safe limits.

| Perturbation | Pixel | Peak | Cut | Mean | Median | P90 | Max |
|---|---|---|---|---|---|---|---|
| RMS noise dB vs unit point | 25/40 | 25/25 | −5/5 | 0/5 | 5/5 | −5/0 | −15/−10 |
| In-phase leftover dB | −18/−6 | −18/−6 | −20/−14 | −14/−4 | −14/−4 | −12/−2 | −12/−2 |
| Support drift ° | 3/6 | 3/6 | 0.75/2 | 4/10 | 4/10 | 4/10 | 4/10 |
| Standard low by dB | 1/3 | 1/3 | 1/3 | 1/3 | 1/3 | 1/3 | 1/3 |
| Encoder offset ° | 5/8 | — | 0.06/0.15 | — | — | — | — |
| Axis shift mm | 18/30 | — | 80/120 | — | — | — | — |
| Range m, decreasing | 1/0.75 | — | 30/10 | — | — | — | — |
| Center band missing, 50 MHz bins | — | — | 3/9 | — | — | — | — |
| Leakage coefficient dB, +30 dB donor | −34/−30 | −34/−30 | −48/−38 | −34/−28 | −32/−28 | −32/−26 | −32/−26 |
| Out-of-gate point dB | — | 40/45 | 10/20 | 20/30 | 30/40 | 25/25 | 0/15 |

**T5.1 · limit · GRIM_Backend/isar/backprojection.py:193–269, isar/masking.py:251–277, plotting/modes/sector_stats_mode.py:61–87** — Angle errors move fringes with almost no change in overall distribution. At +0.15° the peak moved −0.008 dB, raw look P90 absolute error was 3.37 dB and 16.1% of cut samples missed 3 dB. At 10 m, replacing plane-wave range with exact spherical path length minus standoff gave 3.22 dB raw P90 and −0.04 dB peak change. Phase only, no spreading or antenna variation. At 120 mm transverse axis shift the fixed pixel fell 42.08 dB but the peak moved 125 mm, gained 0.018 dB and all raw levels were invariant as expected. Look at peak position, phase slopes and fixed-reference residuals. Absolute angle or wavefront error needs external geometry. No peak or statistics crossing through 50° angle, 200 mm axis or down to 0.5 m for these particular points.

**T5.2 · limit · same paths, measure.py:88–114** — White complex Gaussian noise averages down coherently in ISAR, yet maxima respond early. The background was coincident with the primary. Cross leakage was a quadrature copy from a donor 30 dB up, injected into one channel. At −38 dB isolation coefficient 15.7% of cut samples missed by >3 dB with just +0.64 dB change at the primary. Check quiet regions and independent polarization standards. A coherent coincident return cannot be identified from that channel alone. Missing 9 center bins changed the primary by −0.004 dB but the cut by 3.22 dB at P90. Missing bins are visible in frequency coverage. With 61/81 absent the inner comparison has very little support left. No inference about the missing values.

**T5.3 · limit · datasets/calibration.py:28–57 and datasets/arithmetic.py:418–477** — Actual Range Cal removed a common complex gain and +83 mm calibrator displacement. A biased measured standard transferred the opposite signed bias one for one. Actual Support Ref − removed a fixed +20 dB coincident point exactly, but rotating the reference by 2° left an amplitude of 20 sin(1°) = 0.349. Peak changed +0.55 dB, mean +0.39 dB, total cut P90 3.26 dB. Both complex formulas agreed to numerical precision. A repeated reference reveals drift. Neither operation identifies whether a plausible gain or phase is correct. For arbitrary phase a residual below 0.292 times the **local** desired amplitude suffices for 3 dB. At +20 dB support and unit return that requires drift below 1.67° for phase alone.

**T5.4 · limit · datasets/transforms.py:1348–1381** — Actual Time Gate keep ±0.11 m, taper 0.2, compensation on. A centered unit point stayed at 0 dB. With a +20 dB interferer 0.31 m away, ideal exclusion would restore the clean pair. Got +6.87 dB max and total cut P90 3.46 dB even though the image primary changed only +0.015 dB. Inspect range sidelobes and band-edge values. Independent dense Fourier matrix and independent statistics agreed with the gate calculation and Sector Stats to <0.000001 dB across the checks. No plotting arithmetic fault found.

**Proposed change and limits.** Compare repeats by coordinate and display the difference beside aggregate levels. Extra acquisition and storage are the cost. Shared biases cancel, and changed targets can mimic drift. `errors.npz` holds az and hz axes and, per name_value, three signed dB planes (observed minus truth, cut minus truth, cut minus clean cut). This is a synthetic stress test, not a measured error budget. Real prevalence unknown. No combinations, random encoder jitter, general polarimetric coupling matrix, antenna patterns or measured near-field transforms. A second target, changed background phase, measured drift spectra or repeated calibrated sweeps could move every nontrivial crossing.
