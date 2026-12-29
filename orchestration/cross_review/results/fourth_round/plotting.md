# ISAR, Plotting, PPT and export: what the fourth review found

Checked: `main` `2291f6ef` with UPD-212 and UPD-213 (tree `63c376d5`), and `fa0381ab`, `1fbbfe8a`, `c01fce49` for comparison. All five faults are older than UPD-205 to 213. None speaks against UPD-213.

## 1. Rounded steps: the image and Mask Cut still use the rounded positions, so false targets appear in the area that GRIM calls unambiguous

One target of 0 dBsm, samples calculated at the true even positions, the file holds the rounded ones:

| File | Shown area | Strongest false target | With the true positions |
| --- | --- | --- | --- |
| 25 MHz steps, GHz with 2 decimals (8.03, 8.05, 8.08 …), target at +0.30 m | ±3.00 m | **−11.4 dB at −2.70 m** | −29.9 dB |
| 15 MHz steps, GHz with 2 decimals, target at +0.50 m | ±4.98 m | **−7.7 dB at −4.50 m** | −27.5 dB |
| 0.15° steps, 1 decimal, target at +0.55 m | ±2.73 m | **−12.1 dB at −2.39 m** | −41.9 dB |
| 1/3° steps, 1 decimal, target at +0.25 m | ±1.26 m | **−15.7 dB at +1.12 m** | −54.0 dB |

- It was the same in `c01fce49`. UPD-206 had cut the shown area in half for such files, UPD-210 brought the right area back.
- Cause: `isar/support.py _without_rounding` finds the even sweep, but only the shown area uses it. `backprojection.form_band` and Mask Cut (`mask_operator.PolarFit`) take the stored positions, whose errors of a quarter unit alternate.
- Tried by the reviewer and repeated by me (`trial.py`): image and cut at the even sweep that fits the stored positions best. The false target falls from −12.4 to −62.3 dB (25 MHz), −12.1 to −43.7 dB (0.15°), −18.3 to −58.8 dB (1/3°). What Exclude leaves of the target falls from −19.6 to −22.8, −16.9 to −24.0 and −18.9 to −21.5 dB, which is the value of the exact file.
- What it costs if the uneven positions are the true ones (`truly_uneven.py`): the image still gets better (−10.5 → −24.4, −10.1 → −26.1, −18.6 → −25.5 dB); what Exclude leaves gets worse (−22.8 → −20.4, −23.9 → −18.4, −22.0 → −18.7 dB).
- The axes of files that Mask Cut writes should stay the stored ones.

## 2. One missing look splits a rounded even sweep into two images

41 looks of 0.25° from 7.05°, stored with `np.round(…, 1)`, the look at 9.3° missing (`window4.py`): two images with a nominal resolution of 0.409 and 0.111 m instead of one with 0.082 m. With the true azimuths GRIM shows one image. The guide says that single missing looks change nothing.

- 58 of 234 inner looks at 0.25°, 73 to 85 of 394 at 0.15°, 21 or 22 of 165 at 0.35° (`one_missing.py`).
- Cause: `support.missing_steps` compares the raw steps. Beside steps of 0.2 the double step reads 0.6, which is more than 2.5 times as much.
- Where rounding explains the steps around it, their mean is the usual step, and a gap is one that is still too long with one unit of rounding taken off. A plain margin, the spread of the neighbors (`gapfix.py`), mends 0.25° and 0.35° but not 0.15°.

## 3. Two joined runs with rounded azimuths get twice the right area

Two runs over the same sector, the second 0.1° later, stored with one decimal (`two_runs.py`, `passes.py`, `window3.py`): 0.75° shows ±1.10 instead of ±0.55 m, with the target repeated at −2.6 dB; 1/3° shows ±2.46 instead of ±1.23 m, repeated at −10.0 dB. With the true azimuths GRIM shows the right area.

- Cause: `_local_steps` wants every second step equal within 10% of the mean step, which rounding breaks.
- Tried (`passfix.py`): if one even sweep does not explain the positions, see whether every second or third look is a rounded even sweep of its own, not half a step apart. 1,375 of 1,375 such files wrong today, 0 with it; 0 of 4,000 even sweeps misread.
- Known and not a fault: stored steps that are whole multiples of the unit (0, 0.2, 0.5, 0.7) can't be told from one even sweep.

## 4. The name of a held sector that starts at the seam

A 0 to 360 file, 0 to 10 and the stored 360 selected, median, Hold (`held.py`): the legend says "Az 0 to 360 deg". Right is 0 to 10. −180 to −170 with the stored 180 reads "−180 to 180". Cause: `sweep_analysis.sector_text` takes the ends before the direction that is stored twice is dropped. A selection that goes all the way around should keep "0 to 360".

## 5. A file that says `exp(-iwt)` is read as if it said nothing

`metadata.canonical_time_convention` and `phase_conventions.declared_time_sign` know only `j`. With `exp(-iwt)`, `exp(-i*omega*t)` or `-iwt` the image is formed unconjugated: the target at (+0.40, +0.70) m stands at (−0.40, −0.70) (`convention.py`). The status line says that the convention was assumed. `i` and `j` mean the same here.

Range Cal has a copy of this search of its own (`datasets/calibration.py`): it refuses a file with `exp(-jwt)`, but calibrates one with `exp(-iwt)` without a word, and a target at 0.50 m comes out at 0.10 m (`convention_range_cal.py`; found while repeating this one).

## Checked and right

- Steps in azimuth: 0 of 1,094 rounded sweeps wrong (before UPD-206/210: 118); with 1 to 20% jitter 0 of 2,668 (before 106). Frequencies in GHz, MHz and Hz, 32 bits, notches, two joined bands: 0 of 8,402 (before 202).
- Sectors: 0 of 6,743; Composite looks: 0 of 7,371 (before 55).
- 58 images and cuts of random sweeps and whole circles in any stored order: every target in its place, Include plus Exclude gives the samples back.
- Joined runs 0.0005 to 0.05° apart: 403 cuts, none refused, at most 0.8 s.
- PIO and PTM: 14 declarations, every file gives the same image as its source, contradictory ones are refused.
- PPT: 969 random sets of files, 2,083 curves for each statistic, 0 wrong (before up to 81 of 2,198).

Not confirmed: a PPT azimuth curve that seems to lose a valid look at 180 where the closed file lacks −180 (one case). Known and left: exact sweeps of 12 to 20 looks with two or three single looks missing read a step 25 to 45% too coarse, so the shown area is too small.
