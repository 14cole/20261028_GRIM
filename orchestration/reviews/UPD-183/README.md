# UPD-183: materials are chosen faster in the PO Solver tab

- **Version:** `6706dffd`, from the PO Solver session. The owner approved it ("Build the materials change and the plot zoom").

**State: approved.** No fault found.

## What is new

1. **Drop a material file on a block**, on its line or on the block itself in the view. While the file is dragged, the block that would take it is outlined. Beside the blocks, or with several material files at once, the drop is refused. Before, every CSV file opened the window "Label columns for GRIM", and it still does if it is no material.
2. **All blocks**, a line above the blocks, gives all of them one material. It reads **Mixed** while they differ. A mesh without blocks has no such line.
3. **The window for a material file** starts beside the mesh, then beside the last material, or at the file that the line already has.

No number changes: a dropped material gives the same levels as a chosen one.

## Checked

**[drops.py](drops.py)** sends drags to the real window as Qt gets them from the system. Each block has a pure color of its own meanwhile, so the picture itself tells which block a person sees under the pointer.

- About 330 random drags on Linux and 290 on each of two Windows versions, at 100, 125, and 150 percent: at every stop the right block is outlined, and at the end exactly that block has the material. That also holds from other sides, zoomed in, with a hidden block, for a coated part, and for a body without blocks.
- Every other file goes where it went before: tables, dielectrics, results, meshes, folders, links, missing and empty files.
- 2,000 random files: GRIM takes exactly those for a material that the solver can read.
- **All blocks** with 40 random mixtures, by mouse and keyboard, and after a restart. A run that goes on keeps the materials it began with.
- Four themes in three window sizes: nothing is cut off, no scroll bar.

**[explorer_drag.py](../../checks/explorer_drag.py)** drags files with the real mouse out of a real Explorer window, plain and with **Shift**, where Explorer would move the file. On Windows Server 2022 and 2025: onto blocks, lines, **All blocks**, and places that take nothing, 12 of 12 right each. The same onto the Assembly tab and the list of datasets, 6 of 6 each. The file always stays in its folder.

## Tests

See [UPD-184](../UPD-184/README.md#tests): both were tested together.
