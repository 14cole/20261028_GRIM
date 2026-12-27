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
| Off and on again gives the same legends as before | Not in 4 views | Yes, except the I/Q panels below |
| Pictures of the views with the button on | | The same as in `main`, dot for dot, except the new gray edges of UPD-127 |
| Ordinary plots after each of the 11 views: azimuth (rectangular and polar), frequency, elevation sweep, compare | Every legend is there | Every legend is there |

## Proposed addition

A single I/Q trajectory has no legend at first and gets one if the button is pressed off and on. That is intended, and `test_a_single_trajectory_has_one_on_request` checks it; my script counts it as wrong. The linked panels beside an I/Q view get one in the same way, which covers part of their curves until the next Update. It is the same in `main`. One line in `_build` of `GRIM_Backend/ui/iq_analysis.py`, after the axes are made, corrects it and keeps the legend on request:

```python
for ax in self.axes:
    ax._grim_shows_legend = ax is self.iq_axes     # The linked panels have none.
```

## For later, not new

- In Magnitude + phase, Frequency phase-slope fit and Polarization the legend covers a large part of the curves. The I/Q views have theirs beside the plot since UPD-126.
- In Frequency phase-slope fit, the labels "Phase (deg)" and "Residual (deg)" run into each other in a window of 1500 x 900.
