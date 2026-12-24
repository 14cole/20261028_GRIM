# Review of UPD-001, PPT

Commit 3284cd3e on `claude/friendly-knuth-08ztft`. Two independent reviews, 2026-12-24.

**Result: merged into `main` as ead17e05, with the corrections of commit 6b00a8f0.** The corrections were checked
point by point with the scripts below. All seven faults are gone, the counts in the notices match plain counting on
1,252 random overlays, and both canvases keep the right name in every order of switching (`both_canvases.py`). All 27
test files pass on Windows, and so do the 12 area checks that pass on `main`.

The first version was sent back because one fault put a wrong name on a picture. The rest of the update was sound: no
plotted value differs from `main`, every statistic matches an independent calculation from the stored power, 72 random
recipes open the same way on `main` and here, and all tests pass on Windows and Linux.

Run a script below with `run.sh CHECKOUT SCRIPT`, for example `run.sh ../../.. old_picture.py`. Set `PYTHON` to the
Python that has the packages.

## Had to be fixed before the merge

1. **"Add Plotting figure" can put the previous plot on a slide under the name of another one.** Draw Azimuth, then
   click Waterfall with no elevation selected, or Compare with one dataset. The plot is refused, the azimuth picture
   stays, and the slide is titled "RCS Report — Waterfall". The same happens without any refusal: click Waterfall,
   Frequency, CDF or Azimuth / Downrange on a dataset of more than 100,000 cells and open the PPT tab while it is
   being prepared. `old_picture.py`, `left_while_computing.py`.
   - Cause: `figure_capture.py` takes the name from `last_plot_mode`, which Plotting sets at the click. Opening the PPT
     tab cancels the job, so `_ordinary_plot_pending` is already false and can't be used to detect it.
   - Suggestion: take the name from something written only when a plot is really drawn, such as
     `last_python_plot_spec`, and refuse the copy when it disagrees with `last_plot_mode`. UPD-010 prepares Delta Map
     and Sector Statistics in the background too, so please test with it merged.

## Corrected in the same pass

2. **The azimuth coverage warning counts only what lies outside the shared range.** Directions dropped inside it are
   not counted. With 1° against 0.7° steps it says 2 of 361 samples were left out, and 309 were. With a full circle
   against its rear half it says nothing, and the note claims −180 to 180° although the front half is missing.
   `coverage_and_notices.py`.
3. **For exceedance panels, "leaves out N of M samples" counts different levels, not samples.** 100 of 360 samples at a
   floor are reported as 1 of 261. Sector statistics count three drawn points for each sector. `scale_warning.py`.
4. **The panel note is now one line and runs off a 3×2 panel.** "Invalid samples excluded." is cut off in the preview,
   the PNG and the slide. On `main` each note has its own line and fits. `note_width.py`.
5. **"Using the first 6 common frequencies" stays after the user ticks other frequencies.** `coverage_and_notices.py`.

## Small, optional

6. A remembered cut at 270° moves to 179° on a −180 to 179 dataset, although −90 is the same direction.
   `coverage_and_notices.py`, last line.
7. A remembered band through the ±180 seam can lose directions on a narrower dataset without a notice, because both of
   its ends still fit. `remembered_band.py`.

## Afterwards, not part of this update

- For a direction stored at both 0 and 360, PPT uses the later sample. Plotting uses the first once UPD-010 is merged,
  so one file can show two different maxima. `closing_look.py`, on a checkout that holds both. One rule for both tabs
  would be better: UPD-010 brings `GRIM_Backend/datasets/periodic_azimuth.py`.
- Known limit: a plot replaced by a new one of the same type that is then cancelled is still copied, with the right name
  and the earlier selection.

## Not checked by anybody

Real PowerPoint, real measured files and real recipes.
