# UPD-130: the legends of Phase Analysis and Polarization stand beside their panels

- **Version:** `098a0bc4`, with a correction in `6839d271`. The owner approved both points, the session says.

**State: right, and merged into `main` as aeed4cb4, together with UPD-127 and UPD-128.**

## What is new

- In Magnitude + phase, Frequency phase-slope fit and the three views of Polarization, each legend stands beside its panel and covers no curve. The letters and the number of columns follow from the room and the length of the names.
- The labels of the two y axes no longer run into each other.

## Checked

[panel_legends.py](panel_legends.py), in the real window on Linux, and on Windows 10 and 11 ([on_windows.py](on_windows.py)), there also at 150 percent:

| | `main` | UPD-130 |
| --- | --- | --- |
| 20 plots with 152 curves: colors, lines, values, limits | | The same as in `main` |
| Each entry names the curve of its color, compared with the values in the file | | Yes |
| Names: short, long, alike at the start or the end, one long word, with `_` or `$`, 1 to 3 datasets | | 134 of 135 right. With three long names and 12 curves the legend touches the numbers of the axis |
| Windows from 1280 x 720 to 2560 x 1400 | | Right. With Hold and four channels at 1280 x 720 two legends touch, as the session says |
| Drag, zoom, themes, a color picked for a dataset, a click on an entry, a dataset removed, Hold off again | Legends cover curves, numbers and each other in all 5 views | Right in all 5 views |
| Exports as PNG, PDF and SVG, the picture for a slide | | Legends beside the panels there too, and the window stays as it was |
| One drawing | 76 to 130 ms | 79 to 124 ms, nothing is drawn at rest |
| Ordinary plots after each of the 11 views ([legend_button.py](../UPD-128/legend_button.py) `after`) | Every legend is there | Every legend is there |

## Found in the first version, and corrected in `6839d271`

With Hold over several azimuths, the entries of Polarization read "azimuth=0 … eg · HH" in place of "azimuth=0 deg · HH". Now the entries are right in every case, and the legends of four looks no longer cover the panels.

One new test expected the plot to grow by 15 percent without the legends. On Windows it grows by 14.9 percent, because letters take half the room there. `01f55a2a` compares with the width of the legend.

## For later, not new

- With Hold, the upper panel of Magnitude + phase has no legend, and its colors mean something else than those of the legend below: orange is the second dataset above, and the first dataset, unwrapped, below.
- Another **Dataset A** in the options goes back to the first azimuth, elevation, frequency and channel, even if both files have the look that was shown.
- With two azimuths and two elevations, or two datasets with two azimuths each, the legends of Polarization touch or cover part of the panels in small windows. The session names this limit.

## Tests

The three Plotting updates UPD-127, 128 and 130 were tested together, on `main` 460a9a27.

- Linux: 94 of 94 files, 1,063 tests, 12 of them new. All 2,312 recorded results are the same as in `main`.
- Windows: 80 of 80 test files and 14 of 14 probes. GHOST's folder alone is right. Random use: 9,012 actions without an error. The scripts of the three updates are right on Windows 10 and 11.
