# UPD-259: curves on polar plots stay at their levels when the scale changes

Plotting session, commit `6e67c907`. Reviewed on 2026-12-30.

**Result: right.** On `main` f4198acd a polar plot read wrong by as much as its smallest level had changed. The table and the cause are on [the page that found it](../../cross_review/results/ppt_codex_2/README.md).

## What is new

- Plotting, PPT and recorded scripts draw polar plots on a small class of axes of GRIM's own, `GRIM_Backend/plotting/polar_axes.py`. It passes a change of the smallest level on to the curves, bands and markers.
- Levels below the smallest one are drawn at the center instead of being dropped. So a peak between two low neighbors shows on polar plots and on slides (Codex's P30). Gaps in the data stay gaps, and markers below the scale stay hidden.
- Rectangular plots aren't touched.

## Checked

| What | Result |
| --- | --- |
| The change, read completely | right, no fault found |
| The five scripts that showed the fault: typed limits, Fit Y, mouse wheel, Hold with a deeper dataset, a larger window, rectangular plot and back; band, markers, a lone peak in Plotting and on a slide | a level of -25 dBsm stands at -24.97 to -25.2 after each of them, markers are 0.0 pixels off, the lone peak shows |
| [`random_polar.py`](random_polar.py): random curves, bands and markers with gaps, after random changes of both levels, the turning direction and the zero angle | 0 of 1,317 drawings in a wrong place. On Matplotlib's own axes 243 of 257 |
