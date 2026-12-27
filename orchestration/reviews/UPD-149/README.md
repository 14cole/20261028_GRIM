# UPD-149, 150 and 152: with Hold, the slider leaves the held curves alone

- **Versions:** `74ee3629`, `e47ca90c` and `fa121e20`, from the Plotting session. The owner approved them, the session says.

**State: right, and merged into `main` as [`bf1d9aa1`](https://github.com/14cole/20261028_GRIM/commit/bf1d9aa1449e4937e8d154b8972492578fa8df53), [`4f130a06`](https://github.com/14cole/20261028_GRIM/commit/4f130a06c7672aa7e43860d8af69c9906f8e1355) and [`a0f7670f`](https://github.com/14cole/20261028_GRIM/commit/a0f7670faa1755b034f104ea552c2b92883747c3).**

## What is new

With **Hold**, the slider replaces the curve that it added last, so that one can move a cut over held ones. Three things were wrong with that:

- **The slider removed held curves.** When it came to the place of a held curve, it took that curve for its own, and the next step removed it. In the example below, the cut at elevation 0 is held, and the slider goes to 10, 0 and 20 degrees. Now the held curve stays, and keeps its color.
- **Large cuts in Phase Analysis and Polarization.** GRIM calculates cuts with more than 25,000 samples in the background. There the slider did not take its last curve away, so one more was left at each step.
- **Colors.** The slider's curve had another color at each step, and regularly that of a held curve. Now it keeps one color that no held curve has, as long as there are at most ten curves.

![Above main, below this version, after the same three steps](held.png)

No calculation changes, and nothing changes without Hold or without the slider.

## Checked

In the real window on Linux and on Windows Server 2022 and 2025 ([held_slider.py](held_slider.py)). Each plot after a step is compared with the same cuts drawn by hand, both for cuts that are calculated directly and for cuts in the background:

| | Result |
| --- | --- |
| Azimuth (Rect), Azimuth (Polar), Frequency, Elevation Sweep and Sector Stats, with the slider over each other axis: 18 sweeps, 198 steps | The held curves stay, in their colors, and the slider has a color of its own |
| The phase views with curves: 52 sweeps, 572 steps | The same |
| The three Polarization views: 24 sweeps, 264 steps | The same |
| Percentile bands (PBP): 12 steps | The same |
| Random use of slider, **Play**, curves by hand, Hold, datasets, also while a step is still calculated: 1,600 actions on Linux and 1,800 on Windows | 0 faults |
| The same script on `main` before these updates | Finds the faults in all plots |

## For later

With one held curve, the two colors are blue and cyan, the two that are most alike among the ten. Olive as the slider's first color would differ more from blue.

Older, and the same before these updates: with Hold, the same percentile band plotted twice by hand stands twice in the legend. A curve plotted twice stands there once.

## Tests

- **Linux:** 94 of 94 files passed, 1,088 tests, 3 of them new. All 2,309 recorded results are as before.
- **Windows Server 2022:** 80 of 80 test files and 14 of 14 probes passed. Random use of all tabs, 8,849 actions on Windows Server 2022 and 2025: no error.
- The scripts of earlier reviews that this touches, with held curves, cleared plots, exported sweeps and the choices that views keep, were right again.
