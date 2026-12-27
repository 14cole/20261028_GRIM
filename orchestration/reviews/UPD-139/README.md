# UPD-139: texts and arrows of the Assembly and PO Solver tabs can be read on Windows Classic

- **Version:** `9659476a`, from the Assembly session. The owner approved it.

**State: right, and merged into `main` as 3cb0dc15.**

## What is new

Many colors were chosen for the dark themes and were hard to see on the light backgrounds of Windows Classic ([what was found](../warning_colors/README.md)). Now each of them has one shade for light and one for dark themes. The numbers are the contrast to what is behind the text or the arrow. 4.5 is the least for normal letters in the usual accessibility rules, and 3 for symbols and lines.

| On Windows Classic | Before | Now |
| --- | --- | --- |
| **PO Solver:** warnings about the mesh and a coated part | 2.1 | 4.6 |
| **PO Solver:** the error above **Solve** | 2.5 | 5.4 |
| **Assembly, 3-D view:** the arrows that **Display** shows, and the mark on the right side of a line | 1.1 to 1.9 | 4.5 to 5.1 |
| **Assembly, Display:** the words of the key | 1.1 to 1.9 | 13.7 |
| **Combine datasets…:** "auto", "field +", "power +", and datasets without data | 2.1 to 3.7 | 6.7 to 7.1 |

- In the key, only the symbols have the colors of the 3-D view now. The words have the color of all other texts, in every theme.
- Colors follow when the theme changes while they are shown. Until now, only some did.
- No calculation changes.

## Checked

In the real window, on a rocket with an inlet, four latches and a joint, on Linux and on Windows Server 2022 and 2025 ([theme_colors.py](theme_colors.py), [on_windows.py](on_windows.py)):

| | Result |
| --- | --- |
| Contrast of every arrow, mark, word and mode in all four themes: at the start, after each change of theme, and with arrows hidden and shown again | Right: 4.5 or more everywhere |
| The arrows, the key above the view and the square in the table of the line have the same colors | Right |
| The 3-D view on the three dark themes, compared with `main` before | The same, dot for dot |
| GRIM started in Windows Classic, or changed to it later | The same picture |
| Camera, chosen part, next step, the tree of Combine datasets: nothing moves, and nothing counts as changed | Right |
| The vehicle built with Windows Classic and with Dark on | The same field |
| Warnings and errors of the PO Solver tab ([faint_warnings.py](../warning_colors/faint_warnings.py)) | Right, but for the point below |

## For later

- **The error above Solve on Neutral Dark** keeps its color with a contrast of 3.8. The session told the owner.
- **The symbols for Points and Lines** in the key are light on Windows Classic (1.4), because points and lines in the 3-D view have these colors. They are thick, and the words beside them can be read.
- **Older trifle:** the Mode column of **Combine datasets…** cuts "power +" to "powe…".

## Tests

On `main` 66b4e975:

- Linux: 94 of 94 files, 1,080 tests, one of them new. All 2,312 recorded results are the same as in `main` before.
- Windows: 80 of 80 test files and 14 of 14 probes. Random use: 7,354 actions without an error. My scripts on Windows Server 2022 and 2025: 345 points right on each, and only the first two points above.
