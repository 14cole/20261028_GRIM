PLOTTING INVESTIGATION (Codex): T2, Does the line model agree with the panel cut?

Investigated `86a884201a89e25cbbef3b55376a9099884b41f6`. Scripts, reference derivation and results on `review/plotting-codex-2` in [review/plotting_codex_2/t2](https://github.com/14cole/20261028_GRIM/tree/ed0bdc32ae4a0dbbd2ef7237337f014f1876d301/review/plotting_codex_2/t2) at `ed0bdc32ae4a0dbbd2ef7237337f014f1876d301`. Linux x86-64, Python 3.12.14, pinned requirements, offscreen Qt. One command from root after setup repeats T2.1–T2.4.

```sh
QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD:$PWD/tools/GHOST" .venv/bin/python review/plotting_codex_2/t2/study.py
```

**Answer**

Compare the line with **Coherent −** of matched 3-D solves at the original angles and frequencies, before any cut. Verify registration against the strength of the clean panel. On this small sheet the line met 3 dB for 78% HH and 82% VV, the whole-panel cut for 0% and 47%, and the two agreed with each other for 0% and 53%. Use the line for a broadside estimate here and check finite ends separately near nulls.

[Azimuth plot](https://github.com/14cole/20261028_GRIM/blob/ed0bdc32ae4a0dbbd2ef7237337f014f1876d301/review/plotting_codex_2/t2/panel.png) · [Signed errors at every sample](https://github.com/14cole/20261028_GRIM/blob/ed0bdc32ae4a0dbbd2ef7237337f014f1876d301/review/plotting_codex_2/t2/samples.csv)

**Reference** — Independent 3-D Galerkin electric-field integral equation, 24 × 6 in zero-thickness 50 Ω/square sheet, 24 × 1 in through opening along the horizontal axis. Delta is the complex field change including redistribution over the panel. Sweep ±30° in 1° steps and 0.8–1.6 GHz in 40 MHz steps. Count the inner 80% of each axis within 30 dB of each polarization's delta peak. All 727 HH and 833 VV qualifying samples changed by <0.4 dB from 1/4 to 1/6 in mesh, and <0.12 dB from 1/6 to 1/8 in at 1.2 GHz. These are synthetic sample fractions. Field prevalence is unknown.

**T2.1 — Limit.** `GRIM_Backend/assembly/headless.py:261–319`, `tools/GHOST/ghost_backend/assembly/line_expansion.py:854–896`. GHOST → two .grim files → headless line subtraction and build → reload matched the analytic straight-line sinc integral to <0.00001 dB, including a +2 in translation. At 1.2 GHz broadside the HH and VV errors against 3-D were −0.06 and −0.31 dB. At 24° they were −20.05 and −20.65 dB against −48.97 and −23.63 dBsm. A uniform line forces a null at each nonzero integer of 2L sin(a)/λ. Finite-panel currents fill it. Across the screen 82 HH and 94 VV errors exceeded 5 dB.

**T2.2 — Limit.** Same expansion at lines 865–889, checked by `t2/efie.py` (solve_panel, partition). At 1.2 GHz and 20° HH, the model of the center 18 in was +1.36 dB against its solved current contribution, the outer 3 in per end −6.59 dB. Omitting radiation from the outer inch of each side of the panel changed broadside HH by −3.59 dB. A 30 in long panel enclosing the same opening changed the 3-D delta by up to 7.63 dB HH and 5.20 dB VV on a separate five-frequency sweep. The guide suggests several wavelengths of skin each side. Widening only the 2-D section to 60 in changed midband HH by +3.76 dB and VV by −7.57 dB. Match nearby edges if they are present.

**T2.3 — Limit.** `GRIM_Backend/isar/backprojection.py:222–258`, `GRIM_Backend/isar/masking.py:300–329`. At broadside and 1.2 GHz HH, expected −26.55 dBsm, got −1.28 dBsm from the full panel with 4 in mask margin. The 2-D image has no height separation. Direct summation reproduced bright pixels within 0.00001 dB, and the cut's native fit residual was under 0.05%. Widening the margin to 8 in still gave zero HH successes. Even cutting an already subtracted field at 4 in left just 398/727 HH and 446/833 VV within 3 dB.

**T2.4 — Better method.** `GRIM_Backend/datasets/arithmetic.py:256–355`. Matched Coherent − recovered the defined delta to <1e−12 m field error. This is an arithmetic check. A hidden +1 mm shift toward the radar in the clean run left only 44/727 HH within 3 dB, yet all 833 VV passed. At 1.2 GHz broadside the clean panel exceeded delta by 27.07 dB HH and 3.09 dB VV. The shift cost +6.24 dB HH and −0.41 dB VV. For any contaminant phase keep 2|Fclean| |sin(2π Δrange/λ)| below 0.292|delta|, about 0.26 mm at that HH sample.

**Proposed change** — Add a worked comparison to the guide. Two aligned solves retain the finite geometry and avoid masking loss. They cost another solve and can fare worse than the line when the clean run drifts. Measure repeatability with a clean repeat. No plotting fault reproduced here.

**Not checked** — Thick or backed slots, a large metal airframe, real repeatability or X band. A converged sweep on the actual cross-section and edge spacing, plus repeated measured deltas, would set the useful range for that design.
