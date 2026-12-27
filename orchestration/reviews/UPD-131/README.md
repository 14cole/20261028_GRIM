# UPD-131 to UPD-133: with Hold, both panels name the datasets

- **Versions:** `a15fbf0d` (UPD-131) and `ea3ade50` (UPD-132). The owner approved their points, the session says. `387157c2` (UPD-133) corrects what I found in them.

**State: right, and merged into `main`: UPD-131 and 132 as 760c4e91, together with UPD-129, and UPD-133 as 0a83b812.**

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
| Both views with long names and two to ten looks, in windows of 1100 x 700, 1280 x 720 and 1500 x 900, at 100, 125, 150 and 200 percent | Since UPD-133, no legend covers anything |
| Up to nine looks with three markers on each | Since UPD-133, nine colors |
| All other plots of Phase Analysis and Polarization, compared with `main` before ([compare_dots.py](compare_dots.py)) | The same, dot for dot |

## Found in UPD-131 and 132, and corrected in UPD-133

- **Frequency phase-slope fit with seven or more held looks:** the two legends overlapped in windows of 1100 x 700 and 1280 x 720, and at 150 percent also in one of 1500 x 900. The upper legend needed more than its share of the height there. Now they stand one below the other if they don't fit beside their panels.
- **Six or more held curves, and more markers than curves on a panel:** two curves got the same color, because the markers were counted as curves. Now only curves count.

The session took over the correction that I had tried, with one improvement: it also counts whether the legends are wider than the room beside the plot.

## For later

- In Phase residual A − B, held curves have no legend here, as before. UPD-134 adds one.

## Tests

UPD-133, on `main` 760c4e91:

- Linux: 94 of 94 files, 1,074 tests, two of them now with ten held looks. All 2,312 recorded results are the same as in `main` before.
- Windows: 80 of 80 test files and 14 of 14 probes. Random use: 7,100 actions without an error. My scripts on Windows Server 2022 and 2025: all 601 points right on each.

UPD-129, 131 and 132 together, on `main` aeed4cb4:

- Linux: 94 of 94 files, 1,074 tests. All 2,312 recorded results are the same as in `main` before. The five tests of the old Nose azimuth are gone with it.
- Windows: 80 of 80 test files and 14 of 14 probes. GHOST's folder alone is right. Random use: 7,322 actions without an error. My scripts on Windows Server 2022 and 2025: right, apart from the two legends that UPD-133 corrects.
