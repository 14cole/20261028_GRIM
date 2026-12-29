# UPD-234 and UPD-236: what ISAR shows, look by look, and the rest of Codex's Plotting review

Commits `48fbd5c8` ([submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8199374395)) and `3ad079fc` ([submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8199642307)) of the Plotting session. Read completely and tested on `main` with UPD-233. **Right.**

| What | Before | Now | Script |
| --- | --- | --- | --- |
| 765 images of random sweeps with one target: false returns above -12 dB at places that GRIM shows | 41 | 30 | `shown_places.py` |
| The same: images in which the target is cut away or lost at the border | 5 | 0 | `shown_places.py` |
| ISAR, sweeps with several steps or gaps: least part of the supported area that is shown | 66% | 86% | `shown_places.py` |
| Composite: shown beyond what its looks support, eight usual sweeps, default method | 8 to 15% more | 0% | `composite_edges.py` |
| "95% of points within" in RF Compare is no such bound | 2,019 of 3,000 | 0 | `small_faults.py` |
| Weighted median of a distribution one level too high | 16 of 500 | 0 | `small_faults.py` |
| An average phase difference where the differences cancel | 1,453 of 3,000 | 0, now "not defined" | `small_faults.py` |
| Difference of two markers on a polar plot goes the long way around | 12 of 100 | 0 | `marker_way.py` |
| Azimuth vs. Downrange, irregular frequencies: strongest false return in 2,980 looks | -14.6 dB | -40.9 dB | `../UPD-233/range_profiles.py` |

- Levels stay the same: within 0.23 dB of the target with the default method.
- A Composite shows less at its edges than before: 91% of the plot instead of 100% for a sweep of +/-5 degrees, 65% instead of 76% for +/-30 degrees, both with 41 to 121 looks from 8 to 12 GHz. Inside, every value is the same; where a value changed, a look had shown a place there that it does not support (`composite_same_inside.py`).
- Sweeps in which some looks or frequencies are almost empty: no error in 360 images and 600 range plots (`sparse_looks.py`).

## Complete runs

| Where | Result |
| --- | --- |
| Linux | 120 of 120 files, 1,586 tests, 7 of them new. 2,299 recorded results as in `main`, 9 changed: the edge of Composite images, and extents by 0.01% |
| Windows (Python 3.11) | 106 of 106 test files, 14 of 14 probes; one of my own probes still calculated "95% of points within" the old way and was corrected |
| Random use of the window | Windows 3,651 actions, Linux 907 actions, no error |

## Corrected since: UPD-237 and UPD-238

Commits `abbc8ae5` ([submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8200811881)) and `dd2c7acc` ([submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8201382249)). Read completely. **Right.** The three points passed on from here:

| What | Before | Now | Script |
| --- | --- | --- | --- |
| Composite: share of the supported area that is shown, eight usual sweeps, three methods | 96 to 99.7% with the default method | 100%, and nothing beyond it | `composite_edges.py` |
| Composite with Accurate or Fast PFA, azimuth step changing within a look: target beside its place | up to 0.05 m | at most 0.01 m | `look_center.py` |
| Samples at only one azimuth or one frequency | "Points cannot contain NaN" | "Samples with phase are needed at two or more azimuths and two or more frequencies" | `odd_sweeps.py` |

In 2,325 more random images no target was lost and no level changed (`shown_places.py`), and in 60 almost empty sweeps with seven methods none was missing (`sparse_looks.py`).

UPD-238 adds one note to the status line if GRIM used the even steps behind a rounded sweep, for example "azimuths treated as even steps rounded to 0.1°"; the owner approved it in the Plotting session. `rounding_line.py`, 93 random sweeps stored exactly, with 32 bits or rounded, in GHz, MHz or Hz: 136 notes, every one with the right axis, unit and rounding, and none for a sweep that was not rounded. The 223 images compared are the same as without it.

## What stays

- As before, Fast PFA reads targets away from the center low in wide sweeps: 58 of 142 images by more than 3 dB, by up to 14 dB. Accurate PFA did so in 4 of 119 images, by up to 9 dB. The default method was within 0.2 dB in all of them.
- Few looks at irregular angles leave high false returns everywhere, also at supported places.
