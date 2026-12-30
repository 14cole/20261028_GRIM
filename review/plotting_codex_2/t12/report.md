PLOTTING INVESTIGATION (Codex): T12, Four ways to judge a result before acting on it

Investigated `86a884201a89e25cbbef3b55376a9099884b41f6`. [Prototype, tables and pictures](https://github.com/14cole/20261028_GRIM/tree/2812a0793b7af999c7ecdeac11a4ae3c46225edb/review/plotting_codex_2/t12) on `review/plotting-codex-2`, `review/plotting_codex_2/t12`, commit `2812a0793b7af999c7ecdeac11a4ae3c46225edb`. Linux x86-64, Python 3.12.14, NumPy 2.4.6, Matplotlib 3.11.2. One command from the repository root after setup repeats all four, reading the synthetic T1–T3 results already on the branch and evaluating the T4 pair analytically.

```sh
.venv/bin/python review/plotting_codex_2/t12/prototypes.py
```

**Answer**

Check how much displacement your subtraction can tolerate before accepting a gap level. Next check for conflicts among the model, cut and subtraction. Verify angle corrections on new looks, and spend extra measurements on intervals where a missed peak could change a decision. I ranked these by their usefulness in the stated gap workflow.

### T12.1 · Better method · Reference displacement by look

**Can I use a subtraction if the two runs might be 1 mm apart?** `GRIM_Backend/datasets/arithmetic.py:256–355`, prototype `prototypes.py:47–93`.

Plot the largest allowed shift along the broadside direction for each measured azimuth and frequency. For observed subtraction D, clean reference C and projected shift s, the largest change from a pure displacement up to s is 2|C| sin(2πs/λ) up to λ/4, then 2|C|. Keep this at or below (1−10^(−3/20))|D|. By the triangle inequality the aligned level must then be within ±3 dB of the observation. This uses the observed difference, so the threshold differs from T2's planning calculation using the ideal delta.

T2's intentionally shifted reference gave limits of 0.53 mm HH and 3.89 mm VV at broadside, 1.2 GHz. Actual errors were +6.24 and −0.41 dB. With a 1 mm tolerance the check cleared 0/727 HH and 833/833 VV scored samples, with no false clearances and 44 good HH samples withheld. `drift_map.csv` includes all coordinates. One pass costs little. The guarantee requires an independent bound on displacement and excludes gain, angle, deformation and noise errors.

![Displacement limits by polarization](https://raw.githubusercontent.com/14cole/20261028_GRIM/2812a0793b7af999c7ecdeac11a4ae3c46225edb/review/plotting_codex_2/t12/drift.png)

### T12.2 · Better method · Conflict among three estimates

**Could all three methods be within 3 dB of the same gap?** `GRIM_Backend/isar/masking.py:251–277`, prototype `prototypes.py:96–125`.

At each coordinate plot the highest minus lowest dB estimate from Include, a line/point fit and coherent subtraction. Above 6 dB the three ±3 dB intervals have no common level. This test needs no truth to flag a conflict. It cannot say which estimate failed. Use only when all three are intended to estimate the same quantity.

In T1's +30 dB neighbor case, 1,851 of 2,239 scored samples conflicted, including all but 169 of the cut's 2,020 misses. No conflicts for the isolated line. With a second parallel line 0.01 in away, **1,817 missed samples showed no conflict**. Agreement cannot certify isolation. Computing the spread is cheap but obtaining a credible third estimate can require another run.

![Three-method spread by azimuth](https://raw.githubusercontent.com/14cole/20261028_GRIM/2812a0793b7af999c7ecdeac11a4ae3c46225edb/review/plotting_codex_2/t12/conflict.png)

### T12.3 · Better method · Verify a fitted turn on a separate sector

**Does correcting the angle remove the error or expose a gain bias?** `GRIM_Backend/plotting/modes/compare_mode.py:227–229,731–757`, prototype `prototypes.py:128–165`.

Fit one rigid shift on 0°–90° by maximizing power correlation over ±0.30°. Compare signed residuals and coverage before and after, on 91°–179° only. In T3's seed 81 both turned copies fit at +0.25° with correlation 1. On the new sector, the pure turn went from 36.28% within tolerance to the expected 100%. Turn plus 5 dB went from 25.26% to the expected 0%, leaving exactly +5 dB. Opposite shifts in adjacent quadrants gave 32.67% after correction despite training correlation 0.994. Twenty-five trial shifts here. Constrain by physical encoder uncertainty and preserve the original trace. Flat, ambiguous and repeating patterns undermine the fit.

![Original and corrected level errors](https://raw.githubusercontent.com/14cole/20261028_GRIM/2812a0793b7af999c7ecdeac11a4ae3c46225edb/review/plotting_codex_2/t12/lag.png)

### T12.4 · Better method · Distinguish extra measurements from interpolation

**Can two agreeing passes both miss a peak by more than 5 dB?** `GRIM_Backend/datasets/axes.py:760–824`, `GRIM_Backend/plotting/modes/sector_stats_mode.py:61–87`, prototype `prototypes.py:168–193`.

Mark original, half-step and quarter-step acquisitions separately and track the highest measured return by pass. For T4's two scatterers 10 m apart with opposing field amplitudes 1 and 0.9, power is 1.81−1.8 cos(2πt), where t counts periods of 14.9896229 MHz from 10 GHz. At one period per step, the midpoint pass finds the true +5.58 dBsm peak. At two periods per step, both first and midpoint passes give −20 dBsm, **25.58 dB low**. Quarter offsets expose the peak. These are simulated acquisitions. Real quarter offsets quadruple interval density and can still alias faster fringes. Set the initial spacing using a physical size bound as in T4.

![Three acquisition passes](https://raw.githubusercontent.com/14cole/20261028_GRIM/2812a0793b7af999c7ecdeac11a4ae3c46225edb/review/plotting_codex_2/t12/sampling.png)

**Not checked**

These are offline analysis prototypes. No window changes, operator testing, measured prevalence or validation on real panels. Keep assumptions and derivations in the guide. Controlled repeated acquisitions with known displacement, gain, physical differences and denser reference sweeps would test the ranking and the usefulness of each warning.
