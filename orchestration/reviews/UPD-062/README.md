# UPD-062: plots stay whole in a low window and still while they are panned

Commit `4dc6ec60` of the Plotting session, one commit on top of `main` `8622e73d`. It settles the two display faults that the Windows session saw (`../windows_two_points`).

**State: right for the user. Two small corrections are needed before the merge, both tried in `tried_fixes.diff`.**

## What was checked

| Check | `main` | with UPD-062 |
|---|---|---|
| `../windows_two_points/low_window.py`, at 100 and 150 percent | Waterfall 35 and RF Compare 13 rows under the readout line, 7 to 9 of 80 pictures off while panning | all right, 0 of 80 |
| `any_size.py`: every plot of both tabs, plot slider open and closed, six window sizes one after the other without a new plot, 180 looks | 155 faults: controls over the plot, a window that grows beyond the screen, numbers and labels that run into each other | 178 looks right, 2 with the title of the ISAR composite cut off (point 2) |
| The wheel over a scrolled plot | | zooms at the mouse and does not scroll |
| `draw_time.py`: one drawing of each plot | | the same, but Range-Freq 40 ms longer (it has a layout now) |
| All tests and probes on Linux | | 70 of 70 files, 2,329 recorded results the same to rounding |
| Windows: probes, and 8,340 actions by lot with real windows | | 14 of 14, no error |

I looked at pictures of six plots at 1280 x 673 and 1280 x 600: whole and readable, with a scroll bar where the controls need more room.

## What has to change

1. **The new test fails on Windows.** 18 parts of `LowWindow` want a window 1280 wide and find 1492 or 1658. Without a screen ("offscreen") Windows gives Qt no fonts, every letter is a wide box, and the controls need more room. The window itself is right. The same happens here with an empty font folder (`FONTCONFIG_FILE`). In the patch the tests load the DejaVu Sans that
   Matplotlib brings along when the letters i and W are equally wide. This makes all window tests on Windows more real.
2. **The title of the ISAR composite is cut off** by about 10 pixels on both sides in a window 1280 wide. It did not show in the session's tests, because its machine (like mine) is set to the narrower letters Inter. With Matplotlib's own DejaVu Sans, which GRIM uses on a PC, `test_every_plot` fails there. In the patch titles get smaller letters when they are wider than the
   picture, as the y labels already do.

With the patch all 35 tests of `test_plot_window` pass with fonts, without fonts, and `any_size.py` is right in all 180 looks.
