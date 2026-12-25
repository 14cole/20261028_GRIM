# UPD-078: PO Solver tab, colors that stay and can be picked, blocks that can be hidden

Commit `659879e6` of the Assembly session. The owner asked for all three on 2026-12-25.

**State: one test needs a revision, because it fails on a Windows machine without fonts. The program itself is right.**

- A material keeps its color when other lines change, and all blocks with that material have it. A click on the colored square picks another color, which is still there at the next start.
- The eye at the end of a line hides the block in the view, also with **Show bounces**. It is solved as before.
- Both small points from my review of UPD-073 are corrected: the buttons under the scroll bar and the name that ran out of the plot.
- So is the fault that my random use had found on Windows (`KeyError: ''` when something was clicked in the moment after a new mesh was read). The session found it on its own. The lines of the materials now follow the mesh before anything is drawn, which goes further than the remedy that I had tried.

## Needed: the test `test_compares_runs_in_the_plot`

It fails on GitHub's Windows machine, every time: `AssertionError` at the point at 91 degrees. That machine has no font for Qt, so every letter is 12 pixels wide.

- There, "Azimuth 46.00 deg, -xx.x dBsm (difference ...)" needs 432 pixels. On `main` the line had exactly 432, so the test passed by chance. The left column is a little wider now, the line has 202 pixels, and the text is cut short with "...".
- With real fonts the line has 624 pixels for a text of 215. A user sees nothing of this.
- On `main` it would turn the workflow "GHOST 2D Windows" red, which runs these tests.
- **To see it on Linux:** `FONTCONFIG_FILE` set to a file that names an empty font folder. The test then fails each time.
- **Tried:** `tried_test.diff` gives the readout enough room during these two checks. The test then passes with and without fonts. The other 34 tests pass without fonts as they are.

## Offered, not needed for the merge

Both are older than this update.

1. **A forgotten coating.** `forgotten.py`: coat the nose of mesh A, load mesh B, change its material, load A again. The list shows the nose coated. Close GRIM and start it again: the list shows metal, without a word. `tried_forgotten.diff` keeps the material and the question. After the start, **Solve** says "The mesh has other blocks than before. Check the materials, then press Solve again." The 35 tests of the tab pass with it.
2. **One look, two results.** 350 and -10 degrees are the same direction, but the solver computes its sine and cosine from another number, so the fields differ in the last digits. A ray at an edge can even fall to one side or the other: two boxes with a corner differ by 7e-5 of the peak. Join in the Datasets tab (UPD-080) then takes the two for different samples and stores directions twice. `tried_same_look.diff` is one line in `radar_frame_basis`. With it both numberings give the same bits, and Join is right in all cases of `../UPD-079_to_081/solver_files.py`. From 0 to 360 degrees nothing changes.

## What was checked

| Check | Result |
|---|---|
| The commit read, with its tests | Sound. Nothing outside the tab changes, and nothing that is solved |
| `colors_and_eyes.py lot`: materials, colors, eyes, rays, units, themes, other meshes and new starts of GRIM, drawn by lot, against a small model of what a person expects. Every triangle in the view is compared | Right on Linux. On Windows three walks of 261 to 295 steps are right; two earlier ones ended early, one through a mistake in my model and one through the forgotten coating above |
| `solve`: three of six blocks hidden, one color picked | The file is what the solver gives without the tab |
| `broken`: colors that nobody can read, kept for the next start | The entries come back. Only a folder chosen for the results is forgotten |
| `names`: long names over the plot, in 30 widths and three themes | None runs out |
| A click on an eye with 131,072 triangles | 0.1 to 0.2 s |
| `tab_runs.py moment` of UPD-073, which showed the `KeyError` | Right |
| `real_color_window.py`: the real color window, answered with OK and with Cancel | Right on Linux, and on Windows at 100 and at 150 percent |
| The three remedies above together | The 35 tests of the tab pass with fonts and without |
| All tests, together with UPD-075 to 077 on `main` 412b879a | Linux 78 of 78 files. Windows 63 of 64, the test above. All 14 probes and 11,900 random actions on Windows without an error |
