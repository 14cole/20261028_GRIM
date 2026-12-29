# Fifth review, ISAR, Range Cal, PPT and FREDDY (UPD-214 and 218 to 221)

An independent reviewer compared `main` 77ac60b6 with 400f3d1b, the version before these five updates. I repeated every finding.

**In short:** the updates do what they were built for. One fault is new, in FREDDY's Verify candidates. Four more are as old as the version before, two of them matter for measured files with rounded positions or an unusual time convention.

## 1. FREDDY: Verify candidates can pass a design that Inverse Design has shown to fail (new)

With nine or more tolerances by layer, the two pages can disagree ([script](scripts/tabs/f_verify.py)):

| Design | Limit | Inverse Design, worst reflection | Verify, by refinement level | Verify's margin |
| --- | --- | --- | --- | --- |
| 9 tolerances | -13 dB | -12.88 dB, fails | -12.88, -13.53, -13.53 | **+0.53 dB, passes** |
| 12 tolerances | -15 dB | -14.77 dB, fails | -15.29, -15.29, -15.29 | **+0.29 dB, passes, "stable"** |

Inverse Design is right: [my own field solver](scripts/tabs/verify_truth.py) gives the same two levels at places inside the tolerances. In 123 random absorbers with 9 to 15 tolerances Verify was more than 0.1 dB too low in 5 and more than 0.5 dB in 2. With up to eight tolerances there was no difference. Before UPD-221 both pages were further off (Verify -14.66 and -16.02 dB for these two).

**Causes** (`robust_design.py`): the result is that of the last refinement level, even if a coarser one found a higher value. And `search_worst` climbs only from the local peaks of the cases, while Inverse Design climbs at every frequency and angle for the designs it lists.

**Trial:** [climbing at every frequency and angle](scripts/tabs/f_verify_all.py) gives -12.88 and -14.77 dB on every level and at all four settings. It takes [1.4 to 1.8 times as long](scripts/tabs/verify_times.py), 3.6 instead of 2.0 s for 12 tolerances and 33 frequencies. The highest value of all levels should be the result either way.

## 2. ISAR: some rounded sweeps stay uncorrected (as before UPD-218)

An even sweep whose step is just above a whole number of units of the last stored decimal, by up to about 0.1 unit, isn't recognized as rounded ([scan](scripts/tabs/rounded_steps.py)). Examples, strongest false return below one target that stands a fifth of the image's half width off its center:

| Sweep | exact positions | stored positions |
| --- | --- | --- |
| Steps of 0.105 to 0.11 degrees stored with one decimal | -49 dB | **-15 dB** |
| Steps of 0.205 to 0.21 degrees stored with one decimal | -49 dB | -21 dB |
| Steps of 1.05 to 1.10 MHz stored in whole MHz | -45 dB | **-14 dB** |
| 8.2 to 12.4 GHz with 2,048 points stored in whole MHz | -33 dB | -22 dB, and -17 dB for a target 15 m out |

**Cause:** `_rounding_units` in `isar/support.py` takes a single larger step within ten for a missing sample. A missing sample doubles the step. So from two units on, one larger step within ten can only be rounding. **Trial:** letting it count from two units on corrects all of them but those between 1 and 1.1 units. There, larger steps at regular distances over the whole sweep would tell rounding from missing samples. One odd step in a whole sweep can also be the joint of two exact runs and should stay as it is.

## 3. Range Cal: an unrecognized negative time convention counts as exp(+jwt) (as before UPD-219)

`exp(-jwt)` and `exp(-iwt)` are refused, as they should be. `e^{-jwt}`, `e^(-jwt)`, `exp(-j2*pi*f*t)` and `physics` run without a word, and the offset goes the wrong way: every return is 0.8 m off for an offset of 0.4 m ([script](scripts/tabs/t_rc.py)). PIO and PTM export refuse such files with "unrecognized time_convention". Range Cal should too.

## 4. Two readers of the same declaration (as before)

`canonical_time_convention` (`metadata.py`) and `declared_time_sign` (`phase_conventions.py`) read the same field differently:
- `exp(−jwt)` with a typographic minus: ISAR and Range Cal read it, PIO, PTM and Coherent add or subtract refuse it ([script](scripts/tabs/t_mix.py)).
- `exp(-jwt)` declared only in `phase_reference`: ISAR, Range Cal and the exports honor it. Coherent subtraction from an `exp(+jwt)` file runs without a warning and leaves up to +6 dBsm of two identical 0 dBsm targets ([script](scripts/tabs/t_warn.py)).

One reader for all would settle both.

## 5. Smaller points

- **ISAR, exact files (new):** three passes of which one is missing are taken for a rounded sweep. A target near the edge of the image loses up to 0.9 dB ([script](scripts/tabs/i_third.py)), and its position stays.
- **ISAR, Fast and Accurate only (new):** a rounded sweep with a finer part in the middle can lose its three times coarser parts, 67% of the grid instead of 61% has no data ([script](scripts/tabs/i_parts.py)). The recommended method isn't affected.
- **Az vs Range** doesn't use the correction of rounded positions: 256 points from 8 to 12 GHz with two decimals show a false return at -11 dB, ISAR of the same file at -44 ([script](scripts/tabs/r_range.py)). As before.
- **Azimuths stored with 32 bits beyond about 60 degrees:** one missing look in a rounded sweep splits the image in two in 2 to 4% of random sweeps ([script](scripts/tabs/s_split2.py)). `missing_steps` gets only the steps and can't know how large the azimuths are. As before.

## An addition the owner approved: ISAR samples weighted by their spacing

Backprojection counts every sample alike, and its window goes by the number of a sample instead of its place. In a sweep with mixed steps the finer part weighs more, and a false return stands beside a strong target. My trial (in memory, [script](scripts/tabs/weighted_samples.py)) multiplies every sample by half the way between its neighbors and takes the window at its place. Two targets of 0 and -10 dBsm, strongest return anywhere else:

| Sweep | as built | weighted |
| --- | --- | --- |
| Even, 0.1 degrees and 10 MHz | -53.5 dB | -53.5 dB, the same image to the last bit |
| Frequency steps five times finer from 9 to 9.4 of 9 to 11 GHz | **-12.8 dB** | -53.5 dB |
| Frequency steps five times finer in the middle | -15.5 dB | -53.6 dB |
| Azimuth 0.1 degrees within 2 degrees, 0.3 outside | -27.4 dB | -36.6 dB |
| Azimuth 0.05 degrees within 2 degrees, 0.25 outside | -28.3 dB | -39.2 dB |
| Azimuth 0.1 degrees on one half, 0.2 on the other | -33.8 dB | -43.4 dB |
| Composite, 0.25 degrees with a sector of 0.05 | -20.0 dB | -33.8 dB |
| Three looks missing, or steps that vary by 20% | -27.4, -27.8 dB | -27.4, -28.0 dB |

Both targets keep their level within 0.03 dB. A gap counts as the smaller step beside it, so the looks at its ends don't weigh more. Noise rises a little in such sweeps, because the samples no longer count alike.

## Right (the reviewer's results, not repeated)

- **ISAR:** 229 random rounded sweeps, median difference from the exact image 0.05% of the peak (0.6% before); 58 harder ones, descending, across 360, with NaN or 32 bits, at most 6% (30% before). Gaps, uneven sweeps and repeated looks in exact files give the same image as before. Mask Cut works on rounded files as on exact ones.
- **FREDDY:** one shared scale, 2,700 points, one missed by 0.02 dB. Tolerances of up to 90%: 18 of 2,526 points missed by more than 0.02 dB. Every reported value is really reached. Impedance, Off Angle and Inverse Design agree on 246 stacks.
- **PPT:** 240 sector statistics as my own calculation, 11 kinds of plots, datasets renamed, removed or replaced, titles, failed exports. The Image Imprinter against a model of its own: 1,335 refused batches with the right message.

**Not checked:** PowerPoint itself, Windows, FREDDY's directional layers and Material Mix, Assembly's and GHOST's own readers of the time convention.

The scripts start with `PYTHON=… scripts/tabs/run.sh CHECKOUT SCRIPT [ARGS]`. `rounded_steps.py`, `verify_truth.py` and `verify_times.py` take the CHECKOUT once more as their first argument.
