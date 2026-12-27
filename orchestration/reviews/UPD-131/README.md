# UPD-131 and UPD-132: with Hold, both panels name the datasets

- **Versions:** `a15fbf0d` (UPD-131) and `ea3ade50` (UPD-132, on top of it). The owner approved the points, the session says.

**State: right, and merged into `main` as 760c4e91, together with UPD-129.**

## What is new

- With Hold, the upper panel of Magnitude + phase and the lower panel of Frequency phase-slope fit have a legend of their own, from the second dataset or look on.
- A curve has the color of its phase in the other panel. Before, orange was the second dataset in one panel, and a curve of the first dataset in the other one.
- Up to ten held curves have different colors, and one that is drawn again keeps its color.
- The two small panels that can be linked to an I/Q view no longer get a legend over their curves when the Legend button is switched off and on. One legend stays: it names the units where the two files have different ones.

## Checked

[held_colors.py](held_colors.py), in the real window on Linux, and on Windows Server 2022 and 2025 ([on_windows.py](on_windows.py)), there also at 150 percent:

| | Result |
| --- | --- |
| One to twelve held datasets and looks in both views: each entry names the curve of its color, compared with the values in the file, and that curve has the color of its phase | Right |
| A dataset drawn again, removed, or given a color of its own; markers; four themes | Right |
| Which panels have a legend, in all 6 views with 1 to 3 datasets, button off and on | Right |
| The panels linked to an I/Q view, with one and two units, with and without Hold | Right. In `main` before, all 12 cases got the unwanted legends |
| Magnitude + phase with long names and up to ten looks, in windows of 1100 x 700, 1280 x 720 and 1500 x 900 | No legend covers anything |
| Frequency phase-slope fit, the same | Right with up to six looks. With seven or more, the two legends can overlap, see below |
| All other plots of Phase Analysis and Polarization, compared with `main` before ([compare_dots.py](compare_dots.py)) | The same, dot for dot |

## For the next update

[proposed.diff](proposed.diff) holds a correction of both points as I tried it. With it, no legend covers anything in all these windows, at 100 and at 150 percent, and all other plots stay the same, dot for dot.

- **Frequency phase-slope fit with seven or more held looks:** the two legends overlap in windows of 1100 x 700 and 1280 x 720, and at 150 percent also in one of 1500 x 900. The upper legend needs more than its share of the height there. Both have room if the lower one starts below the upper one.
- **Six or more held curves, and more markers than curves on a panel:** two curves get the same color. The markers are counted as curves to find out which colors are free.
- In Phase residual A − B, held curves have no legend, as before. The session named this.

## Tests

UPD-129, 131 and 132 were tested together, on `main` aeed4cb4.

- Linux: 94 of 94 files, 1,074 tests. All 2,312 recorded results are the same as in `main` before. The five tests of the old Nose azimuth are gone with it.
- Windows: 80 of 80 test files and 14 of 14 probes. GHOST's folder alone is right. Random use: 7,322 actions without an error. My scripts on Windows Server 2022 and 2025: right, apart from the two legends named above.
