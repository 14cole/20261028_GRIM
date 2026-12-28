# UPD-184: the plot of the PO Solver tab can be zoomed

- **Version:** `c4a8e1e5`, from the PO Solver session, on top of [UPD-183](../UPD-183/README.md). The owner approved it ("Build the materials change and the plot zoom").

**State: approved.** No fault found.

## What is new

1. **The wheel zooms** in on what is under the pointer, **a drag moves** the plot, and **a double click** shows all of it again.
2. **The zoom stays** when another run, frequency, elevation, or polarization is shown, with exactly the same limits. All of the plot is shown again along another axis, or when no curve runs through the part.
3. One sees no farther out than all samples and levels, and no closer than two samples and 0.5 dB.
4. **A click still picks the look** for **Show bounces**. In a zoomed plot it does so after the time for a double click.
5. Below 12 degrees the azimuth axis has steps of 1, 2, or 5.

**Show in Plotting** hands over the same as before.

## Checked

**[zoom.py](zoom.py)** uses the real window with four runs of the example rocket that have other looks and materials, and sends real events of the mouse. What is shown at first comes from a new plot of the same runs.

- 1,070 random steps on Linux and 450 on each of two Windows versions, at 100, 125, and 150 percent: the wheel in small and large steps, drags, other runs, frequencies, elevations, polarizations, axes, themes, and sizes. The place under the pointer stays under it, the plot follows a drag, and both stop at the ends. The zoom stays or goes exactly as described.
- Clicks, shaky clicks, right clicks, drags, and double clicks, zoomed or not: the right look is picked, or none.
- 40 random zooms: the numbers at both axes are right and all different, and so are the levels next to the pointer.
- Odd situations: the wheel in the middle of a drag, another run or no run at all in the middle of a drag, letting go outside the window, the mouse beside the axes.

## Tests

For UPD-183 and 184 together on `main` 29f44f14:

| | Linux | Windows |
| --- | --- | --- |
| Test files | 93 of 93, with 1,252 tests, 5 of them new | 93 of 93, together with UPD-182 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against `main` | 2,308 identical, none changed | |
| The scripts above | right | right on Windows Server 2022 and 2025 |
| Random use of GRIM | | 8,904 actions in all tabs, and more in this one: no error |

The tests also pass on a system without fonts. The complete runs with all four updates of this round are listed with [UPD-185](../UPD-185/README.md#tests).
