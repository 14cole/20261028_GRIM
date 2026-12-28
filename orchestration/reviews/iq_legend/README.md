# The I/Q views stand still for minutes when runs are almost equal

- **Found by:** random use on Windows, seed 6624, twice at the same place.
- **Version:** `main` a0f7670f, and every version since the legend moved beside the plot (UPD-126). It is in no open update.

**State: cause found, a tried correction is there. It goes to the Plotting session.**

## What happens

**Phase Analysis → I/Q repeated runs** or **I/Q overlay A / B** with datasets that are equal to about 11 digits, such as a file and a copy of
it that was calculated again, or a run and what is left of it after Align. GRIM stands still for as long as it draws, without a word:

| How far the runs are apart, as a part of the field | I/Q repeated runs | I/Q overlay A / B |
|---|---|---|
| 1e-3 | 0.1 s | 0.2 s |
| 1e-9 | 1.6 s | 1.5 s |
| 1e-11 | 20 s | 16 s |
| 1e-12 and less | not drawn after 40 s | not drawn after 40 s |

Every later drawing takes as long again: another window height, a theme, a drag. One dataset alone is not affected.

## Why

`_LegendBesideLayout` moves the legend beside the plot, but `_add_legend` gives it no `loc`. So Matplotlib first looks for the best place
inside the plot (`Legend._find_best_position`), and does so each time the size of the legend is asked for. For that it follows every curve
of the plot, and the dotted guide circles, too. Around runs that are almost equal the axes are tiny, and the circles, whose center is 0, have
a radius of 1e13 pixels and more. Following them takes minutes, for a place that is thrown away.

UPD-109 cured the same for drawing the circles.

## A tried correction

[`proposed.diff`](proposed.diff), three lines in `ui/iq_analysis.py`: the I/Q plot's legend gets a fixed `loc`, as the layout moves it anyway.

| | Result |
|---|---|
| Runs that are 1e-3 to 1e-14 apart, and equal ([`almost_equal.py`](almost_equal.py)) | drawn in 0.1 to 0.2 s |
| The Legend button, linked panels, a saved picture, a theme, drags of the plot and of the legend, zoom, another height, Hold (`MORE=1`) | 0.8 s at most |
| 233 pictures of all I/Q views: linked or not, scalings, 1 to 6 datasets, three heights, Legend, Hold, three themes ([`same_pictures.py`](same_pictures.py)) | not one dot differs from `main` |

A test could draw both views with runs 1e-13 apart while `Legend._find_best_position` raises an error: then it doesn't depend on the time.
