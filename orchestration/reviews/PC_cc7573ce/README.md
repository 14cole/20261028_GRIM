# The owner's Windows PC with `main` cc7573ce: the cell under the mouse in Assembly's parts list

The [check on the owner's PC](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8170247010) of 2026-12-29 found everything right but for one small flaw: in Assembly's parts list, the cell under the mouse turns bright blue, in every theme. It looks like a second selected part, and on Windows Classic its letters are hard to read.

**Repeated on a Windows runner with the real mouse** ([hover_cells.py](hover_cells.py), [on_windows.py](on_windows.py)): on Windows 11 (Server 2025) the cell of the name goes from `#172554` to `#0272cc` on Dark and from white to `#1171c4` with black letters on Windows Classic. On Windows 10 (Server 2022) nothing changes at the mouse.

**Cause:** in a table whose rows have two colors, the Windows 11 style of Qt fills the cell under the mouse with the color for selections, which GRIM's themes don't set for tables. In a table of one color, such as the Datasets, it only makes the cell a little lighter. Three tables have rows of two colors: the parts list (`assembly/vehicle_ui.py`), the list of placements (`assembly/panel.py`), and the raw values in FREDDY's material window.

**A trial:** [trial.diff](trial.diff), one rule in `ui/theme.py`. It takes the mark at the mouse away for tables whose rows have two colors.

With it, on Windows 11 and Windows 10, light and dark, no cell of the parts list changes at the mouse in any of the four themes, apart from the eye, which is a button. The letters keep a contrast of 10.9 or more. The Datasets keep their lighter cell.

**Also needed:** a test that the sheet of each theme has the rule, and that a table with rows of two colors gets it.
