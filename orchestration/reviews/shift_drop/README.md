# Files dropped on GRIM with Shift held can disappear from their folder

Found on 2026-12-26 in the review of UPD-097. `main` has the fault as well.

While Shift is held, Windows Explorer proposes to move the files that are dragged. GRIM answers with `event.acceptProposedAction()`, which accepts the move, and Explorer then removes its own files. GRIM has loaded them by then, so nobody notices. Files from a local disk were in the recycle bin. A file from a network path was not there either.

Explorer can't remove a file that a program still has open: such a file stayed, also after it was closed. GRIM opens a dropped file at once to read it, so it is a matter of timing whether the original goes.

`../UPD-097/explorer_drop.py` drags real files out of a real Explorer window with the mouse, on Windows Server 2025 (the build of Windows 11 24H2):

| Dropped with Shift held on | Original gone, as it is now | With both patches |
|---|---|---|
| List of datasets, one file | in 4 of 5 runs | in 0 of 3 |
| List of datasets, three files at once | in 0 of 5 | in 0 of 3 |
| Plot | in 4 of 5 | in 0 of 3 |
| PO Solver tab | in 5 of 5 | in 0 of 2 |
| Assembly tab, since UPD-097 | in 3 of 3 | in 0 of 2 |

Two of the five runs were with `main` 18f701fe, the others with the open updates up to UPD-099. Without a key the file always stayed.

FREDDY's file converter and its Material Explorer have the same lines. They were not tried with Explorer.

## Remedy

Every handler answers "copy", whatever was proposed:

```python
event.setDropAction(Qt.DropAction.CopyAction)
event.accept()
```

| Patch | Files |
|---|---|
| `../UPD-097/drop.diff` (with other corrections of UPD-097 and 098) | `GRIM_Backend/assembly/workspace.py`, `GRIM_Backend/assembly/tree.py`, `GRIM_Backend/po/workspace.py` |
| `others.diff`, also fits `main` as it is | `GRIM_Backend/ui/app.py`, `GRIM_Backend/ui/dataset_sidebar.py`, `tools/FREDDY/ibc/converter_dialog.py`, `tools/FREDDY/ibc/material_explorer.py` |

Text boxes are not affected: they pass a dropped file up to the main window. The list of slides on the PPT tab takes nothing from outside.
