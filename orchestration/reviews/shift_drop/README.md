# Files dropped on GRIM with Shift held are removed from their folder

Found on 2026-12-26 in the review of UPD-097. `main` has the fault as well.

While Shift is held, Windows Explorer proposes to move the files that are dragged. GRIM answers with `event.acceptProposedAction()`, which accepts the move, and Explorer then removes its own files. GRIM has loaded them by then, so nobody notices. Files from a local disk were in the recycle bin. A file from a network path was not there either.

`../UPD-097/explorer_drop.py` drags real files out of a real Explorer window with the mouse, on Windows Server 2025 (the build of Windows 11 24H2):

| Dropped on | Shift held, now | Shift held, with both patches | No key |
|---|---|---|---|
| List of datasets | gone | stays | stays |
| Plot | gone | stays | not tried |
| PO Solver tab | gone | stays | not tried |
| Assembly tab, since UPD-097 | gone | stays | stays |
| A plain window that answers "copy" | stays | stays | not tried |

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
