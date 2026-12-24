# Three older faults in Plotting

Seen during earlier reviews, and measured again on `main` `6a799a2c`. No update caused them. The owner agreed on 2026-12-24 that the Plotting session fixes them.

## 1. ISAR shows and states more than the samples support

Samples with azimuth step Δa and frequency step Δf support ±c/(4 f Δa) in cross-range, which is smallest at the highest frequency, and ±c/(4 Δf) in range. Up to about 95 percent of that, Fast and Accurate keep the level of a point within 0.7 dB. Farther out a point reads too low at its own place and appears again on the other side.

The ISAR tab goes far beyond this limit and calls the whole picture "unambiguous". One point of −6 dB lies outside the supported part each time (`shown_extent.py`):

| Case | Samples support | The tab shows and states | What becomes of the point |
|---|---|---|---|
| Accurate, 8 to 12 GHz, 0.1° steps | ±3.58 m cross-range | ±5.37 m | at 4.8 m: reads −25 dB |
| Accurate, 0.2° steps, "Interp Az" with 0.05° | ±1.95 m cross-range | ±9.57 m | at 2.93 m: reads −45 dB, and −14 dB at −1.33 m, where nothing is |
| Accurate, 40° aperture, 9.5 to 10.5 GHz | ±4.50 m range | ±9.32 m | at 5.4 m: reads −29 dB, and −26 dB at −3.62 m, where nothing is |

Fast goes beyond the limit less: at 8 to 12 GHz it shows ±4.28 m, and a point at 4.29 m reads 5.4 dB too low (`edge_levels.py`).

**Cause.** The extent follows the grid that GRIM interpolates onto, not the samples (`_scene_axes`, `sampling` in `_compute_band`). Accurate uses a finer grid in both directions, and "Interp Az" any grid that is asked for.

**Tried remedy** (`tried_fixes.diff`). The four limit fields of the plot and the stated limit follow the native steps, at the highest frequency. An entered scene size still decides alone, with the present warning. All 16 test files of `GRIM_Backend` and six of my area checks pass. No image, no Mask Cut dataset and no saved result changes, only the shown part and the stated limit.

Cropping the image itself is not a good idea: Mask Cut then loses the outer part, and its datasets change by up to 4 percent of the peak.

## 2. Datasets: wrong cross-pol when V points the other way

GHOST, SENTRi and Assembly store V toward decreasing elevation (`earth V/H`), GRIM's conic conversion toward increasing elevation (`grim_conic_spherical_vh_v1`). VV and HH are the same in both, VH and HV have the opposite sign. Two files with the same field, VH = 0.3 (`opposite_v.py`):

| Action | VH in the result | Right | What the status line says |
|---|---|---|---|
| Coherent + | 0 | 0.6 | created |
| Coherent − | 0.6 | 0 | created |
| Coherent ÷ | −1 | 1 | produced |
| Merge, coherent mean | 0 | 0.3 | conflicts resolved |
| Join of two bands | +0.3 in one band, −0.3 in the next, and no basis stored any more | one sign | created |
| Assembly, Field + | 0.6 | 0.6 | which file's VH/HV changed sign |

**Suggested remedy.** The rule that Assembly already uses (`_match_cross_pol_signs` in `GRIM_Backend/assembly/tree.py`), in the functions behind these actions, so that window and scripts agree: bring the files to the basis of the first one that declares it, and say so in the status line and the history. An undeclared basis is never guessed, only reported. Today's result for such files is wrong every time, so nothing right is lost.

## 3. A step of the plot slider is lost

The slider waits 40 ms before it draws a step. If the plot is repainted in that time, the slider goes back to the position that is still drawn, and the step is lost (`slider_click.py`: 3 of 3 steps with a repaint). This is rare: ten quick clicks in a row all arrived on my machine.

**Cause.** `_sync_slider_position` in `GRIM_Backend/plotting/slider.py` takes the selected row although a newer step is waiting.

**Tried remedy** (`tried_fixes.diff`): leave the position alone while `bar._debounce` is running. One line, all steps arrive.

## The checks

Each exits 0 when its fault is gone. `edge_levels.py` only prints numbers.

```
python orchestration/reviews/plotting_three_points/edge_levels.py CHECKOUT
bash orchestration/reviews/UPD-024_to_028/run.sh CHECKOUT ../plotting_three_points/shown_extent.py
bash orchestration/reviews/UPD-024_to_028/run.sh CHECKOUT ../plotting_three_points/opposite_v.py
bash orchestration/reviews/UPD-024_to_028/run.sh CHECKOUT ../plotting_three_points/slider_click.py
```
