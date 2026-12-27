# UPD-122: the calculations of the PO Solver and Assembly move out of GHOST's folder

- **All tabs:** `fe21691a`, on top of `main` 8ff791bb. Made by the orchestrator session at the owner's request of 2026-12-27.

**State: right.** The window looks the same and all results are the same. One button that never worked now works. 62 files, of which 31 only changed their place.

## Where things are now

| What | Was in `tools/GHOST` | Is in `GRIM_Backend` |
|---|---|---|
| Assembly's calculation: reading and checking parts, placing them, adding the fields, the scripts for feature files and their templates | `ghost_backend/assembly`, `io`, `validation`, `geometry/templates` | `assembly/calculation` |
| The PO solver | `ghost_backend/assembly/mesh_estimate.py`, `coated_skin.py`, `estimate_advice.py`, `ray_view.py`, `round_body.py` | `po/calculation` |
| Surface meshes: reading, quality, outward sides, axes | `ghost_backend/geometry/surface.py`, `exodus.py`, `quality.py`, `orientation.py`, `frames.py` | `geometry` |
| Their six test files | `tests` | `tests` |

GHOST's own code went from 108,756 to 95,822 lines, and its tests from 14,986 to 5,889.

Three files stay in GHOST, because its own programs use them: `assembly/fields.py`, `line_expansion.py` and `components.py`. The shadow tracing in `geometry` stays as well. GRIM imports them from there. GHOST imports nothing from the moved files, and its folder still runs alone.

New: `GRIM_Backend/docs/PO_SOLVER_METHOD.md` says how the PO solver calculates. That text was in GHOST's `NUMERICAL_METHODS.md`.

## What a user can notice

- **"Check model validation study…"** on Assembly's Interference page works. Until now it always ended with "The selected GHOST backend does not contain feature_family_validation.py". A new test presses the button.
- The five scripts for feature files start from their new place, for example `python GRIM_Backend/assembly/calculation/create_feature_manifest.py`.
- Batch and cluster results record a fingerprint of GHOST's code. It is another one now, because the folder holds fewer files. Nothing depends on it.

## Tests

| Check | Result |
|---|---|
| Linux | 78 of 78 test files, 14 of 14 probes. 2,313 recorded results, all identical to `main`. Only two lists of files differ, as they should |
| Windows ([run](https://github.com/14cole/20261028_GRIM/actions/runs/52049256694)) | 78 of 78 test files, 14 of 14 probes. One file needed a second look, see below the table |
| GHOST's folder alone on Windows, Python 3.13 | 281 tests right, with the four files of window tests left out there as before. Then the 138 tests of the moved calculations that need no window: right |
| `main` 34129871 itself, after the merge ([run](https://github.com/14cole/20261028_GRIM/actions/runs/52051178686)) | Right, with its new step for the moved calculations |
| My scripts for real windows, on Windows | Right, and line for line as before. The four mouse checks that never work on the test machine are the known ones |
| Random use on Windows | 7,805 actions. One error, older than the move, see below |
| All tabs and pages before and after ([same_look.py](same_look.py)) | 13 of 14 pictures the same dot for dot. The Python tab shows a script with the name of the folder in which I ran it. 2,866 texts are the same, apart from the free memory |
| A vehicle saved before the move ([saved_vehicle.py](saved_vehicle.py)) | Opens, and its result is the same bit for bit, built with and without the window |
| GRIM without a GHOST folder | The same messages as before |
| The new version copied over the old folder, with the 35 old files of both updates left behind | GRIM starts, gives the same results, and its own diagnosis says READY |
| Time to open the window and each tab ([every_tab.py](every_tab.py) opens them) | The same: window 1.3 s, PO Solver 0.16 s, Assembly 0.48 s, GHOST 0.39 s |
| Every moved module imported first and alone, without Qt | Works |
| Every name that the code takes from GRIM's own modules ([names.py](../../checks/names.py)) | All exist: 5,857 imports, of which 2,283 only run inside a function, and 1,624 uses such as `workflow.name` |
| GHOST's own packages | 25 files fewer, exactly the moved ones |
| Links and file names in the guides, spelling, line ends | Nothing found |
| Open work of a session, merged with the move | git carries changes in moved files to the new places without a conflict |

The Windows run ends as failed because of my test program. GRIM's and FREDDY's tests each have a file `test_dropped_files.py`, and both used the same result file. They ran at the same time, and the second one deleted the result of the first. Both passed, and passed again alone. The program now gives each its own result file.

## Found on the way, not from the move

**PO Solver tab, small:** a click on "Solve the round body with GHOST" right after another mesh was read can raise `KeyError: 'rest'`. It needs four things: the mesh before had blocks, a part of the skin is coated from a mesh of its own, the name of the result was typed, and the click falls into the 0.15 seconds before the tab has looked at the new mesh. The checkbox is set, and the view is right 0.4 seconds later. `main` before the move does the same ([ghost_checkbox.py](ghost_checkbox.py)). `_with_ghost` in `GRIM_Backend/po/workspace.py` is the only place that draws the shape without `_tell_the_skin()` before it. It goes to the Assembly session.

## How the move was made

`move.py` in [structure](../structure/README.md) makes the whole move from a clean checkout of `main` 8ff791bb, with every changed line in `move_edits.py` and `move_guides.py`.
