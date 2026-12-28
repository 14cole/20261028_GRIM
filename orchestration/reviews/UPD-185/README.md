# UPD-185: the arrow of Sector Stats stands apart from its text

- **Version:** `ae6041b1`, from the Plotting session, on top of [UPD-182](../UPD-182/README.md). It corrects a flaw that the check on the owner's PC had shown.

**State: approved.** No fault found.

## What is new

**Sector Stats** is 104 instead of 92 px wide in the three dark themes, and 109 instead of 100 px in Windows Classic. The arrow of its menu no longer touches the last letter. No other button changes. At three window widths the plot buttons need one row more than before.

## Checked

**[arrow.py](arrow.py)** measures in the picture of the button where the last letter ends and where the arrow's field begins, in all four themes at 100, 125, and 150 percent. On Linux the distance was 0 px in the dark themes and 4 px in Windows Classic. Now it is 12 and 13 px. On Windows, with its own letters: 8 to 14 px, at 100, 125, and 150 percent.

In windows from 1,024 to 1,928 px wide, in steps of 8, all ten plot buttons are inside their panel, wide enough, and beside each other.

## Tests

For UPD-182 to 185 together on `main` 29f44f14, the version that is merged:

| | Linux | Windows |
| --- | --- | --- |
| Test files | 93 of 93, with 1,259 tests, 12 of them new | 93 of 93 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against `main` | 2,307 identical; 1 changed, a mask loaded with one flip ([UPD-182](../UPD-182/README.md)) | |
| `arrow.py` | right | right on Windows Server 2022 and 2025 |
| Random use of GRIM | 884 actions, no error | 7,806 actions, no error |
