# UPD-128: Phase Analysis and Polarization follow the Legend button

- **First version:** `bdfa65e3`, one commit on top of UPD-127.

**State: right. It is merged together with UPD-127, which it is built on. One small addition is proposed.**

## What is new

With **Legend** off, Magnitude + phase, Frequency phase-slope fit and the three views of Polarization no longer bring the legend back.

## Checked

[legend_button.py](legend_button.py), in the real window, in all 11 views of the two pages, on Linux and on Windows 10 and 11, there also at 150 percent:

| | `main` | UPD-128 |
| --- | --- | --- |
| Legend off, then: Update, Grid, Hold, another axis, another view or page and back, another theme, another size of the window, an analysis in the background | Comes back in 5 of 11 views | Stays off in every view |
| Off and on again gives the same legends as before | Not in 4 views | Not in I/Q trajectory, as in `main` |
| Pictures of the views with the button on | | The same as in `main`, dot for dot, except the new gray edges of UPD-127 |
| Ordinary plots after each of the 11 views: azimuth (rectangular and polar), frequency, elevation sweep, compare | Every legend is there | Every legend is there |

## Proposed addition

In I/Q trajectory and in the linked panels of the other I/Q views, off and on again still gives a legend to panels that have none. The next Update takes it away. It is the same in `main`. Two lines in `GRIM_Backend/ui/iq_analysis.py` correct it. With them, every view is right, linked or not:

- in `_build`, after the axes are made: `for ax in self.axes: ax._grim_shows_legend = False`
- in `_add_legend`, before the button is read: `ax._grim_shows_legend = show`

## For later, not new

- In Magnitude + phase, Frequency phase-slope fit and Polarization the legend covers a large part of the curves. The I/Q views have theirs beside the plot since UPD-126.
- In Frequency phase-slope fit, the labels "Phase (deg)" and "Residual (deg)" run into each other in a window of 1500 x 900.
