# Sixth skeptical review: the updates of the tabs since UPD-221

2026-12-30. One reviewer looked for faults in UPD-222 to 239 without knowing my own results ([brief](../../sixth_round.md)). I repeated every finding on `main` with UPD-241 and tried a remedy for each. Nothing in GRIM was changed by it. Line numbers are those of `main` 030e6faf.

| | Finding | Since | For |
| --- | --- | --- | --- |
| 1 | The two files of a joint around a round body can get swapped, so the joint enters with the opposite sign | UPD-229, 231 | Assembly |
| 2 | ISAR and Azimuth vs. Downrange: an exact sweep with every tenth sample missing is treated as a rounded one | UPD-226 | Plotting |
| 3 | Range Cal: files with opposite time conventions are combined without a word | older | Plotting |
| 4 | A seam that ends at a door with rounded corners is refused as overlapping | UPD-229 | Assembly |
| 5 | A placement CSV edited by hand stops the build with an obscure message | UPD-225 | Assembly |
| 6 | Azimuth vs. Downrange: wrong message when only one frequency holds data | UPD-233 | Plotting |

**All six are corrected in `main` since December 30:** 1, 4 and 5 with [UPD-247](../../../reviews/UPD-247/README.md), 2, 3 and 6 with [UPD-246](../../../reviews/UPD-246/README.md).

The remedies are trials, not finished code: [`trial_assembly.diff`](scripts/trial_assembly.diff) for 1, 4 and 5, [`trial_plotting.diff`](scripts/trial_plotting.diff) for 2, 3 and 6.

## 1. The two files of a joint around a round body can get swapped

**What happens.** Drop the files of a round body with and without a joint together, and let GRIM find out which one has the gap. If the profiles are stored to 0.1 mm, GRIM takes the wrong one about half the time. The joint then enters the result as minus itself. In the window, [4 of 4 vehicles](scripts/f6c_in_the_panel.py) (1.0 to 2.8 m) were built that way, with levels off by up to 6.2 dB. The only hint is one of several things to check, "Gap 'Gap' is already in the shape of the body". With other files as the body, the build is refused for a wrong reason.

How often, in 120 random pairs ([script](scripts/rounded_pairs.py), 0.5 to 5 m, 30 to 120 points on the nose):

| Profiles stored | exactly or to 0.01 mm, 0.0001 in | to 0.001 in | to 0.1 mm | to 0.01 in or 1 mm |
| --- | --- | --- | --- | --- |
| Taken for the wrong file | 0 | 15 | 55 | 59 |

**Cause** (`assembly/calculation/ring_gaps.py`, `gap_places`). GRIM looks for corners that only one of the two outlines has. Rounding moves each stored point by up to 0.7 of the last decimal, so the smooth nose gets small corners of its own, in both files. They count as shallow gaps, and the file with more of them wins.

**Trial.** Where more than three places differ, find the last decimal that the points were stored with, and leave out what is not deeper than 1.5 to 2 of its units. 1,120 random pairs in seven roundings: one gap found in each, none swapped. The reviewer's four vehicles come out right, 0.0 dB off. Random gaps, grooves and steps in exact profiles are recognized as before or slightly better ([`gap_outlines.py`](../../../reviews/UPD-229/gap_outlines.py), three seeds: 10, 25 and 28 wrong of about 280 each, before 12, 27 and 30).

## 2. An exact sweep with every tenth sample missing is treated as a rounded one

**What happens.** An example is a file with 8 to 12 GHz in 10 MHz steps that lacks the multiples of 100 MHz. GRIM takes the larger steps for rounding and moves the samples to even steps. The plot then says "frequencies treated as even steps rounded to 0.01 GHz", which is wrong. One target of 0 dBsm ([script](scripts/f1_regular_missing.py)):

| Sweep and place of the target | Level, `main` | False return, `main` | With the trial |
| --- | --- | --- | --- |
| The one above, 3.75 m from the center | -0.92 dB | -11.0 dB | -0.04, -19.7 dB |
| The same, 6.00 m | **-2.46 dB** | **-6.5 dB** | -0.01, -19.7 dB |
| The same in Azimuth vs. Downrange, 6.00 m | -2.39 dB | -5.9 dB | -0.01, -45.9 dB |
| ±30° in 0.5° steps without the multiples of 5°, coherent, 0.66 m | -2.19 dB | -17.6 dB | -0.01, -22.5 dB |
| The same as Composite, 0.66 m | -1.87 dB | -11.1 dB | -0.06, -18.7 dB |

**Cause** (`isar/support.py`, `_regular_sweep` and `_even_sweep`). Rounding a step of 1.1 units gives nine steps of one unit and one of two, the same pattern as a missing sample. The difference is where the pattern begins. A sweep that was rounded starts or ends at a number that rounding didn't change, so there are half as many samples before its first or after its last larger step.

**Trial.** `_lacks_every_nth` asks for that, but only if all larger steps are equally far apart. How many exact sweeps with regular holes are still moved ([script](scripts/regular_holes.py), 300 each):

| Every n-th sample missing, n = | 3 to 9 | 10 to 14 | 15 to 24 | 25 to 60 |
| --- | --- | --- | --- | --- |
| `main` | 286 | 300 | 300 | 300 |
| Trial | 138 | 83 | 52 | 20 |

What is left begins in the middle between two holes. Nothing in the numbers tells such a sweep from a rounded one. Rounded sweeps are recognized as before (300 of 300), and 2,500 random sweeps of UPD-218's script give the same numbers.

**The price.** A sector cut out of a rounded sweep is recognized a little less often, 251 to 300 of 300 instead of all. GRIM decides on the selected angles and frequencies, so a selection is such a sector. Deciding on the file's whole axis would avoid that, because the whole sweep usually starts at a round number.

## 3. Range Cal: opposite time conventions are combined without a word

**What happens.** GRIM refuses to add or subtract an exp(+jwt) file and an exp(-jwt) file. It doesn't if the text with the sign also holds "unspecified", "unknown" or "arbitrary". GRIM's own Range Cal writes such a text if the exact reference names no phase center: `exact reference=<unspecified phase center>; … exp(+j*omega*t)`. Subtracting a support stored with exp(-jwt) from such a calibrated file runs, and the target of 0 dBsm reads -28.9 to +9.5 dBsm ([script](scripts/f4_unnamed_reference.py)).

**Cause** (`datasets/metadata.py`, lines 198 to 236). `_metadata_placeholder` marks the whole text as a placeholder, and the check of the time signs reads only what isn't one.

**Trial.** The check of the time signs reads these texts too. All six cases are refused with the usual message.

## 4. A seam that ends at a door with rounded corners is refused

**What happens.** A seam comes in along the line of a door's straight edge and ends where that edge begins. Nothing is drawn twice. GRIM still refuses the build, "Lines seam and door overlap for 0.379 in", because the door's rounded corner stays close to the seam for a while ([script](scripts/f7_rounded_corner.py): corner radii of 25 to 200 mm drawn in 18 or 45 pieces).

**Cause** (`assembly/calculation/mirrored_placements.py`, `shared_stretch`). A stretch counts as shared where two lines run within 0.0001 of the vehicle's size beside each other. A corner of radius r does so for the square root of 2·r times that distance, which is longer than what GRIM lets pass.

**Trial.** Only where a pair would be refused, look at how the lines part. If one leaves the other without either ending there, take off what a smooth curve stays beside the other. The distance that it takes to get up to 2 mm away tells how much that is. Random seams, doors and panels on flat and round skins ([script](scripts/door_corners.py)):

| | `main` | Trial |
| --- | --- | --- |
| Seam ends where the straight edge begins: refused | 441 of 580 | 90 of 2,067 |
| Seam ends before the door: refused | 4 of 560 | 0 of 2,098 |
| Seam runs on along the edge: missed | none | 80 of about 1,980, the longest 0.38 in |
| Two panels with a common edge, straight or curved: missed | none | none |

The random lines of [UPD-229's script](../../../reviews/UPD-229/overlaps_random.py) are refused and accepted as in `main` (two seeds, about 31,000 cases). Lines that cross at 1 to 8 degrees are no longer refused.

## 5. A placement CSV edited by hand stops the build with an obscure message

A space after each comma gives `KeyError: ' seam'`, a last line that holds one space `ValueError: not enough values to unpack (expected at least 2, got 1)` ([script](scripts/v1.py)). The build itself reads both files. **Cause:** `_placements` in `assembly/built_from.py` reads the file in a way of its own. **Trial:** it reads the cells like `_csv_rows` in `calculation/workflow.py`. All four files build.

## 6. Azimuth vs. Downrange: wrong message for data at one frequency

If only one frequency holds data, the message is "window shape cannot be larger than input array shape" instead of "No azimuth row has finite, supported phase history for range processing." ([script](scripts/b1.py)). **Cause:** `_spacing_table` in `isar/support.py` looks at the steps between frequencies when there is only one. **Trial:** `az_vs_range_mode.py` gives its usual message if fewer than two frequencies hold data.

## A trade-off to know

Azimuth vs. Downrange with single frequencies missing from the file ([script](scripts/f3_missing_frequency.py)): since UPD-233 targets near the center show higher false returns, for example -19.3 instead of -31.5 dB for 2 to 18 GHz in 500 MHz steps without 6.5 and 12 GHz. In exchange the levels far out are right, where they could be up to 19 dB too low before. A plain weighted sum gives the same.

## Not confirmed, or left as it is

- Two passes with a third of a step between them look like one rounded sweep. So do a few coarse steps joined to a fine sweep and stored in few digits.
- A part file with both 0° and 360° is refused if its two ends differ by more than 1%. That is deliberate.
- "The vehicle has changed since this build." compares the cells of a CSV as text, so 1.0 and 1 differ.
- Some spellings of the time convention aren't read. None of 65 texts was read with the wrong sign.

## Checked by the reviewer and found right

ISAR: 1,474 random sweeps, 1,390 with rounded axes, 735 with other units, windows, flips and scenes, 44 with 0 and 360 degrees stored twice. Azimuth vs. Downrange: 4,328 profiles, at most 0.4 dB off (before up to 5). 464 Mask Cuts, 54,000 Waterfall averages, 126 cuts for Measure, about 1,090 distribution curves, 27,514 random calibrations, 51 stacks in FREDDY's tolerance search. PPT's question before closing, FREDDY's notices and the copies of a vehicle were only read.

## Start

    export PYTHON=python            # a Python with PySide6, NumPy, SciPy and Matplotlib
    scripts/run.sh CHECKOUT f1_regular_missing.py
    scripts/run.sh CHECKOUT f6c_in_the_panel.py
    python scripts/rounded_pairs.py CHECKOUT SEED COUNT
    python scripts/regular_holes.py CHECKOUT SEED COUNT
    python scripts/door_corners.py CHECKOUT SEED SECONDS
