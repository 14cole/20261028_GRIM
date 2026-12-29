# UPD-233: Mask Cut, Az. vs D.R., the closing look, Measure and the Waterfall mean

The first half of the confirmed findings of [Codex's Plotting review](../../cross_review/results/plotting_codex/README.md): P1, P3, P4, P5 and P6. "Before" is `main` bd952868.

| What | Check | Before | Now |
|---|---|---|---|
| **P1, Mask Cut:** a mask around the whole plot kept targets that lie beyond the plot | A target at 1.0 by 0.6 m, a mask around a plot that goes to 0.6 or 0.4 m, Include ([`crop_mask.py`](../../cross_review/results/plotting_codex/scripts/crop_mask.py)) | 0 dB, as if it were inside | -81 and -53 dB |
| **P3, Az. vs D.R.:** sweeps with unequal frequency steps | Random sweeps with one target ([`range_profiles.py`](range_profiles.py)): two or three steps, two bands with a gap, growing steps | Target up to 4.5 dB low | At most 0.15 dB low |
| **P4, ISAR and Composite:** 0 and 360 degrees both stored | 183 random images of whole turns and sectors, against the sweep that stores each direction once ([`closing_look.py`](closing_look.py)) | 32 of 85 differ | All the same |
| **P5, Measure:** crossings and widths across parts that are not joined | 306 random sweeps in the window: crossings, peak, width, place of the marker ([`measure_random.py`](measure_random.py)) | 15 of 142 wrong | All right |
| **P6, Waterfall:** mean over azimuth with 0 and 360 stored | 8,429 random means, also in recorded scripts ([`waterfall_means.py`](waterfall_means.py)) | 1,917 of 9,002 wrong | Right |

Sweeps with even steps keep their Az. vs D.R. image to the last bit: 13,460 looks, also with samples or a block missing. Each azimuth is now shown only as far as its own steps support; before, a joined file showed some looks up to 4 times farther, with false returns there.

**What stays:** Az. vs D.R. of sweeps whose steps are irregular around even ones shows stronger false returns than before, because the samples are now summed as they are: with frequencies off by up to 10% of a step, -25 to -32 dB instead of -31 to -54 dB.
Such sweeps are rare: files with rounded frequencies are evened out since UPD-226. A remedy that is better than both ways ([`even_steps_trial.py`](even_steps_trial.py)) is with the Plotting session.

**Complete runs:** Linux 120 of 120 files with 1,579 tests, 9 of them new, and all 2,308 recorded results as before; Windows 106 of 106 test files and 14 of 14 probes; random use of the window without an error (2,419 actions on Linux, 3,452 on Windows). Merged as bfa2e89b. The remedy for irregular steps came with UPD-236 ([review](../UPD-234/README.md)).
