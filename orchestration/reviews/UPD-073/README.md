# UPD-073: PO Solver tab with everything on one screen, a list of runs, and the shape beside the plot

Commit `bcf78ab2` of the Assembly session: the submission `d6b5f37d` and four revisions. The owner asked for three of them: no texts under the plot, no general note in the details of a run, and no warning about coatings that absorb little ("I don't need this"). The last one holds the corrections of this review.

**State: right.**

## Corrected in the last revision

Found in `2736d6ee`, with remedies that I had tried on Linux and Windows (`tried.py`). The session took them over with small changes of its own and added tests for them.

| | What happens | Cause | Tried |
|---|---|---|---|
| 1 | Once a mesh with a coated block was used, every plain mesh gets "The mesh has other blocks than before. Check the materials." with **Use these settings** and at every new start of GRIM. The first Solve is refused | `entries()` in `po/workspace.py` keeps `self.materials.files`, that is every coating chosen since the start, and `enter()` takes them as agreed | `materials=dict(self._agreed)` |
| 2 | On Windows the same file counts twice. A result that was solved here and is then opened or dropped stands in the list as a second run. Solved again under the same name, the old run stays beside the new one. A mesh that was dropped stands twice among the last ones | Qt writes `C:/folder/file`, the rest of GRIM `C:\folder\file` | `str(Path(path))` at the four places where a path comes in |
| 3 | On Windows with eight runs in the list, a change of the theme takes 1.6 s (0.6 s before the revision) and a check mark 0.32 s (0.14 s) | The tooltip of every finished run loads the solver's module anew. That walks through the whole backend folder three times, 0.13 s on Windows | The text is kept once it is made: 0.58 s and 0.15 s |
| 4 | Two tests of `test_po_solver.py` fail on Windows | `test_takes_dropped_files` shows point 2. `test_solves_between_ghost_and_assembly` looks for the path in a JSON text, where every backslash is doubled | `json.loads(...)["mesh"]` in the second one |

Measured in the revision on Windows, with eight runs in the list: a check mark 0.18 s, a change of the theme 0.38 to 0.64 s. All 31 tests of the tab pass there.

The plot was cut off at the bottom in windows of 700 pixels and less, 1280 x 673 among them, a laptop at 150 percent. That was the first version. Without the texts below it, it is whole at every size.

## Small points

- A result that was loaded in Plotting by hand is loaded a second time by **Show in Plotting**. The session leaves that on purpose: the tab can't tell whether that dataset is as old as the file.
- In the smallest window (962 x 588 on Windows) the scroll bar hides 4 pixels of the buttons at the right edge of the entries, and the name of a run at the end of its curve reaches 4 pixels out of the picture.

## What was checked

Every result is compared with a call of the solver itself with the settings that were entered.

| Script | What it does | Linux | Windows, real windows |
|---|---|---|---|
| `tab_runs.py entered` | Six runs with entries of their own, which are changed as soon as Solve is pressed | Equal bit for bit | Equal |
| `changed` | Mesh, coating, coated part or the result's own file changes or disappears while the run waits | The run says so, the file is kept, **Use these settings** and Solve give the right result | Same |
| `stopped` | 42 runs stopped at any moment | No file stays, the next run is right | Same |
| `again` | **Use these settings** in this GRIM and in a new one, then Solve | Equal bit for bit | Same |
| `names` | Proposed names, folder, 17 odd names | Right; a name that is too long is refused with a clear message | Right |
| `plotted` | 60 changes of check marks and cuts, 96 curves | As in the files | Same |
| `shown` | **Show in Plotting**, five times and with a file solved again | Exactly these curves, no file twice | Same |
| `assembly`, `closed`, `kept`, `dropped` | Body for Assembly, closing GRIM with three runs, entries at the next start and 12 kinds of broken settings, drops on every part of the tab | Right | Right |
| `blocks` | The cases of point 1 | Right | Right |
| `once` | One file by way of a solve, a dialog and a drop | Right | Right |
| `tab_window.py sizes` | Ten states at six sizes and in the smallest window: nothing cut off, nothing over each other, with the longest names | Right | Right at 100 and 150 percent, apart from the 4 pixels above |
| `tab_window.py answers` | How long the window stands still with a mesh of 131,072 triangles, three runs and five curves of 3,600 looks | 0.28 s for a press of Solve | 0.16 s |

The older scripts for this tab (`../UPD-063/tab_use.py`, `tab_faults.py`, `shape_view.py`, `../UPD-068/rays_window.py`) are adapted to it, and all right.

All of this was done with the last revision, on `main` with UPD-074. With it also:

- All 75 test files and probes on Linux, all test files, the probes and the GHOST folder alone on Windows.
- All 2,329 recorded results are those of `main`. One test is gone, that of the warning which the owner doesn't want.
- Random use without an error: 6,253 actions in the whole program and 7,287 on this tab on Windows, and five rounds on Linux in which 100 runs were solved between the other actions (`random_use.py` now also enters looks and a mesh that fit).

## Start

`hand.py` holds what a person does with mouse and keyboard. The two scripts start with `../UPD-024_to_028/run.sh CHECKOUT ../UPD-073/tab_runs.py [PARTS]`. On Windows: `on_windows.py`, `on_windows_150.py`, and with the remedies `tried_on_windows.py`, `tried_on_windows_150.py`. For random use of this tab alone: `../../checks/random_use.py CHECKOUT OUT SEED SECONDS "PO Solver"`.
