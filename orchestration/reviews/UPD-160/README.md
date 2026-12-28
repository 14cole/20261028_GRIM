# UPD-160: less text in the Assembly tab

- **Version:** `50fe57c0` with the corrections of `55e2723c`, from the Assembly session. The owner asked for it and approved it, the session says.

**State: right, and merged into `main` as `3c37588e`.**

## What is new

- **Checks and options shows what needs a look, and only when there is something.** Before a check, the page of the example vehicle has 18 words in place of 49. After it, 81 in place of 123.
- **What is rarely needed stands under Advanced**, which is closed at first: check the placements without building, single points and lines, the tolerances, the table of every placement check, and the notes for the record.
- **Placements that the radar never sees are listed by themselves**, and a click on a row marks the point or line in the 3-D view. The list is there only when there are any.
- **Show me** goes to the field that still needs an entry, also one that is scrolled out of view or in a closed section.
- **A mesh or a body response that another program has saved again is read again** when you come back to GRIM's window. What you entered stays. There is no **Redraw** button anymore.
- **A damaged response file is named**, with what to do about it.

No result changes, and no calculation is touched.

## Checked

The code and its tests read in full, and two scripts in GRIM's window: [less_text.py](less_text.py) and [read_again.py](read_again.py).

| | Result |
| --- | --- |
| Both tables against the plan that was checked, and a click on each row | the right values, and the right place marked |
| **Show me** for everything that can be missing or wrong | the field can be seen each time, also in the windows where it failed at first |
| The texts through a check, a build, a canceled and a failed one, a new and a saved vehicle | say what is true |
| 3,000 points in the tables | checked in 5 seconds, the window still for 0.2 seconds at most |
| Files changed by another program: longer, shorter, half written, empty, gone, held by another program, changed during a check | the view and the build are those of the new file, or GRIM says what is wrong. All 56 entries of the tab stay |
| Low and narrow windows with everything open | nothing cut, each control can be reached |
| Random steps in the tab | no error |

## Corrected on the way

- A mesh saved again under its name stayed in the view as it was, and the way to read it again had gone with the **Redraw** button.
- After a canceled check, the tab said "Check canceled" over a view that looked checked.
- **Show me** left the field for the shadow ray bias out of view in windows of medium height.
- For a damaged response file, GRIM gave only the message of the library that reads it.

## For later

Neither of these gives a wrong result:

- A body response that another program holds locked at the moment when GRIM reads it is called damaged, until it is saved again.
- After a changed file was read again, the vehicle counts as modified, although you changed nothing.

## Tests

UPD-160 to 163 were tested together, as they are in `main` now.

| | Result |
| --- | --- |
| Complete run on Linux | 96 of 96 files, 1,139 tests. All 2,309 recorded results are the same as before |
| Complete run on Windows | 82 of 82 test files, 14 of 14 probes |
| Random use of the whole window on Windows | 7,009 actions without an error |
| The scripts of this page and of [UPD-161 to 163](../UPD-161/README.md) on Windows 10 and 11 ([on_windows.py](on_windows.py)) | right on both. In one run on Windows 10 the window stood still for 0.66 seconds while a PO run used all cores; in the others it was 0.4 seconds at most |
