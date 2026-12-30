# UPD-249, Plotting: the coherent mean of a merge refuses files with opposite time signs

Commit 628d066fe4448066b25b1350b4d2fab1b3ab19d0. The last open point of the [review of UPD-246](../UPD-246/README.md).

**Result: right.** One line in `stitch_many`, the check that Coherent + makes.

**The fault:** Coherent +, - and / refuse two files that declare opposite time signs. **Join / Merge...** with "Average coherent complex field" averaged them, with only a note in the History column. A target of 0 dBsm then read between -40 and 0 dBsm.

## Checked

- [`opposite_signs.py`](../UPD-246/opposite_signs.py): the coherent mean is refused, whether the sign stands in `time_convention`, `phase_reference` or `amplitude_convention`. All other lines are the same as before.
- [`merge_random.py`](merge_random.py): two to four files, each with a random sign, field and spelling, or none. 9,924 merges: refused exactly when two files declare opposite signs, else the same numbers as the mean by hand. In `main` 2,117 of 7,887 were wrong.
- [`joined_signs.py`](../UPD-246/joined_signs.py): Join and the other ways of Overlap still take such files. The levels are right, and the History column says that the files declare different time conventions. In Azimuth vs. Downrange a target then stands on opposite sides of the center in the looks of the two files.
- The tests of conventions, overlaps, phase centers and cross-polarization pass.

## Start

    python -W ignore merge_random.py CHECKOUT SEED SECONDS
