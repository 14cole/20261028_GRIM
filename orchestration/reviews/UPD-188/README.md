# UPD-188: the cell at the mouse in Assembly's lists

- **Version:** `c60d15ec` and `dbdb9191` from the Assembly session, two commits on `main` `cc7573ce`.
- **What it corrects:** the [blue cell on Windows 11](../PC_cc7573ce/README.md) that the check on the owner's PC found. In the parts list and in the two lists of placements, the cell at the mouse looked as if it were selected.

**State: approved, in `main` since `fe6b6485`.**

## What was checked

| | `main` | first version, `c60d15ec` | now |
| --- | --- | --- | --- |
| Assembly's three lists on Windows 11, the cell at the mouse, in four themes, Windows light and dark | 24 of 24 blue | all right | all right |
| The mouse over an eye selects its part and takes the keyboard | no | **yes** | no |

- **Windows 10** has no blue cell in any version.
- **The lists look the same as in `main`, point by point**, in every theme on Windows 10 and 11: as they are, with a row selected, with the keyboard in the list, and with a part left out ([ways.py](ways.py)).
- **Dragging rows** into folders and out of the window with the real mouse, and all other checks of the folders on Windows: 197 right, 0 wrong on Windows 10 and on Windows 11.
- **The tests:** `test_only_a_selected_part_is_marked` fails for the right lists when either of the two lines is taken out. `test_the_mouse_on_an_eye_selects_nothing` fails with the first version.

UPD-187, 188 and 189 were tested together, as they stand in `main` now (tree `9bbb23e0`):

- **Windows:** all 94 test files and 14 probes pass, and random use of the whole window found no error in two runs of 5 minutes ([run](https://github.com/14cole/20261028_GRIM/actions/runs/52440823191)).
- **Linux:** all 94 test files and 14 probes pass, and random use of the PO Solver, Assembly and FREDDY tabs found no error.

## The first version, and my mistake

The rule for the cell at the mouse was my suggestion, and I had missed its side effect. With a rule that has `:hover` for the cells, Qt follows the mouse in the whole list (`viewport().hasMouseTracking()` is True, in `main` False). An eye passes each move of the mouse on to the list. The list's `mouseMoveEvent` then gives the keyboard to the eye, and its row becomes the current one. So the mouse over an eye selected that part without a click, several selected rows became one, and a field in which one typed lost the keyboard.

The correction ([trial.diff](trial.diff), taken over as it is): the rule stays, and `PartsTable.mouseMoveEvent` passes a move on only while a button is held. In `main`, moves without a button never reached the list.

Two rules without `:hover` are no better:

- `QTableView::item { border: none; }`: on Windows, the cell with the keyboard is drawn differently.
- `QTableView { selection-background-color: transparent; }`: the frame around a folder that rows are dragged to can't be seen any more. `PartsTable` draws it in that color.

## Scripts

[hover_tables.py](hover_tables.py) `CHECKOUT OUT` moves the real mouse over the lists on a Windows runner, and [on_windows.py](on_windows.py) starts it with Windows in light and in dark mode. FREDDY's tables, which had the same blue cell, are [UPD-189](../UPD-189/README.md).
