# Warnings and errors that are hard to read on Windows Classic

- **Version:** `main` 0a22ef08, checked on 2026-12-27.
- **Approved by the owner:** point 1, the PO Solver tab. The others have the same fault and were found while checking.

These texts have fixed colors that were chosen for the dark themes. Windows Classic has light backgrounds, #d4d0c8 and white. The numbers are the contrast between a text and what is behind it: 1 can't be seen, and 4.5 is the least for normal letters in the usual accessibility rules.

| | Color | Windows Classic | Dark themes |
| --- | --- | --- | --- |
| **1. PO Solver tab** (Assembly session): warnings under **Mesh units** and under **Material** | #d97706 | **2.1** | 4.6 to 5.9 |
| The error above **Solve** | #d65a4a | **2.5** | 3.8 to 4.8 |
| **2. Assembly tab** (Assembly session): the colored words that **Display** shows | six colors | **1.1 to 1.9** | 4.9 to 12.9 |
| **3. Combine datasets…** (Assembly session): "auto", "field +" and "power +", and datasets without data | four colors | **2.1 to 3.7** | 4.0 to 8.7 |
| **4. Plotting** (Plotting session): "Analysis unavailable: …" above the phase and polarization views | #d99c35 | **1.6** | 6.1 to 7.8 |
| The error in the settings of **Sector Stats** | #c75050 | **2.9** | 3.3 to 4.2 |

[faint_warnings.py](faint_warnings.py) brings up each text in the real window, in all four themes, and measures it. It also changes the theme while a text is shown.

## A correction for point 1

[proposed.diff](proposed.diff) is a trial for the PO Solver tab, and its 52 tests pass with it. On Windows Classic, warnings get #92400e (contrast 4.6), as in the Assembly tab, and errors get #991b1b (5.4), as in Assembly's 3-D view. The dark themes keep their colors. The texts also change when the theme changes while they are shown.
