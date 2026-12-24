# Review of UPD-030, 031 and 033 to 037

| | What | Result |
|---|---|---|
| UPD-030 | PPT: title boxes of team templates | Merged as 9c71f7db |
| UPD-031 | Plotting: Delete in the I/Q views, files that get no thread | Merged as 66387054 |
| UPD-033 | Plotting: Delta Map right after Waterfall | Merged as 7fce51cb |
| UPD-034 | Plotting: Azimuth (Polar) and RF Compare in low windows | Merged as 7f66a45e |
| UPD-035 | Plotting: the level label of Azimuth (Polar) covers no angle | Merged as 0ec86730 |
| UPD-036 | Plotting: Pan follows the mouse | Its test had to change (c80eeb42), merged as 0ad6f8c3 |
| UPD-037 | Python scripts: the same label | Merged as 1cbed211 |

UPD-031 and 033 to 036 solve points of the review of [UPD-024 to 028](../UPD-024_to_028/README.md); the scripts named below are there.

## UPD-030

Checked with real PowerPoint 16 on the owner's Windows PC, against `main`:

- 54 titles in six templates: all inside their box and clear of the legend. 30 are 1 to 4 pt larger than before, 24 the same, none smaller. A title that fits keeps the template's size.
- A box set to "Resize shape to fit text" keeps its size and place. Before, a title of 255 characters grew the box over the page.
- A box hardly higher than one line: the text stays inside with every anchor.
- The hint of "Check PowerPoint and template" names the right positions, and does not appear for GRIM's own template.
- In a folder where files can't be renamed, the message now says so. GRIM's temporary file stays behind there, because GRIM may not delete it. That is so on `main` too, and the message does not mention it.
- Ordinary decks are the same to the pixel.

## UPD-031, 033, 034, 035

- Delete is refused with a reason in the I/Q views, and works again in the next plot. A file whose thread is refused is opened a second later, and GRIM can be closed (`refused_thread.py`, `plotting_points.py`).
- Delta Map after Waterfall: no error, the right status line, and the picture that it has after any other plot (`delta_after_waterfall.py`).
- 17 plot types drawn after every other one (`pictures.py`): only Azimuth (Polar), RF Compare and the Delta Map after Waterfall look different from `main`. Files from "Export Plot" are the same too, apart from Azimuth (Polar) and
  RF Compare.
- As a picture for a slide in the PPT tab (`slide_pictures.py`): the same two plots differ, and look right. A Delta Map after Waterfall can now be copied to a slide; `main` refused it, because the error left it undrawn.
- Azimuth (Polar) keeps its size with up to 41 curves and with a long name (`many_curves.py`). In a low window it is a little smaller than before, because its labels get their place.
- Of 2,329 recorded results one changed: the Delta Map after Waterfall now becomes a step of the recorded Python script. Before, the error prevented that. "95% of points within" moved to the third line of RF Compare's
  statistics, as announced.

## UPD-036: the test, not the code

After every mouse step the grabbed point is exactly under the pointer, in every plot, here and on Windows. The new test still failed with Windows' offscreen display. Letters are twice as wide there, so the plots are small:

- The steps of the test left a plot that is only 73 pixels high, and Pan stops at its edge.
- The picture after the last step can move the plot area by up to 12 pixels, because other tick labels need other room. The test measured after that picture.

`pan_test.diff` (applies to 0dbe3ecc) takes parts of the plot's size as steps and measures right after each one. It passes with normal and wide letters here and on Windows, and fails in all four plots with the old way of panning.
To see Windows' test display on Linux: `font = app.font(); font.setStretch(200); app.setFont(font)`.

## What was checked

- UPD-027, 030 and 031 together, as merged (tree d8773c19): 62 of 63 test files and area checks on Linux (the other one is the known hint about PySide6 with Python 3.11 there), all 63 on Windows, and 11,056 random actions on Windows
  without an error. Of 2,329 recorded results, one changed in the last digits and two because Azimuth (Rect) is wider on a slide.
- UPD-028 and 033 to 036 on top of them (tree e31a37cf): the same on Linux, on Windows 62 of 63 (the test above), and 13,668 random actions there without an error.
- UPD-028 and 033 to 037 together, as merged (tree d36456ec): on Linux all but the same known one, on Windows all 64, and 14,809 random actions there without an error. One of 2,329 recorded results changed, the script step above.
- The GHOST tests that start by themselves with every change of that folder on `main` passed too.
