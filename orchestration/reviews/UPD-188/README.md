# UPD-188: the cell at the mouse in Assembly's lists

- **Version:** `c60d15ec` from the Assembly session, one commit on `main` `cc7573ce`. It corrects the [blue cell on Windows 11](../PC_cc7573ce/README.md) in the parts list and in the two lists of placements.

**State: one correction asked for, with a tested trial.** The blue cell is gone. But the rule for it, which I had suggested, has a side effect that I missed: when the mouse is over an eye in the parts list, that part gets selected, without a click.

## What is wrong

With the real mouse on Windows 11, and on Linux ([hover_tables.py](hover_tables.py), [ways.py](ways.py)). `main` does none of this:

- **The mouse over an eye selects its part**, and the page changes to it.
- **Several selected rows** become one when the mouse is over the eye of one of them.
- **A field in which you type loses the keyboard** to the eye.

**Cause:** with a rule that has `:hover` for the cells, Qt follows the mouse in the whole list (`viewport().hasMouseTracking()` is True, in `main` False). An eye passes each move of the mouse on to the list. The list's `mouseMoveEvent` then gives the keyboard to the eye, and its row becomes the current one.

## The trial

[trial.diff](trial.diff), against `c60d15ec`: the rule stays. `PartsTable.mouseMoveEvent` passes a move on only while a button is held. In `main`, moves without a button never reached the list.

```python
        if event.buttons() and not self._arrow_held:
            super().mouseMoveEvent(event)
```

| | `main` | `c60d15ec` | trial |
| --- | --- | --- | --- |
| Assembly's three lists on Windows 11, the cell at the mouse, in four themes, Windows light and dark | 24 of 24 blue | all right | all right |
| The mouse over an eye selects its part and takes the keyboard | no | **yes** | no |

- **Windows 10** has no blue cell in any version.
- **The lists look the same as in `main`, point by point**, in every theme on Windows 10 and 11: as they are, with a row selected, with the keyboard in the list, and with a part left out.
- **Dragging rows** into folders and out of the window with the real mouse, and all other checks of the folders: 197 right, 0 wrong on both systems.
- **A new test**, `test_the_mouse_on_an_eye_selects_nothing`, fails with `c60d15ec` and passes with the trial. It needs GRIM's theme: without it, the eyes don't pass the mouse on.
- All 175 tests of `test_assembly_grim` pass with the trial.

Two rules without `:hover` are no better:

- `QTableView::item { border: none; }`: on Windows, the cell with the keyboard is drawn differently.
- `QTableView { selection-background-color: transparent; }`: the frame around a folder that rows are dragged to can't be seen any more. `PartsTable` draws it in that color.

## What is right

- The complete runs of `c60d15ec` pass on Windows and Linux, and so does random use.
- `test_only_a_selected_part_is_marked` fails for the right lists when either of the two lines is taken out.

## FREDDY

The tables File summary and Raw values in FREDDY's Material Explorer have the same blue cell. There, the rule alone is enough, because no cell holds a button: [freddy_trial.diff](freddy_trial.diff), against `main`. With it, all is right on Windows 11, and FREDDY's 123 tests pass. That one is for the FREDDY session.
