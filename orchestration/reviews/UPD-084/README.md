# UPD-084: the four merge policies of Join, across a full turn

Commit `2564a522` of the Plotting session, on top of UPD-081. The owner agreed to it on 2026-12-25 ("yes, fix the four merge options and submit it").

**State: right.**

Join can also merge files that differ where they overlap: the first file wins, the last one wins, or the mean of the power or of the field. UPD-080 had corrected the ordinary Join, and these four still counted 350 and -10 degrees as two directions. A SENTRi file from 0 to 355 degrees and a PO Solver result from -180 to 175 gave 108 azimuths, half of them not merged at all. Now they give 72, and each is merged.

## What changes for a user

- Files that count azimuth differently are merged at every direction they share, and the status line says so.
- In a result that goes once around with both ends, both ends come from the same files.
- A file with more than one turn counts as before: each azimuth as it is numbered.

## What was checked

| Check | Result |
|---|---|
| The commit read, with every caller | Sound |
| `merge_policies.py`: 2 to 4 files with sweeps drawn by lot (a turn, closed, a sector, with holes, longer than a turn), some samples missing, against the definition of a direction and of each policy | 23,000 cases right, 8,000 of them on Windows. Without the update 339 of 400 wrong |
| `buttons.py`: the four policies by their button in the window, with a SENTRi file and a PO result of a known field, saved and loaded | Right on Linux and Windows. Without the update all four wrong |
| The full tests, together with UPD-075 to 083 | Linux 80 of 80 files, with 7 new tests. None of 2,330 recorded results changes. Windows 65 of 66 files, all 14 probes, and 16,100 random actions without an error. The last test file is one of the PO Solver tab, where a test of `main` ran out of its 30 seconds on a crowded machine. It passed in the next run |
