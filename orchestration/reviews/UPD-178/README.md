# UPD-178: FREDDY with plain pages, plot first and export on request, and one Bruggeman solver

- **Version:** `d91c70ac` with the corrections `c5c33f3e`, from the FREDDY session. The owner chose points 1 to 5, 8 and 10 of its ten proposals.

**State: right, and merged into `main` as `b6225998`.**

## What is new

- **The pages no longer explain every step.** What matters is in **About & Guide**. A page shows a message only for a real problem, and "Saved", "Loaded" and "Exported" are in the status line instead of message boxes.
- **Impedance and Off Angle: Compute only plots.** **Export IBC CSV…** and **Export angle CSV…** on the Results page write the files. A new Impedance run takes back the offer of an earlier CSV to GHOST.
- **Rarely needed settings are under a closed Advanced.** On a setup page it opens by itself for a project that uses them.
- **The Thickness and Material Mix figures can be read:** one legend in the theme's colors, no labels cut off.
- Labels have no boxes inside GRIM anymore.
- The older sensitivity study behind the Thickness page is gone; nothing led to it any longer.
- **One solver for all Bruggeman mixes.** Only these results change: ordinary mixes by at most 4e-11, and lossless plasmas, for which the older solver often gave a wrong answer or none.

## Corrected in this review

1. **Add Layer, Add Sheet and Edit failed** with a TypeError, in GRIM and in FREDDY's own window, so no layer could be entered by hand.
2. **`Launch_FREDDY_GUI.bat` no longer started** FREDDY's own window: its check still imported a name that is gone.
3. One of its new tests failed on Windows, where text files have other line ends. The files themselves are right.
4. Small: after an export with the proposed name, a saved project counted as changed, and GRIM asked to save it.

All four are right in `c5c33f3e`. It has tests that open every dialog of the window and that run the starter's own check.

## Checked

| | Result |
| --- | --- |
| Recorded results of every page against `main` | 211: 203 the same, 8 equal to rounding, none changed |
| [mixes.py](mixes.py): 1,008 random Bruggeman mixes against the exact roots in 40 digits | all right. `main` had 31 wrong or no answers in 420 of them, all for lossless plasmas |
| [in_window.py](in_window.py): the pages as a person uses them (layers, plots, exports and their files, the offer to GHOST, Advanced, F1, low and narrow windows, closing) | all right |
| Projects saved by `main` with settings on every page | open with all 17 settings, and give the same files byte by byte |
| [starters.py](../../checks/starters.py): the lines of all four Windows starters, and on Windows the real start of GRIM, FREDDY and GHOST | all right, and all three windows open |

## Tests

| | Linux | Windows |
| --- | --- | --- |
| Test files | 106 of 106, with 1,243 tests | 92 of 92 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against `main` | 211: 203 the same, 8 equal to rounding, none changed | |
| The scripts above | all right | all right on Windows Server 2022 and 2025 |
| Random use of GRIM | 5,215 actions on the FREDDY tab, no error | 7,516 actions in all tabs and 7,176 on the FREDDY tab, no error |
