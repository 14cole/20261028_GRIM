# UPD-128: Phase Analysis and Polarization follow the Legend button

- **Version:** `bdfa65e3`.

**State: right, and merged into `main` as aeed4cb4, together with UPD-127 and UPD-130.**

## What is new

With **Legend** off, Magnitude + phase, Frequency phase-slope fit and the three views of Polarization no longer bring the legend back.

## Checked

[legend_button.py](legend_button.py), in the real window, in all 11 views of the two pages, on Linux and on Windows 10 and 11, there also at 150 percent:

| | `main` | UPD-128 |
| --- | --- | --- |
| Legend off, then: Update, Grid, Hold, another axis, another view or page and back, another theme, another size of the window, an analysis in the background | Comes back in 5 of 11 views | Stays off in every view |
| Off and on again gives the same legends as before | Not in 4 views | Yes, except the I/Q panels below |
| Pictures of the views with the button on | | The same as in `main`, dot for dot, except the new gray edges of UPD-127 |
| Ordinary plots after each of the 11 views: azimuth (rectangular and polar), frequency, elevation sweep, compare | Every legend is there | Every legend is there |

## For later: a legend in the linked I/Q panels

A single I/Q trajectory has no legend at first and gets one if the button is pressed off and on. That is intended, and `test_a_single_trajectory_has_one_on_request` checks it; my script counts it as wrong. The linked panels beside an I/Q view get one in the same way, which covers part of their curves until the next Update. It was the same before. One line in `_build` of `GRIM_Backend/ui/iq_analysis.py`, after the axes are made, corrects it and keeps the legend on request:

```python
for ax in self.axes:
    ax._grim_shows_legend = ax is self.iq_axes     # The linked panels have none.
```

## Tests

The three Plotting updates UPD-127, 128 and 130 were tested together, on `main` 460a9a27.

- Linux: 94 of 94 files, 1,063 tests, 12 of them new. All 2,312 recorded results are the same as in `main`.
- Windows: 80 of 80 test files and 14 of 14 probes. GHOST's folder alone is right. Random use: 9,012 actions without an error. The scripts of the three updates are right on Windows 10 and 11.
