# Fourth skeptical review: UPD-205 to UPD-213

2026-12-29. Two reviewers looked for faults in the corrections of the second and third review, without knowing my own results ([brief](../../fourth_round.md)). I repeated every finding below with the scripts in [`scripts/`](scripts/). They changed nothing in GRIM.

| Area | Page | Confirmed |
| --- | --- | --- |
| ISAR, Plotting, PPT, export (UPD-205, 206, 208, 210, 213) | [plotting.md](plotting.md) | 5 |
| PO Solver, edge rule (UPD-212) | [po_solver.md](po_solver.md) | 2, and an older fault with the same cause |

Start a script with `scripts/run.sh CHECKOUT SCRIPT [ARGS]`; `PYTHON` names the Python with PySide6, `OLD` an earlier checkout to compare with.
