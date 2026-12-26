# UPD-101: files dropped with Shift held stay in their folder

Commit `c0c4bc03` of the Plotting session, on `main` 18f701fe.

**State: right.** With Shift held, Windows Explorer proposes to move the files that are dragged. GRIM accepted the move, and Explorer then removed the originals. The update answers "copy" in the list of datasets, on the plot, and in FREDDY's File Converter and Material Explorer. It refuses files that their source can only move. The PO Solver and Assembly tabs get the same with UPD-100. The fault and all measurements are in [shift_drop](../shift_drop/README.md).

| Check | Result |
|---|---|
| `../UPD-097/explorer_drop.py`: real files dragged out of a real Explorer window with the mouse, with Shift held, on Windows Server 2025 | One file and three at once on the list, one on the plot, one on each FREDDY window: every original stays, and GRIM reads each file |
| The same without a key | As before |
| All tests and probes on Windows, this update alone | 74 of 74 files, 14 of 14 probes, 5,857 random actions without an error |
| Together with the seven updates of the Assembly tab | Right, see [UPD-097](../UPD-097/README.md) |

FREDDY has its own copy of the small function for this, because it also runs without the rest of GRIM.
