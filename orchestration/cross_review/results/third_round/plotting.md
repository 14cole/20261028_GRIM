# Third round, Plotting and ISAR

All four are confirmed.

## 1. An even sweep with rounded coordinates loses half to two thirds of its ISAR area (new today)

121 frequencies from 8 to 12 GHz, stored with two decimals as 8.00, 8.03, 8.07, 8.10. A strong target lies 1.2 m down range, a 10 dB weaker one at the center:

| | right | this morning | now |
| --- | --- | --- | --- |
| Range shown | ±2.25 m | ±2.25 m | ±0.75 m |
| The strong target | 0 dB | -0.15 dB | not in the image |
| Mask Cut, Include around the weak one | 0 dB | -0.4 dB | +1.4 dB |

The same with steps of 1/3 degree and one decimal (±1.07 m becomes ±0.36 m, Include +3.7 dB), with 1/4 degree and one decimal, with 151, 161, 241 or 301 points from 8 to 12 GHz and two decimals, and with data rounded by GRIM's own **Round**. GRIM says nothing about it. Script: [isar_rounded.py](scripts/isar_rounded.py), and [isar_round_tool.py](scripts/isar_round_tool.py) in the window.

**Cause:** `_local_steps` (`isar/support.py`) takes steps of 0.03, 0.04, 0.03 for three passes that alternate.

**Tried** in [isar_rounded_trial.diff](scripts/isar_rounded_trial.diff): steps that are whole multiples of their difference are no passes, because rounding an even sweep gives exactly such steps (0.03 and 0.04 with 0.01, 0.35 and 0.30 with 0.05). [isar_rounded_random.py](scripts/isar_rounded_random.py) tries even sweeps rounded to ten different units, in 64 and 32 bits, with and without missing samples, and sweeps of two and three passes:

| | taken as another step, now | with the trial |
| --- | --- | --- |
| Even sweeps, rounded | 72% of 10,296 | none of 13,453 |
| Two and three passes | none of 4,178 | none of 6,029 |

Passes whose steps are such multiples too, such as 0.1 and 0.2, can't be told from a rounded sweep; the trial takes them as rounded, as this morning. The eight cases above give the area and the levels of this morning, and random mixed sweeps ([isar_steps_random.py](../second_round/scripts/isar_steps_random.py)) the same as now.

## 2. PIO and PTM mirror data whose exp(-jwt) stands only in `phase_reference` or `amplitude_convention` (as this morning)

ISAR reads the time sign from three fields, the export from `time_convention` alone. A target at +0.30 m lies at -0.30 m after the export to PIO and loading it again, without a warning. Script: [plot_pio_sign.py](scripts/plot_pio_sign.py).

**Cause:** `conjugate_for_export` (`datasets/phase_conventions.py`) doesn't use `declared_time_sign`, which stands above it.

## 3. Held curves get a wrong sector name in files that store both ends of the circle (new today)

In a 0 to 360 file the sector from 350 to 10 degrees is named "Az 0 to 360 deg", in a -180 to 180 file the one from 170 to -170 "Az -180 to 180 deg". Held beside the curve of the whole circle, both are only "P50". Script: [plot_held_names.py](scripts/plot_held_names.py).

**Cause:** `0. <` in `sector_text` (`plotting/sweep_analysis.py`): the seam's own step is 0 there. The direction stored twice has to count once.

## 4. Mask Cut is refused or slow when two looks lie close together (new today)

| | now | this morning |
| --- | --- | --- |
| 0 to 20 by 0.5 degrees, then 20.001 to 40.001, 201 frequencies | refused, "needs about 7.5 GiB" | 1.1 s |
| The same from 20.01, 81 frequencies | 4.8 s | 0.7 s |
| Circle by 1 degree, 0.05 degree steps within 2 degrees of 90, Composite | 70 to 120 s | 2.9 s |

The levels are right. Two sweeps joined in GRIM can meet like that. Scripts: [isar_close_looks.py](scripts/isar_close_looks.py), [isar_join_cut.py](scripts/isar_join_cut.py), [isar_fine_part.py](scripts/isar_fine_part.py).

**Cause:** the single tiny step between two parts becomes the finest step in `_local_steps`, and the grid of the fit (`mask_operator.py`) grows with it. A single step isn't a part of the sweep: its looks can take the step of the parts beside it.

## Checked and right

150 random even sweeps (units, time signs, methods, missing looks) as this morning; 254 random uneven sweeps against exact sums; two and three passes, the seam, full circles, missing looks, 32-bit axes; Include and Exclude together give the original; scripts with files loaded twice, saved again and saved over their input; the warnings about phase centers; percentile bands under Hold; the Time Gate preview; the time for 1,000 looks by 500 frequencies.
