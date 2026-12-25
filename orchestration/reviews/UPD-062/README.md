# UPD-062: plots stay whole in a low window and still while they are panned

Commit `4dc6ec60` of the Plotting session, one commit on top of `main` `8622e73d`. It settles the two display faults that the Windows session saw (`../windows_two_points`).

**State: both points below are corrected in `d9440575`, and a third one that the session found itself.** The tests now bring their own letters, titles get smaller ones when the window is too narrow, also the title above several ISAR panels, and a name with a single `$` no longer stops a plot, as it would have with my patch.

The third: the picture that the PPT tab takes of a plot had the small letters of a low window. Now it is the same from every window (`report_pictures.py`, on `d9440575`: 16 of 16 plots right; on `4dc6ec60` RF Compare, CDF and Range-Freq were not). All of them but Range-Freq are also the same as on `main`. Range-Freq fills its picture now, as the other plots do.

`same_again.py` draws every plot six more times in 234 windows: nothing moves, so nothing trembles while the mouse is over a plot.

Checked together with UPD-064 on top of `main` `8622e73d` (tree `71477c25`):

| Check | Result |
|---|---|
| All tests and probes on Linux | 70 of 70 files, 668 tests; 2,327 recorded results identical, 2 the same to rounding, none changed. In a low RF Compare the lower label now reads "Diff. (dB)" |
| All tests and probes on Windows | 56 of 56 and 14 of 14 files; 13,635 actions by lot without an error |
| `any_size.py` | 180 looks on Linux, 150 with real Windows windows at 100 percent, 30 at 150 percent: all right |
| `title_widths.py`, 234 widths | no title reaches out of the picture any more (27 did on `main`). What it still reports is the older point at the end of this page |
| `low_window.py` at 100 and 150 percent | all right on Linux and Windows |
| `test_plot_window` with real Windows windows | 38 of 38 at 100 percent. At 150 percent two tests want a window larger than that runner's screen of 1280 x 693 |

The rest of this page is the review of `4dc6ec60`.

## What was checked

| Check | `main` | with UPD-062 |
|---|---|---|
| `../windows_two_points/low_window.py`, at 100 and 150 percent, on Linux and with real Windows windows | Waterfall 35 to 43 and RF Compare 13 to 20 rows under the readout line, 7 to 9 of 80 pictures off while panning | all right, 0 of 80 |
| `any_size.py`: every plot of both tabs, plot slider open and closed, six window sizes one after the other without a new plot, 180 looks | 155 faults: controls over the plot, a window that grows beyond the screen, numbers and labels that run into each other | right, but for the title of the ISAR composite (point 2) |
| The wheel over a scrolled plot | | zooms at the mouse and does not scroll |
| `draw_time.py`: one drawing of each plot | | the same, but Range-Freq 40 ms longer (it has a layout now) |
| All tests and probes on Linux | | 70 of 70 files, 2,329 recorded results the same to rounding |
| Windows: probes, and 8,340 actions by lot with real windows | | 14 of 14, no error |

I looked at pictures of six plots at 1280 x 673 and 1280 x 600: whole and readable, with a scroll bar where the controls need more room.

## What had to change

1. **The new test fails on Windows.** 18 parts of `LowWindow` want a window 1280 wide and find 1492 or 1658. Without a screen ("offscreen") Windows gives Qt no fonts, every letter is a wide box, and the controls need more room. The window itself is right. The same happens here with an empty font folder (`FONTCONFIG_FILE`). In the patch the tests load the DejaVu Sans that
   Matplotlib brings along when the letters i and W are equally wide.
2. **The title of the ISAR composite is cut off** by about 10 pixels on both sides in a window 1280 wide, by 100 at 1100. It did not show in the session's tests, because its machine (like mine) is set to the narrower letters Inter. With Matplotlib's own DejaVu Sans, which GRIM uses on a PC, `test_every_plot` fails there. In the patch titles get smaller letters when they are wider than
   the picture, as the y labels already do. Two things matter: small letters are drawn up to 11 percent wider than their outlines, so the patch measures them as they are drawn, and the layout moves the axes, so it looks once more after the drawing. Matplotlib's own line breaks (`wrap=True`) are no way out: at some widths they made it worse, by up to 321 pixels.

With the patch: `any_size.py` right in all 180 looks, `title_widths.py` finds no title out of the picture at 342 widths and sizes, all 35 tests of `test_plot_window` pass with fonts, without fonts, and on Windows. With real Windows windows at 100 percent all of it is right too. At 150 percent one test asks for a window 1000 high, which that runner's screen of 1280 x 693 can't hold.

## Older, not from this update

Two panels side by side with long dataset names (42 letters) have titles that run into each other, in ISAR images at every width and in Waterfall below about 1300. The same on `main` (`title_widths.py`).
