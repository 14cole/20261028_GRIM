# UPD-138, 140 and 141: phase and polarization views without a result

- **Versions:** `0242e313` (UPD-138), `3ed66134` (UPD-140) and `6641267f` (UPD-141), from the Plotting session. The owner approved them, the session says.

**State: right, and merged into `main` as 1f40a22f, ba301056 and bcc72ad4.**

## What is new

- **No old plot under "Analysis unavailable"** (UPD-138). Before, the plot of the datasets that were chosen earlier stayed on screen and could be taken for the result. Now the plot is cleared, and the message also stands in the status bar. With **Hold**, the curves of the same view stay.
- **"Analysis unavailable: …" and the error in the settings of Sector Stats can be read in every theme** (UPD-140). On Windows Classic they had a contrast of 1.6 and 2.9, and now have 4.6 and 5.4 ([more about such texts](../warning_colors/README.md)).
- **An empty plot says why it is empty** (UPD-140, 141). Phase residual A − B, I/Q overlay A / B and I/Q difference A − B say which dataset has no data or no phase at the common samples, for example "empty has no data at the common frequencies, so there is nothing to compare."
- With Hold, a phase residual without a curve no longer gets an entry in the legend.

No calculation changes.

## Found and corrected

| | |
| --- | --- |
| With Auto Scale off, limits of a plot from long ago came back after a view had been unavailable twice | Corrected in UPD-141 |
| A sweep over a step without a result went on, and its export ended as "complete", if the name of a dataset contained the word "updated" | Corrected in UPD-141 for these views, and in UPD-145 for every plot |

[proposed.diff](proposed.diff) was my trial. It also names a missing channel in plain words, as UPD-145 now does.

## Checked

In the real window on Linux, and on Windows Server 2022 and 2025 ([cleared_plot.py](cleared_plot.py), [empty_residual.py](../UPD-140/empty_residual.py), [iq_without_data.py](../UPD-141/iq_without_data.py), [on_windows.py](on_windows.py)). What should be said and drawn comes from the samples of the files, not from GRIM:

| | Result |
| --- | --- |
| Every view of Phase Analysis and Polarization, made unavailable in five ways, with and without Hold, and back | Right |
| Other plots before and afterward, their markers and limits, slider, Play, sweep export, the tools above the plot, themes and window sizes | Right |
| Phase residual A − B, I/Q overlay and I/Q difference for every pair of twelve files that lack data or phase at some or all samples: over frequency and azimuth, in a region, and for selected samples | Right: the sentence, the points and the curves |
| Random use of these views | 0 faults |
| 28 pictures of the phase and Polarization views, compared with `main` before | The same, dot for dot |

## For later

- **Exported sweeps of large cuts show the step before.** With more than 25,000 samples of all cuts together, the analysis is calculated in the background, and the export did not wait for it ([long_sweep.py](../UPD-141/long_sweep.py)). This is older than these updates. UPD-145 corrects it.

## Tests

On `main` 3cb0dc15, together with [UPD-142](../UPD-142/README.md):

- Linux: 94 of 94 files, 1,087 tests, seven of them new. All 2,312 recorded results are the same as in `main` before.
- Windows: 80 of 80 test files and 14 of 14 probes. Random use: 6,913 actions without an error. My scripts for these views: 1,760 points right on each of the two Windows versions, 0 wrong.
