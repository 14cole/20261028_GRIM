# UPD-181: FREDDY's reports in Excel, a readable picture of the layers, no lines cut off

- **Version:** `3c8359be`, from the session that looks after FREDDY. It corrects what [the check on the owner's Windows PC](../PC_b00f9b82/README.md) found in FREDDY.

**State: right, and merged into `main` as `29f44f14`.**

## What is new

1. **Excel shows the signs right** (±, ε, μ, Ω, °) in the tolerance report, in **Export comparison CSV**, and in the curves of the **Thickness** page. The notes of the tolerance report stay in one cell each. The numbers have 12 digits instead of up to 17, so Excel has no reason to ask about large numbers.
2. **Picture of the layers:** the label of a sheet stands in a row of its own, with the dashed line on both sides. Sheets alone share the height. A label without room is left out instead of covering another one.
3. **Lines that are too long** lose their middle instead of their end: the selected candidate in **Inverse Design**, and the messages at the bottom of the tab. So the name of an exported file can be seen, and hovering shows the whole line.
4. **On Windows,** no white line stands after "Ready" any more. The theme Windows Classic keeps the frame around the message on purpose.

No result changes. The IBC and angle files for GHOST are the same as before, byte for byte.

## Checked

**The reports.** [reports.py](reports.py) exports every kind of CSV from the real window for random stacks, with the version before and with this one, and compares them value by value:

- 11 stacks: 76 files for solvers, all the same byte for byte. 75 reports with 42,355 numbers: each is the old number rounded to 12 digits, a difference of at most 5 parts in 10¹². All texts are the same.
- [freddy_tables.py](../PC_b00f9b82/freddy_tables.py) looks at the files as Excel does: 8 of 8 right, before 3 of 8.
- FREDDY's and GHOST's own readers take and refuse the same files as before. GHOST takes the IBC files and refuses the reports.

**The window.** [lines.py](lines.py) and [layer_labels.py](../PC_b00f9b82/layer_labels.py):

- Three stacks in all four themes, with up to five sheets, on Windows also at 150 percent: every label can be read.
- Long messages in three widths of the window, on Windows also at 125 and 150 percent: the dots begin where the text is wider than the line, a long message doesn't widen the window, and nothing is painted again and again.
- Projects saved by older versions open, and give the same files.

The three new tests of FREDDY fail on the version before.

## Tests

| | Linux | Windows |
| --- | --- | --- |
| Test files | 93 of 93, with 1,247 tests | 93 of 93 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against the version before | 2,308 the same, none changed | |
| The scripts for FREDDY's pages | all right | all right on Windows Server 2022 and 2025: 209 checks on each |
| Random use of GRIM | 3,308 actions on the FREDDY tab, no error | 6,853 actions in all tabs, no error |

Two of my own scripts had to learn that a report now begins with the mark for Excel. Their parts were repeated on Windows.

**Not checked:** Excel itself. The files begin with the same mark as Assembly's table, which Excel on the owner's PC showed right.
