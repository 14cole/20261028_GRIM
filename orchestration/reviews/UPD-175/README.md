# UPD-175: a missing file that is back is noticed

- **Version:** `44303d58`, from the Assembly session. The owner approved it, the session says. It takes up a point that was left from [UPD-170](../UPD-170/README.md).

**State: right, and merged into `main` as `47ee0340`.**

## What is new

- When a file of the vehicle was missing, for example because a network drive was away, GRIM names it. **When the file is back, GRIM notices it as soon as you come back to its window.** Before, it went on asking for the file until something was changed, checked or built.
- A vehicle that is opened while the file with its placements can't be read keeps the responses of its parts.

As before, a points CSV that you changed is not read by itself. GRIM says so and offers **Read it again**.

## Checked

The code and its tests read in full, and a script in GRIM's window: [back_again.py](back_again.py).

| | Result |
| --- | --- |
| Each file of the rocket renamed, or deleted and copied back, and the whole folder renamed: 15 cases | ready again after one return to the window, with the same view and the same field, and still saved. Before, 13 of the 15 went on asking |
| A vehicle opened while a file is gone | all parts are there, and it is ready once the file is back |
| Unsaved changes, and another file chosen in the meantime | they stay |
| A folder that you may not enter for a while | right again once you may |
| 560 random steps with files removed and brought back | the same field in the end |
| Each return to the window | 0.01 s on a normal drive, and 0.9 s on a drive that takes 50 ms for each question (0.4 s before) |

## Corrected since

None of these gave a wrong result, and all three were older than this update. [UPD-176](../UPD-176/README.md) has corrected them:

- A build was refused once when the same output name was confirmed again: "output was created after Assembly validation". The next click worked. [same_name.py](same_name.py) repeats it, and [same_name.diff](same_name.diff) was a trial of a correction.
- While a response was missing, its summary showed Python's own words, such as "[WinError 2] The system cannot find the file specified".
- The same words stood in the line above **Save as** when the view was drawn while the vehicle's own file with the placements was gone.

## Tests

The figures stand on the page of [UPD-171](../UPD-171/README.md#tests).
