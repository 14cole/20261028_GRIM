# UPD-146 and 147: plain names in the Assembly tab

- **Versions:** `8b3b1966` (UPD-146) and `408cc131` (UPD-147), from the Assembly session. The owner approved them, the session says.

**State: right, and merged into `main` as `5611a9cc` and `d47a0b54`.**

## What is new

- **x, y and z in place of nose, tail, left and right** (UPD-146), because the sides depend on how the body lies in its mesh. The camera has the views "From +y (x–z)", "From +x (y–z)" and "From +z (x–y)". The ranges in Results are +x, +y, −x and −y. Only the names changed, and no angle, default or number.
- **The check mark of a chosen part can be seen on Windows Classic** (UPD-146).
- **The list behind Choose which…** shows whole and plain names (UPD-147), such as "bay seams (2)" in place of "dataset_id: bay_sea…". The search finds a name with spaces or underscores.

## Checked

In the real window on Linux, on the rocket, and on Windows Server 2022 and 2025 ([sides.py](sides.py), [plain_names.py](../UPD-147/plain_names.py), [on_windows.py](../UPD-144/on_windows.py)):

| | Result |
| --- | --- |
| Each view of the camera looks from the side that it names | Right |
| Bodies that shine toward one side only, in files that see the mesh's +y at azimuth 90, 0 and 40: Results finds the peak in the range of that side | Right, 12 of 12 |
| The words for 4,000 random directions, such as "+x and −z" | Right |
| All 346 texts of the tab | None says nose, tail, left or right for a side of the vehicle |
| The list behind **Choose which…** at four window widths, two themes, with usual names and with a very long one | Names whole where there is room, the **Use** boxes always in view |

## Check marks in other lists

The session asked whether lists of other tabs have the same fault ([check_marks.py](check_marks.py)). **On Windows they don't:** the marks and boxes in the lists of PPT, FREDDY and Assembly's Interference page can be seen in all four themes, in chosen rows and others. On Linux, Qt draws them in another way: there, a mark in a chosen row can hardly be seen on Windows Classic, and an empty box can't be seen on the dark themes.

## Tests

The same runs as for [UPD-143](../UPD-143/README.md).
