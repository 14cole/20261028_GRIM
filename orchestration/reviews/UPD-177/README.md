# UPD-177: GHOST's Geometry page without Subplots and Customize, so that Save fits in a narrow window

- **Version:** `f957fa8a`, from the session that looks after GHOST. It takes up a point of [UPD-164 to 166](../UPD-166/README.md) that waited for the owner's decision.

**State: right, and merged into `main` as `b7f28a15`.**

## What is new

The row of plot tools on the **Geometry** page no longer has **Subplots** (the margins of the plot) and **Customize** (the limits of the axes, the title and the line styles). The owner decided so. The other six tools now fit in narrower windows:

| Width of the window | Hidden behind the arrow before | Hidden now |
| --- | --- | --- |
| 1280 px | Save, on Windows Classic | none |
| 1024 px | Customize and Save on every theme, and also Zoom and Subplots on Windows Classic | Zoom and Save, on Windows Classic only |

The **Solver** page keeps all of its tools. No result changes.

## Checked

Two lines of the program have changed, and nothing else in GRIM uses the two tools. The new test fails without the change. [narrow_window.py](narrow_window.py) uses the page as a person does, on Linux and in a real window on both Windows systems, there also at 125 and 150 percent:

- **Every theme at eight widths:** the table above is right, and from 1280 px on all tools can be seen. The least width is 962 px on Windows, and 1,081 to 1,088 px in the theme Windows Classic.
- **Zoom, Back, Forward, Pan, Home and Save** with the mouse, in every theme and at three widths, and in GHOST's own window: each one works, also from the menu of the arrow.
- **780 random steps** with the width, the theme, the pages, files, tools and drags: right.

## For later

This gives no wrong result, and is older than this update:

- In a window narrower than about 1,200 px, the label of the y axis is cut off when its numbers are long, such as −0.0003 or −20000. A wider window shows it. **Subplots** could be used for this before.

## Tests

| | Linux | Windows |
| --- | --- | --- |
| Test files | 88 of 88, with 1,215 tests | 88 of 88 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against the version before | 2,309 the same, none changed | |
| The scripts for GHOST's pages | all right | all right on Windows Server 2022 and 2025 |
| The menu of the arrow, opened and used with the real mouse in a second run | | 58 of 58 right on each system |
| `main`'s own Windows run after the merge | | all right |
| Random use of GRIM | 8,168 actions on the GHOST tab, no error | 4,552 actions in all tabs, no error |
