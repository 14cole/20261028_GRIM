# UPD-126: dark themes without white bars, and the I/Q legend beside the plot

- **Revised version:** `ff4b3d16`, one commit on top of the first one.
- **First version:** `d5b5eb01`, one commit on `main` 27f42d0b.

**State: right, and merged into `main` as 460a9a27.**

## What is new

- What Qt draws by itself (bars between panels, scroll bars, table corners, the strip beside tabs) follows GRIM's theme. Before, it followed the light or dark setting of Windows.
- The legend of the I/Q views stands beside the plot. Before, it covered data.

## Themes, on real Windows

| | `main` | UPD-126 |
| --- | --- | --- |
| Windows 10, light or dark, on the three dark themes | Bars between panels, scroll bars and table corners light gray or white | Right in every tab ([bars.py](bars.py)) |
| Windows 11 set to light, on the three dark themes | The same, and a white strip beside GHOST's tabs | Right in every tab |
| Windows 11 set to dark, on Windows Classic | White letters on light gray, contrast 1.24: headings in Dataset Operations and most texts in Sector Statistics | Right |
| 236 dialogs, messages, menus and lists that 360 clicks open in the four themes, about 2,800 texts ([readable.py](readable.py)) | | Every text as readable as before or better. What is left is below |
| The same look with Windows set to light and to dark | No | Yes, up to 33 dots of a whole tab |

The window, the tabs and a change of theme take as long as before.

## I/Q legend

Six runs with long names, before and now, in the same window (on Linux, where the letters are larger than on Windows):

![I/Q repeated runs before and with UPD-126](iq_legend.jpg)

With [legend_cases.py](legend_cases.py) and [iq_views.py](../PC_27f42d0b/iq_views.py), on Linux and on Windows 10 and 11, at 100 and 150 percent:

| Case | `main` | UPD-126 |
| --- | --- | --- |
| Points under the legend, window of 1500 x 900 | Up to 97 of 210 | None |
| Windows from 1280 x 720 to 2560 x 1400 | Covers the plot in every one | Never |
| Repeated runs at 21 places of the slider | The legend covers all five runs | Every run can be seen |
| A legend dragged by hand | Lands 75 dots beside the mouse | Exactly at the mouse |
| 16 held cuts | The plot shrinks to 17 x 16 dots | One file: right. Two files: the plot can be read, but the legend covers the numbers of the color bar |
| Export, and pictures for slides | A small export is covered by the legend | Right. The window is the same afterward, dot for dot |
| A step of the slider, repeated runs | 128 ms | 130 ms |

## Corrected in the revised version

1. **Runs that couldn't be told apart.** With five or more runs, names of more than 30 letters were cut in the middle, and that is often where they differ. Three runs of a rocket and three of a plate read "sounding rock …  12 in sphere" and "plate of 10 b …  12 in sphere", three times each. Now the head of the legend also holds what all names end with, and a name is cut only where all entries stay different: "sounding … four fins, run 1 …" and "plate of 10 by 10 in, run 1 …". [names_differ.py](names_differ.py) makes up more than 100,000 sets of names: no two entries are the same.
2. **The title.** A legend higher than the plot could cover the last letter of the title. Now the plot moves to the left for it.

## Small, not changed here

- As in `main`: on dark themes the dot of the first run has a contrast of 1.14 to its background, because the default color scale starts with a very dark purple.
- As in `main`: a dataset whose name begins with an underscore is drawn, but the legends of all line plots leave it out ([underscore.py](underscore.py)). Matplotlib skips such labels.
- As in `main`: with **Legend** off, **Grid** brings the legend back in every line plot.
- As in `main`: on Windows Classic, gray texts such as "Plot Tools" and the explanations in Join, Crop and Regrid have a contrast of 2.55.
- As in `main`: the orange warnings of the PO Solver tab have a contrast of 2.1 on Windows Classic.
- As in `main`: the preview in Time Gate and the empty Images A/B are white on dark themes. On Windows 10 FREDDY's messages are white, because they are opened without the window they belong to. All of them can be read.

## Tests

The tested version is `main` 59eee1af with this update.

- Linux: 93 of 93 files, 1,051 tests, 11 of them new. All 2,312 recorded results are the same as in `main`. Random use: 4,499 actions without an error.
- Windows: 79 of 79 test files and 14 of 14 probes. GHOST's folder alone: 435 tests right. Random use: 11,351 actions without an error. [on_windows.py](on_windows.py) runs the legend checks on Windows 10 and 11: 135 right on each. Its 2 "WRONG" are the names that begin with an underscore, as in `main`.
