# UPD-137: phase views say when datasets A and B have no common sample

- **Version:** `73be1767`, from the Plotting session. The owner approved it, the session says.

**State: right, and merged into `main` as 66b4e975.**

## What is new

Phase residual A − B, I/Q overlay A / B and I/Q difference A − B compare two datasets at the samples that both have. Nothing is interpolated.

- **None in common**, such as frequencies of 8.0, 8.2 GHz and 8.1, 8.3 GHz: the line above the plot says "base and between have no common frequency, so there is nothing to compare." Before, Phase residual A − B was an empty plot without a word, and the I/Q views said "The selected cut contains no finite coordinates."
- **None among the samples selected in Parameters, or in the region:** the line says that, too.
- Only the words are new. No plot and no number changes.

## Checked

In the real window on Linux, and on Windows Server 2022 and 2025 ([nothing_common.py](nothing_common.py), [on_windows.py](on_windows.py)). What should be said comes from the coordinates of the files alone:

| | Result |
| --- | --- |
| Every pair of files on the frequency, azimuth and elevation axis, in the three views, with all samples and with regions: other steps, other ranges, MHz, radians, azimuths numbered from -180 or from -355 deg | 342 right, 0 wrong |
| The same with one, four and every second sample of A selected in Parameters | 468 right, 0 wrong |
| Held curves stay when a dataset B has nothing in common. The sentence goes away with a dataset B that has something | Right |
| Long names in a window of 1100 x 700, in all four themes: the sentence wraps, and nothing is cut off | Right |
| Datasets, channels and places that were chosen stay ([kept_choices.py](../UPD-135/kept_choices.py)) | Right |
| 28 pictures of the phase and Polarization views, compared with `main` before | The same, dot for dot |

## For later

- **The plot from before stays** below "Analysis unavailable: …". For example, I/Q overlay still shows the last two datasets while the line says that the chosen ones have nothing in common. This is older. The session asks the owner about it.
- **"Analysis unavailable: …" is hard to read on Windows Classic**, see [the page about such texts](../warning_colors/README.md).
- **Trifles:** with Hold, a dataset B with nothing in common gets an entry in the legend, but no curve. And if the common samples have no data in one of the files, the plot is empty, and only Results says "6 / 0" common and usable samples.

## Tests

On `main` f5fb850f:

- Linux: 94 of 94 files, 1,079 tests, one of them new. All 2,312 recorded results are the same as in `main` before.
- Windows: 80 of 80 test files and 14 of 14 probes. Random use: 9,815 actions without an error. My scripts on Windows Server 2022 and 2025: all 927 points right on each.
