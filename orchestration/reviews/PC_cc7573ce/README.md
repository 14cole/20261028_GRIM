# The owner's Windows PC with `main` cc7573ce: the cell under the mouse in Assembly's parts list

The [check on the owner's PC](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8170247010) of 2026-12-29 found everything right but for one small flaw: in Assembly's parts list, the cell under the mouse turns bright blue, in every theme. It looks like a second selected part, and on Windows Classic its letters are hard to read.

**Repeated on a Windows runner with the real mouse** ([hover_cells.py](hover_cells.py), [on_windows.py](on_windows.py)): on Windows 11 (Server 2025) the cell of the name goes from `#172554` to `#0272cc` on Dark and from white to `#1171c4` with black letters on Windows Classic. On Windows 10 (Server 2022) nothing changes at the mouse.

**Cause:** in a table whose rows have two colors, the Windows 11 style of Qt fills the cell under the mouse with the color for selections, which GRIM's themes don't set for tables. In a table of one color, such as the Datasets, it only makes the cell a little lighter. Five tables have rows of two colors: the parts list (`assembly/vehicle_ui.py`), the two lists of placements (`assembly/panel.py`), and File summary and Raw values in FREDDY's Material Explorer.

**My first trial has a side effect, so don't use it:** [trial.diff](trial.diff), one rule with `:hover` in `ui/theme.py`. It takes the blue away, but then the mouse over an eye in the parts list selects that part, without a click. This page said that only the eye itself changes, "which is a button". That was wrong.

**The better way**, tested on Windows 10 and 11, is on the page of [UPD-188](../UPD-188/README.md).
