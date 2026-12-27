# UPD-125: parts, gaps and bodies that Plotting's Phase Center moved

- **First version:** `9d51bf33`, one commit on `main` 27f42d0b.

**State: five corrections requested.** What the update promises is right. But it takes the remark of Phase Center off each file by itself, so a few wrong combinations that `main` refuses are now built without a word.

## What is new

- Assembly refused a file that Phase Center had moved. Now it uses the file about its new origin and says how far it was moved.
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

## To correct

1. **Only one of two files moved.** "With the gap" less "without it" is accepted if only one of them was moved, or if they were moved by different amounts. The difference is then off by 24 times the peak of the groove. This holds for Assembly's Line expansion and for CEM Tools in GHOST. `main` refuses both ([two_files.py](two_files.py)).
2. **A moved whole 2-D solution is no longer seen as whole.** The window doesn't ask for the solution without the gap, not even if both were moved, and the build doesn't warn. The guide promises that GRIM asks. The same already happens in `main` after a crop or Offset.
3. **A gap around a moved round body** is taken about the old origin, even if all files were moved alike. The total is off by twice what the gap adds. `main` refuses the moved body ([round_bodies.py](round_bodies.py)).
4. **The message about a moved body** gives the move in the axes of the file. The mesh and the CSV have those of the vehicle. With the nose at azimuth 0 it says (1, -2, -0.5) where the mesh has to move by (2, 1, -0.5). A mesh moved as the message says puts the parts off by 1.7 times their peak.
5. **A 3-D part in place whose file says nothing** about its phase origin, amplitude or kind of field is now built without a word. `main` refuses it. For a body, the build names what is missing ([silent_part.py](silent_part.py)).

Smaller: a file without a phase reference gets no note that it was moved. A moved body is said not to state its amplitude convention, which Phase Center itself took out. And "0.1) in with Phase Center" is hard to read.

## Tests

- Linux: 92 of 92 files, 1,034 tests, 5 of them new. All 2,312 recorded results are the same as in `main`.
- Windows: with the corrected version.

[on_windows.py](on_windows.py) runs all of these scripts, on Linux too. Each line says "right" or "WRONG". The first version has 20 wrong, all of them from the points above. [groove_files.py](groove_files.py) makes the 2-D solutions that the other scripts read.
