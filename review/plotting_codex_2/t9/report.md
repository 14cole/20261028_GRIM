PLOTTING INVESTIGATION (Codex): T9, Better images from difficult sweeps

Investigated `86a884201a89e25cbbef3b55376a9099884b41f6`. Scripts and results on `review/plotting-codex-2` in [review/plotting_codex_2/t9](https://github.com/14cole/20261028_GRIM/tree/5ac82b60cc551fffbcfe182d4a0e92c16be9f485/review/plotting_codex_2/t9) at `5ac82b60cc551fffbcfe182d4a0e92c16be9f485`. Linux x86-64, Python 3.12.14, pinned requirements, Qt offscreen. One command from root after setup repeats T9.1–T9.4.

```sh
QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD:$PWD/tools/GHOST" .venv/bin/python review/plotting_codex_2/t9/study.py
```

**Answer**

Restrict the image to the area every acquisition supports before judging weak returns. For joined ISAR sweeps covering the same band, try normalizing the total frequency weight separately at each look. A regularized Fourier fit worked better on scattered missing samples when the delay span was known independently. Always inspect the original image alongside it because a clean-looking fit can erase a real target.

[Prototype images](https://github.com/14cole/20261028_GRIM/blob/5ac82b60cc551fffbcfe182d4a0e92c16be9f485/review/plotting_codex_2/t9/points.png) · [Per-azimuth results](https://github.com/14cole/20261028_GRIM/blob/5ac82b60cc551fffbcfe182d4a0e92c16be9f485/review/plotting_codex_2/t9/scores.csv) · [Summary](https://github.com/14cole/20261028_GRIM/blob/5ac82b60cc551fffbcfe182d4a0e92c16be9f485/review/plotting_codex_2/t9/summary.csv)

**T9.1 — Fault, effect of the support problem in T7.** `GRIM_Backend/isar/support.py:378–429,457–495`. After my independent benchmark I took the join at `GRIM_Backend/tests/test_isar_formation.py:188`, 10/20 MHz parts, and dropped 3% independently (seed 0). The clean point at (0.35, 0.50) m had nothing outside the test box above −53.48 dB. Now the largest false return is **−13.18 dB** at (0.098, −6.993) m, one coarse repeat away in range. The false peak survived display blanking (visible = 1 in replication.csv). The displayed range doubled from ±3.75 m to ±7.49 m. Within common support the worst is −31.57 dB. Reweighting each look improves that to −39.77 dB but makes the alias −9.71 dB. With a second seed the original worst is −27.69 dB. With 10/7 MHz steps, both seeds give about −14 dB beyond common support.

**T9.2 — Better method.** `GRIM_Backend/isar/backprojection.py:222–258`, prototype `methods.py:69–132`. Independent 8–12 GHz test, ±12°, 0.12° and 0.6° parts, latter with every fourth frequency, 3% random loss. Median strongest return beyond three resolution cells over 20 masks, in dB relative to a unit point, and median half-power widths follow. The reference sums a complete, even, noiseless aperture on the same pixels.

| Method | Outside (dB) | Cross × range (mm) |
|---|---:|---:|
| Reference | −41.63 | 51.4 × 54.4 |
| GRIM | −18.40 | 53.2 × 54.4 |
| 12 iterative density updates | −24.09 | 53.3 × 54.4 |
| Normalize each look | −34.27 | 51.4 × 54.4 |
| Fit bounded Fourier spectra | −41.60 | 51.4 × 54.4 |

All four peak errors stayed under 0.02 dB vs reference. GRIM's share above 0° fell from 48.2% to 18.2% at seed 15. When every look instead shared one irregular frequency axis, GRIM already gave −37.02 dB and normalizing looks gave −36.48 dB. A nine-frequency hole degraded the fit to −24.71 dB.

**T9.3 — Better method.** `GRIM_Backend/plotting/modes/az_vs_range_mode.py:442–486`, `methods.py:85–105`. In Azimuth vs. Downrange, 121 frequencies with uniform ±10% step jitter and 3% dropouts, 660 profiles yielded median/worst false levels −26.60/−20.84 dB vs −41.52/−41.48 dB ideal. The ±0.45 m fit gave −41.52/−41.45 dB, 53.94 mm width vs 54.03 mm for GRIM. Normalizing looks worsened the median to −23.40 dB. With a second point 20 dB down, GRIM erred by >1 dB on 112/330 looks and >3 dB on 5/330. Seed 0 at −3.75° gave −25.52 vs expected −20.10 dB. The fit gave −20.11 dB. Direct summation using the same weights and taper as GRIM agreed within 0.00005 dB down to −40 dB in the controls. A literal physical-frequency Hann differs by up to 1.34 dB on weak sidelobes (`direct.csv`).

**T9.4 — Limit.** `methods.py:85–105,135–150`. A real −20 dB point at 1.10 m was suppressed by a median 77.66 dB by the narrow fit. A ±1.60 m fit recovered it to within 0.06 dB, but lost 1.23 dB on the nine-frequency hole. At 1.91 m both priors missed a −26 dB point by over 3 dB on all 198 looks. Even 6.75% median relative RMS error predicting held-out samples allowed this failure.

**Proposed change** — Evaluate per-look normalization only on comparable bands and keep model-based estimates optional. Median warm ISAR times for GRIM / normalization / narrow fit were 61 / 16 / 67 ms with 6.6 / 5.9 / 5.9 MiB peak tracked allocations. Range took 30 / 3.7 / 15 ms and 1.1 / 1.9 / 1.9 MiB. GRIM includes plot preparation, prototypes only image computation on given axes. These are small synthetic runs on a shared host. Dense fits scale cubically per distinct mask.

**Not checked** — Field prevalence, angular scintillation, long-delay resonances or large jobs. I would change the fit recommendation if independent complete sweeps with realistic distributed scattering showed reliable recovery without specifying the occupied delay span.
