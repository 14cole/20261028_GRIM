# UPD-189: the cell at the mouse in FREDDY's tables of materials

- **Version:** `1265805c` from the FREDDY session, one commit on `main` `cc7573ce`: two lines in `tools/FREDDY/ibc/material_explorer.py` and a test.
- **What it corrects:** on Windows 11, the cell at the mouse in the Material Explorer's three tables (Compare at frequency, File summary, Raw values) looked as if it were selected, as in [Assembly's lists](../UPD-188/README.md).

**State: approved, in `main` since `c01fce49`.**

## What was checked

[material_tables.py](material_tables.py) with the real mouse on Windows runners, with Windows in light and in dark mode, inside GRIM in all four themes and in FREDDY's own window in dark and light:

| Cells at the mouse | `main` | now |
| --- | --- | --- |
| Windows 11 | 36 of 36 wrong: blue, violet or navy like a selected cell | 36 of 36 right: the mouse changes no point of the picture |
| Windows 10 | not affected | 36 of 36 right |

- **Without the mouse, the tables look the same as in `main`**, point by point, on Windows 11: 36 of 36, with a row selected and without.

- The rule for the cell at the mouse makes Qt follow the mouse in the table. In Assembly's parts list that had a side effect, because its eyes pass the mouse on. FREDDY's tables have no buttons in their cells, so nothing is selected by the mouse there.
- **The new test** `test_the_cell_at_the_mouse_does_not_look_selected` imitates Windows 11 and fails without the two lines.
- **The PPT tab's lists** also have rows in two colors. The mouse changes nothing there in `main` either, so they need no correction.

UPD-187, 188 and 189 were tested together, as they stand in `main` now (tree `9bbb23e0`):

- **Windows:** all 94 test files and 14 probes pass, and random use of the whole window found no error in two runs of 5 minutes ([run](https://github.com/14cole/20261028_GRIM/actions/runs/52440823191)).
- **Linux:** all 94 test files and 14 probes pass, and random use of the PO Solver, Assembly and FREDDY tabs found no error.
- **FREDDY:** all 124 tests pass, also when its folder stands alone.
