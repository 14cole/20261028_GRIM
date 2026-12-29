# UPD-241: the title of Waterfall's vertical cut is no longer cut off

Plotting session, commit `6ee78f96`, on top of `main` with UPD-239. Reviewed on 2026-12-29. The owner asked for this fix in that session.

**Result: right.** In windows narrower than about 1,150 pixels, the color bar covered the end of the title above the vertical cut ("frequency = 11.2381 G"). Now all titles of the plot get a little smaller there until the longest one fits.

## Checked

[`titles_apart.py`](titles_apart.py), at Matplotlib's normal letters: random Waterfall windows from 900 x 600 to 1,920 x 1,080 pixels, one to three datasets, every pair of axes, cuts beside and below at random places, a shared color bar, one each, or none. A title or label counts as wrong if it covers another title, a plot, a label or the edge by more than a pixel.

| | Before | Now |
|---|---|---|
| Normal letters, seed 1 | 8 of 87 windows wrong | 0 of 86 |
| Screen scaled to 150%, seed 2 | 7 of 65 windows wrong | 0 of 62 |
| Size of the titles, on average, seed 1 | 8.2 points | 8.0 points |

- Every wrong case before was a vertical cut beside a shared color bar.
- Titles below 7 points only appear in windows narrower than 1,050 pixels; the smallest have 5 points.
- A new plot in a window 1,163 pixels wide takes 0.65 instead of 0.41 s (measured by the session).

Complete tests on `main` with this update: Linux 120 of 120 files, 1,593 tests, 2,308 recorded results unchanged; Windows (Python 3.11.9) 106 of 106 test files, 14 of 14 probes, 5,774 random actions without an error; 781 random actions on the Plotting tab on Linux without an error.

Read completely: three product files, 10 changed lines. A plot counts as "beside" a title only if they share more than a point of height, so a letter's tail no longer makes the titles of two images needlessly small.

## Start

    QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 python -W ignore titles_apart.py CHECKOUT SEED SECONDS [OUT]
