# UPD-259: curves on polar plots stay at their levels when the scale changes

Plotting session, commits `6e67c907` and `19e5361e`. Reviewed on 2026-12-30.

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
| Its nine new tests | They pass here and on Windows, with 100 and 200 dpi and at Windows scales of 125, 150 and 200%. One of them first failed at the 100 dpi of a normal PC: it counted a pixel beside the center, which has no azimuth of its own. The session has corrected the test, not the program |
| Complete run on Linux together with UPD-256, 257, 258 and 260 | all 124 test files and probes pass, two of them after corrections of tests (this one and one of UPD-260) |
| Complete run on Windows with the same updates | the same |
| [Random use](../../checks/random_use.py) of the Plotting tab with the same updates, 200 s | 2,148 actions, no error |

## Start

`QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 python -W ignore random_polar.py CHECKOUT SEED SECONDS`. The five scripts stand in [`ppt_codex_2/scripts`](../../cross_review/results/ppt_codex_2/scripts).
