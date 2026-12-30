# Polar plots and Codex's PPT review, parts B to D (December 30)

Codex sent parts [B](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8210690756), [C](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8210724354) and [D](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8210739154) of its second PPT review, and a [retest of part A](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8210796325). I repeated its findings on `main` f4198acd. While I did that, I found a fault of the same kind in Plotting, and it is the worse one.

**All of it is corrected since** [UPD-259](../../../reviews/UPD-259/README.md) (Plotting, with P30) and [UPD-260](../../../reviews/UPD-260/README.md) (PPT). This page describes GRIM before them.

## Plotting: a polar plot shows wrong levels after its smallest level changes

**The curve stays at its old radius, while the rings and their numbers move.** So it reads wrong by exactly as much as the smallest level changed. A change of the largest level alone is right.

A constant level of -25 dBsm, read off the picture (`scripts/polar_scale.py`):

| What was done | Scale, dBsm | The curve stands at |
|---|---|---|
| Plotted | -40 to 0 | -25.0 |
| Smallest level typed: -30 | -30 to 0 | **-15.0** |
| Smallest level typed: -60 | -60 to 10 | **-45.0** |
| Plotted again | -40 to 0 | -25.0 |

`scripts/polar_ways.py` tries every way to the fault:
- Mouse wheel: wrong by the change of the smallest level.
- **Hold, then a second dataset with deeper levels: the first curve reads 25 dB too low**, and Fit Y doesn't help.
- Percentile bands and markers move away from their levels in the same way (`polar_band.py`, `polar_marks.py`). Measure's numbers are right.
- Right: both datasets plotted together, plotting again, going to the rectangular plot and back.

![Percentile band of the same sweep with -10 dBsm typed as the smallest level: main on the left, with the remedy on the right](pictures/band_typed_scale_main_and_trial.png)

**Cause:** Matplotlib keeps the bent path of a curve and isn't told when the smallest radius changes. It is Matplotlib's own fault, the same in 3.8.4, 3.9.4, 3.10.8 and 3.11.2. In GRIM, `plotting/actions.py` changes the scale in `_apply_plot_limits`, `_on_plot_scroll_zoom` and `_fit_y`, and Hold changes it as well.

### P30: a peak between two low neighbors isn't drawn

Codex found this on PPT slides, and it is the same place in Matplotlib. A level below the smallest one is dropped instead of drawn at the center, and a peak without a neighbor inside the scale goes with it. `scripts/polar_peak.py`, levels -21, 0, -21 dBsm at -5, 0, 5 degrees, scale -20 to 10:

| Pixels of the curve | Polar, `main` | Polar, remedy | Rectangular |
|---|---|---|---|
| PPT slide | **0** | 303 | 1,411 |
| Plotting | **0** | 368 | 3,665 |

In Plotting the displaced curve has hidden this so far. If only the first fault were corrected, Plotting would lose such peaks as well. So both belong into one update.

### Remedy that I tried

[`polar_axes.diff`](polar_axes.diff): one small class of polar axes for Plotting, PPT and recorded scripts. It passes a change of the smallest level on to the curves, and puts lower levels at the center. Gaps in the data stay gaps. With it the curve of the table stands within 0.03 dB of its level, `polar_ways.py` finds no wrong curve, and 14 test files of Plotting and PPT pass.

What the tests should hold: a constant level after typed limits, the mouse wheel, Hold with a deeper dataset and Fit Y; a percentile band; a marker; a peak between two low neighbors, in Plotting and on a slide. It relies on names inside Matplotlib, so a test should fail if a later version changes them.

## For the PPT tab

"Simulated" means that a stand-in for PowerPoint refused one call. Nothing here was tried in PowerPoint itself.

| Finding | What happens on `main` | Place | Remedy |
|---|---|---|---|
| **P36** | Exceedance with a fixed level range warns about samples that aren't there. Levels 0 and 10, range 0 to 10: "clip 2 of 4 plotted samples (50.0%)", though none is cut. The curve is right | `workspace.py` `_axis_clipping_warnings` | Leave out the first and last point of each distribution curve. They only carry the line to the edges |
| **P38** | The seventh dataset gets the color and line of the first, in the plot and in the legend | `report.py` 694, 812, 1043 | From the seventh on another line pattern, unless one was chosen |
| **P39** | The title says "P75 across Azimuth [0, 40] deg (5 common samples; …)" though one frequency has only 4 valid ones | `plot_data.py` 1377 | Say how many are valid if it isn't all of them |
| **P40** | A title that starts 10 points inside its box and leaves it by 6 gives no warning (simulated) | `report.py` `_leaves_its_shape` | Compare the text's edges with the shape's edges (`BoundTop`, `BoundLeft`), not only the sizes |
| **P35** | After one failed write, Next and Previous do nothing until a new preview | `workspace.py` `next_slide`, `previous_slide` | Put the page number back if drawing fails |
| **P33** | If PowerPoint refuses the slide size of a new presentation, the hidden presentation is never closed (simulated) | `report.py` `_open_presentation` | Close it there before passing the error on |

Rare, low priority, all confirmed:
- **P31.** Another program saves the same file with the same size and time during an export, or in its last moment: that save is overwritten.
- **P32.** One picture can't be deleted after an export: it stays in the temporary folder without a word.
- **P34.** The picture export reports an error although the folder is complete, if the last look at the temporary folder fails.
- **P41, P42.** Imprint: two failures of PowerPoint in one run. A picture gets the settings of the next one, or the message says that all is as before though the aspect lock stayed off.

**P37 is a matter of wording.** A sample exactly on a border counts for both boxes in Plotting's Sector Stats and for one sector in PPT. Both are described in the guide.

**Retest of part A:** P23 to P28 passed. P29 stays a matter of choice.

**Checked by Codex without a fault:** 3,000 random actions, 528 pictures with 4,752 points within 0.7 pixels, and the statistics. 137 of its 237 deliberate faults passed all 154 PPT tests. Worth holding in tests: units after a recipe is saved and opened, the default percentile, the refusal of an elevation sweep together with other cuts, the axis title of Exceedance, closing after a failed deck preview, no overwriting by default, and the manifest of the picture export.

Part D holds proposals for new functions. They are the owner's to decide and none is asked for here.

## Start

`T` is a checkout. All scripts run without a screen:

```
python -W ignore scripts/polar_scale.py T
python -W ignore scripts/polar_ways.py T [mend]
python -W ignore scripts/polar_peak.py T
python -W ignore scripts/polar_band.py T OUT.png
python -W ignore scripts/polar_marks.py T [OUT.png]
```

`mend` corrects Matplotlib inside the script. Codex's scripts are on the branch `review/ppt-codex`, folder `round_2`.
