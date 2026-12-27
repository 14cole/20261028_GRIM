# UPD-125: parts, gaps and bodies that Plotting's Phase Center moved

- **First version:** `9d51bf33`, one commit on `main` 27f42d0b.
- **Revised version:** `7a3c5724`, a second commit with all five corrections.

**State: right, and merged into `main` as 59eee1af.**

## What is new

- Assembly refused a file that Phase Center had moved. Now it uses the file about its new origin and says how far it was moved.
- Files that must have the same origin are refused if they don't: "With the gap" and "without it" in Assembly, and the two files that CEM Tools subtracts. The message says how far each was moved and what to do.
- The guide says where a part and a 2-D drawing belong in their own solve: the outer skin at z = 0 (y = 0 in 2-D), centered.

## Compared with exact fields

Through the window, except where another script is named: Coherent -, Phase Center in inches, Save, + Add part, Build vehicle ([window_route.py](window_route.py)).

| Case | Off by, of the peak |
| --- | --- |
| A part "solved" (0.3, -0.2, 0.1) in off its origin, six copies, not moved | 0.94 |
| The same, moved with Phase Center: on top, below, on the sides and on a wall | 1.3e-4 |
| With mirror images | 1.8e-4 |
| A part in place, solved about a point of its own and moved to the body's origin | 3.7e-15 |
| A groove really solved by GHOST 2-D, drawn (0.79, 1.18) in off its origin, not moved ([two_files.py](two_files.py)) | 1.7 |
| The same, moved with Phase Center, as a line on the vehicle | 1.1e-7 |
| Both solutions moved alike, then subtracted by Assembly or CEM Tools ([two_files.py](two_files.py)) | 2.2e-13 |
| A moved body with a mesh and a CSV about the same new origin | 1.3e-4 |

## Found in the first version, and corrected in `7a3c5724`

1. **Only one of two files moved.** "With the gap" less "without it" was accepted if only one of them had been moved, or if they had been moved by different amounts. The difference was off by 24 times the peak of the groove. Now both Assembly and CEM Tools refuse it ([two_files.py](two_files.py)).
2. **A moved whole 2-D solution was no longer seen as whole.** Now it is, also after a crop or Offset, which `main` misses too. The window asks for the solution without the gap.
3. **A gap around a moved round body** was taken about the old origin. Now it is refused, and the message says to move the finished vehicle instead ([round_bodies.py](round_bodies.py)).
4. **The message about a moved body** gave the move in the axes of the file. Now it gives the axes of the vehicle, right for a nose at azimuth 0, 30, 90 and 215.
5. **A 3-D part in place whose file says nothing** about its phase origin, amplitude or kind of field was built without a word. Now the window and the build name what is missing ([silent_part.py](silent_part.py)). Parts made from SENTRi results get no extra message ([sentri_part.py](sentri_part.py)).

The size of a move is right after a crop, an offset, a join, a second move and a move back. After a shift in azimuth GRIM says that the file was moved, but not how far ([edges.py](edges.py)).

## For later, not new

- CEM Tools joins a moved file with one that wasn't, without a word. `main` does the same.

## Tests

- Linux: 92 of 92 files, 1,040 tests, 11 of them new. All 2,312 recorded results are the same as in `main`.
- Random use on Linux: 4,518 actions without an error.
- Windows: 78 of 78 test files and 14 of 14 probes. GHOST's folder alone: 435 tests right. Random use: 6,146 actions without an error.

[on_windows.py](on_windows.py) runs the scripts above, on Linux and on Windows 10 and 11: 60 right, 0 wrong on each. [groove_files.py](groove_files.py) makes the 2-D solutions that the other scripts read.
