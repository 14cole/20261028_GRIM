# UPD-134 and UPD-135: held curves of Phase residual A − B, and choices that stay

- **Versions:** `a7cb09f5` (UPD-134) and `b71338f4` (UPD-135), from the Plotting session. The owner approved their points, the session says.

**State: right, and merged into `main`: UPD-134 as a566e8bf, UPD-135 as 0a22ef08.**

## What is new

**UPD-134**

- With Hold, Phase residual A − B has a legend from the second curve on, and up to ten curves have different colors.
- If the curves differ in what is subtracted, each entry says it: "plate minus empty 2".

**UPD-135**

- Another Dataset A in Options keeps the channel, the azimuth and the elevation. Before, it changed to the file's first ones. If a file doesn't have them, it is drawn at the nearest place or with its first channel, and the line above the plot says so.
- Update keeps Dataset A and Reference B while they are selected in the table. Before, A went back to the first dataset each time.
- With Hold, another Reference B adds a curve. Before, it took the place of the curve with the same A.

## Checked

In the real window on Linux, and on Windows Server 2022 and 2025 ([on_windows.py](on_windows.py), [../UPD-135/on_windows.py](../UPD-135/on_windows.py)), there also at 150 percent:

| | Result |
| --- | --- |
| **UPD-134** ([residual_names.py](residual_names.py)): one to twelve held curves with the same or different datasets B. Each entry names the curve of its color, compared with the values in the files | Right |
| Long, short and unlike names; two to ten looks in three window sizes at 100, 125, 150 and 200 percent; markers; four themes; files and a slide | Right, apart from point 1 below |
| **UPD-135** ([../UPD-135/kept_choices.py](../UPD-135/kept_choices.py)): six files that differ in channels, units, azimuth numbering, steps and elevations. Each is Dataset A in every view of Phase Analysis and Polarization and in Measure. The drawn values are those of the right file, channel and direction, and the line above the plot says what is missing | Right |
| Channels and places chosen in Options, then another A, Update, another view, another page | Right |
| Datasets that leave the selection, come back, get another name or the same name, or are removed or replaced | Right |
| Random steps against a model of what should be shown, also while plots follow the lists by themselves | Right |
| Another B, A, channel or place with Hold: one curve for each, and the same again adds none | Right |
| All other pictures of the phase and Polarization views, compared with `main` before | The same, dot for dot |
| Time for another A and for Update, with two files of 3,601 azimuths and 401 frequencies | As before |

## For the next update

Four small points. [proposed.diff](proposed.diff) has a correction for the first two, tried on UPD-135.

1. **Held curves in Phase residual A − B in low windows:** the legend makes the plot narrower, and the title then runs into the top of the y label. With names such as "rocket run 1" and "empty range day 1", this happens in windows of 1100 x 700 and 1280 x 720 from three curves on, with longer names from two on. A Full HD screen at 150 percent has room for 1280 x 720. In 1366 x 768 and larger windows, and before UPD-134, it doesn't happen. ([title_label.py](title_label.py))
2. **A place that neither dataset has:** with 340 deg chosen, A is shown at 345 deg, and the line says "turn has no matching azimuth=345 deg cut", although nobody chose 345 deg. The sentence about A would explain it.
3. **Nothing in common:** if A and B have no common frequency (or azimuth, or elevation), Phase residual A − B is an empty plot, and only Results says "0 / 0" common samples. The line above the plot could say it. It was so before, too.
4. **Order of the words:** "rocket | azimuth=2 deg minus empty 1" reads as if the azimuth were subtracted. "rocket minus empty 1 | azimuth=2 deg" is clearer.

## Tests

UPD-134, on `main` 0a83b812:

- Linux: 94 of 94 files, 1,075 tests, one of them new. All 2,312 recorded results are the same as in `main` before.
- Windows: 80 of 80 test files and 14 of 14 probes. Random use: 7,204 actions without an error. My scripts on Windows Server 2022 and 2025: all 392 points right on each.

UPD-135, on UPD-134:

- Linux: 94 of 94 files, 1,077 tests, two of them new. All 2,312 recorded results are the same as in `main` before.
- Windows: 80 of 80 test files and 14 of 14 probes. Random use: 7,858 actions without an error. My scripts on Windows Server 2022 and 2025: all 654 points right on each.
