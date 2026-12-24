# Review of UPD-024 to UPD-028

| | What | Result |
|---|---|---|
| UPD-024 | PPT: titles fit into a team template's own title field, and a blocked export names the right file | Merged as 8b2b98d8 |
| UPD-025 | Plotting: no dataset job can lose its result | Merged as 745f7616 |
| UPD-026 | Phase Analysis: a click highlights the I/Q curve it hits | Merged as 71c2c09c |
| UPD-027 | Azimuth (Rect): the axis labels fit into a low plot | Changed as below (1634f238), merged as 6b77c3df |
| UPD-028 | Assembly: nothing covers the parts list in a low window, the mouse wheel changes no setting, two smaller fixes | Changed as below (d1b4a7cd), see the last section |

Everything below is about the **first versions**, dfad6fb8 and c336062c, except the last section. The patches show what worked here: `tried_fixes_plotting.diff` applies to dfad6fb8, `tried_fixes_assembly.diff` to c336062c, and
`tried_fixes_assembly_2.diff` to a4148dad, the second version of UPD-028.

## UPD-027: a legend larger than the plot squeezes it

The new layout makes room for the legend, although the legend lies over the plot. When it is larger than the axes, the plot becomes a strip.
In a window of 1400 x 900 at 100 dpi (`many_curves.py`):

| Curves | `main` | UPD-027 | with the patch |
|---|---|---|---|
| 1 to 16 | 656 x 382 | 780 x 439 | 780 x 439 |
| 24 or more | 656 x 382 | **779 x 65** | 779 x 439 |

At 1920 x 1040 it happens with 41 curves. A long dataset name does the same to the width. The saved picture has the same strip.
Frequency, Elevation Sweep and CDF have had this layout on `main` for longer. They show one legend entry for each dataset, so only a long name in a small window squeezes them.

What worked:

- The legend takes no part in the layout of the plots that fill the canvas (`plotting/actions.py`, `_configure_legend`). In the I/Q views it must, because there it lies beside a narrow plot.
- "Export Plot" then has to count the legend for the frame of the file, or a long legend is cut off (`ui/dataset_actions.py`, `_export_plot`).

**Sector Stats keeps the plot area of Azimuth (Rect).** Drawn after it, Sector Stats now loses 5 to 9 pixels of "RCS mean (dBsm)", and after a resize both axis titles. On `main` this happens after Frequency and CDF only.
The same two layout lines in `sector_stats_mode.py`, and its name in the list in `actions.py`, solve both. The plot area then no longer depends on the plot before it (`plotting_points.py`, `pictures.py`).

The plot area can also move while the user pans, zooms or plays a sweep, by up to 13 pixels in one step, because the layout is computed again for every picture. `main` doesn't do that in Azimuth (Rect). This is no reason to hold
the update back.

## UPD-028: the right edge is cut off with fewer than three parts, and two more points

`assembly_panel.py` shows the first three. In a window of 1280 x 673 on Linux (on Windows, with its wider fonts, nothing at all of the three is visible, and everything with the patch):

| | `main` | UPD-028 | with the patch |
|---|---|---|---|
| Visible part of "Checks and options" / "Remove" / the status mark, body only | 100 / 100 / 100 % | **53 / 15 / 0 %** | 100 / 100 / 100 % |
| "Show me" for a frequency, a closed section: visible after the first click | 39 % | **0 %** | 100 % |
| Body file with azimuths in single precision, flash at 120 deg: peak in the Body row | 11.0 dBsm, 360 azimuths | **-29.0 dBsm, 327 azimuths** | 11.0 dBsm, 360 azimuths |

- **Cut off:** the hint beside "+ Add part" gives the new scroll area a fixed minimum width, so the list and the settings become wider than the panel. This happens in windows up to about 1400 pixels wide. The hint may be cut
  off instead, as on `main` (`vehicle_ui.py`). A test with one part should expect no horizontal scrolling.
- **"Show me":** a section that has just been opened gets its place only after the call, so the scrolling goes to the wrong place. Letting Qt finish the layout first solves it (`workflow.py`, `_reveal`). It is then better than
  on `main`, which also needed a second click.
- **Single precision:** the vehicle's azimuths have to become `float` before rounding (`response_comparison.py`, `_collect`). GRIM and GHOST write double precision, so only body files from other programs are affected. The line
  came from a suggestion in the review of UPD-013.

Small, and older than this update:

- The mouse wheel still changes both lists in "Response model", which change the physics. In the patch. The lists in Results, Interference and the 3-D view do so too, but these only change what is shown.
- "Suggest files from library folder…" searches and then never shows what it found, because closing the progress window counts as a cancel (`library_folder.py`). In the patch.

## Small points

- UPD-025: if the system refuses a thread while files are opened, they go back into the queue, and only the end of another dataset job empties it. Until then every further file waits too, and GRIM can't be
  closed (`refused_thread.py`). On `main` only that one file was blocked. Very rare. One more try after a second solves it (in the patch).
- UPD-024, only in some team templates: a title field that is hardly higher than one line gets a smaller title, although the line would fit, and a field set to "Resize shape to fit text" grows with a long title, over the page's
  edge and the plots. In PowerPoint, setting `AutoSize` from 1 to 0 on the slide's title before the text is filled in solved the second. `main` has no protection there either.
- UPD-024: where files can be created but not renamed, the message blames a virus scanner. Windows' errors 32 and 33 would tell the two apart.
- A team template whose title field reaches lower than 1.05 in lies under GRIM's legend and plots, whatever the title's length. A line in the guide or a hint from the template check would help.
- UPD-026: a click on an I/Q curve can now be followed by Delete. The status then says "Removed", the legend loses the entry, and the curve stays. On `main` this was possible through the legend entry only. In the patch the I/Q views
  refuse it with a message, as RF Compare does (`plotting_points.py`).
- Older than these updates: **Pan moves the plot only half as far as the mouse**, in every plot. Each step compares the mouse with axes that the step before has already moved. Reading all positions with the axes as they were at the
  start of the drag solves it (`plotting_points.py`, in the patch). The area check `plotting` records it now with a drag of 20 steps.
- Older than these updates: Delta Map right after Waterfall raises "Colorbar layout of new layout engine not compatible with old engine". The picture appears, but the status line still says "Waterfall updated."
  (`delta_after_waterfall.py`). Choosing the layout before the color bar is drawn solves it (in the patch).

## What was checked

- All five together on `main` 6688a6c8: 62 of 63 test files and area checks on Linux (the other one is the known hint about PySide6 with Python 3.11 there), all 63 on Windows, and 11,078 random actions on Windows without an error.
  Of 1,945 recorded results two changed, both because Azimuth (Rect) is wider now.
- UPD-024, 025, 026 and 029 together, as merged (tree d84a1f55): the same on Linux, all 63 files on Windows, 8,887 random actions there without an error, and all 1,945 recorded results identical to those of `main` before.
- UPD-024 with real PowerPoint on the owner's PC: 54 titles of 23 to 255 characters in six templates all stay inside their field and clear of the plots, an export right after closing the old report works (8 of 8, `main` 0 of 8), a
  blocked report always survives with the right message, and ordinary decks are identical to the pixel.
- 16 plot types drawn after every other one, on `main` and with the updates (`pictures.py`, `pictures_judge.py`): only Azimuth (Rect) differs, to the pixel. The I/Q views are identical with full trajectories too. Sector Stats was
  missing in that round; a second review found its fault. It is in the script now. With the patch, only Azimuth (Rect), Sector Stats and the Delta Map after Waterfall differ from `main`.
- UPD-028 looked at in low windows with four parts: nothing overlaps, and with enough room everything is where it was. A second review then found the cut-off edge with fewer parts.
- Both patches: the tests and area checks of their tab pass, and no recorded result changes beyond the faults that they remove.

Run a script with `run.sh CHECKOUT SCRIPT ...` and absolute paths, and set `PYTHON` to the Python that has the packages.

## Second round

**UPD-027 (1634f238):** no plot is squeezed any more, with up to 41 curves or a long name, and Sector Stats is complete after every other plot. Of 17 plot types only Azimuth (Rect) and Sector Stats look different from `main`, on
screen and in files from "Export Plot". Frequency, Elevation Sweep and CDF changed as well, but only with a legend larger than the plot. A plot copied to a slide can have other angle steps now, because Azimuth (Rect) fills its canvas.

**UPD-028 (a4148dad, then d1b4a7cd):** a4148dad solves everything above. Two of its new tests failed with the test display of Windows, whose letters are twice as wide:

- "Checks and options" was one pixel narrower than it wants, because everything in the row gave way a little. The hint beside "+ Add part" now gives way alone.
- "Show me" left the lower edge of a field cut off. Qt's `ensureWidgetVisible` looks at the text cursor of a field only. Now the whole field counts, and of a table the current cell. My patch took the middle of the whole table instead,
  which hid the cell in a wing with many sections; Assembly found that and has a test for it.

`panel_sizes.py` measures the panel, on Windows also with its real windows and font.
