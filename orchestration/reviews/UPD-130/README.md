# UPD-130: the legends of Phase Analysis and Polarization stand beside their panels

- **First version:** `098a0bc4`, one commit on top of UPD-128. The owner approved both points, the session says.

**State: works, with one small correction to make. It is merged together with UPD-127 and UPD-128, on which it is built.**

## What is new

- In Magnitude + phase, Frequency phase-slope fit and the three views of Polarization, each legend stands beside its panel and covers no curve. The letters and the number of columns follow from the room and the length of the names.
- The labels of the two y axes no longer run into each other.

## Checked

[panel_legends.py](panel_legends.py), in the real window on Linux:

| | `main` | UPD-130 |
| --- | --- | --- |
| 20 plots with 152 curves: colors, lines, values, limits | | The same as in `main` |
| Each entry names the curve of its color, compared with the values in the file | | Yes, except the correction below |
| Names: short, long, alike at the start or the end, one long word, with `_` or `$`, 1 to 3 datasets | | 134 of 135 right. With three long names and 12 curves the legend touches the numbers of the axis |
| Windows from 1280 x 720 to 2560 x 1400 | | Right. With Hold and four channels at 1280 x 720 two legends touch, as the session says |
| Drag, zoom, themes, a color picked for a dataset, a click on an entry, a dataset removed, Hold off again | Legends cover curves, numbers and each other in all 5 views | Right in all 5 views |
| Exports as PNG, PDF and SVG, the picture for a slide | | Legends beside the panels there too, and the window stays as it was |
| One drawing | 76 to 130 ms | 79 to 124 ms, nothing is drawn at rest |
| Ordinary plots after each of the 11 views ([legend_button.py](../UPD-128/legend_button.py) `after`) | Every legend is there | Every legend is there |

## To correct

With Hold over several azimuths, the entries of Polarization read "azimuth=0 … eg · HH" in place of "azimuth=0 deg · HH". `_cut_of_curve` leaves out the channel, and the look is then taken for a name and shortened in the middle. With these lines the entries are right in every case, and the legends of four looks no longer cover the panels:

```python
if self.active_key == "polarization":
    rest[:1] = [""] if len(rest) == 2 else []
return " | ".join((name, *rest))
```

## For later, not new

- With Hold, the upper panel of Magnitude + phase has no legend, and its colors mean something else than those of the legend below: orange is the second dataset above, and the first dataset, unwrapped, below.
- Another **Dataset A** in the options goes back to the first azimuth, elevation, frequency and channel, even if both files have the look that was shown.
