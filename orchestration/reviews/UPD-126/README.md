# UPD-126: dark themes without white bars, and the I/Q legend beside the plot

- **First version:** `d5b5eb01`, one commit on `main` 27f42d0b.

**State: one correction requested, for the names in the legend.** The themes are right on Windows 10 and 11.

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

With [legend_cases.py](legend_cases.py) and [iq_views.py](../PC_27f42d0b/iq_views.py), on Linux and on Windows 10 and 11, at 100 and 150 percent:

| Case | `main` | UPD-126 |
| --- | --- | --- |
| Points under the legend, window of 1500 x 900 | Up to 97 of 210 | None |
| Windows from 1280 x 720 to 2560 x 1400 | Covers the plot in every one | Never |
| Repeated runs at 21 places of the slider | The legend covers all five runs | Every run can be seen |
| A legend dragged by hand | Lands 75 dots beside the mouse | Exactly at the mouse |
| Export, and pictures for slides | A small export is covered by the legend | Right. The window is the same afterward, dot for dot |
| A step of the slider, repeated runs | 128 ms | 132 ms |

## To correct

1. **Runs that can't be told apart.** With five or more runs, `_legend_text` cuts names of more than 30 letters in the middle, and that is often where they differ. Then the colors can't be matched to runs:
   - `sounding rocket with four fins, run 1, smoothed and calibrated with the 12 in sphere`, runs 2 and 3, and three runs of a plate: three times "sounding rock …  12 in sphere", three times "plate of 10 b …  12 in sphere".
   - `rocket_20261201_range3_elevation0_open_door_HHVV_calibrated`, two dates and three states: six times "rocket_202612 … VV_calibrated".

## Small

- A legend higher than the plot reaches up beside the title and can cover its last letter. This was seen only with the larger letters of the Linux test machine, not on Windows.
- As in `main`: on dark themes the dot of the first run has a contrast of 1.14 to its background, because the default color scale starts with a very dark purple.
- As in `main`: with **Legend** off, **Grid** brings the legend back in every line plot.
- As in `main`: on Windows Classic, gray texts such as "Plot Tools" and the explanations in Join, Crop and Regrid have a contrast of 2.55.
- As in `main`: the preview in Time Gate and the empty Images A/B are white on dark themes. On Windows 10 FREDDY's messages are white, because they are opened without the window they belong to. All of them can be read.

## Tests of the first version

- Linux: 93 of 93 files, 1,039 tests, 10 of them new. All 2,312 recorded results are the same as in `main`.
- Windows: complete run with the corrected version. [on_windows.py](on_windows.py) runs the legend checks there. The first version has 4 "WRONG", all of them from point 1.
