# UPD-156: the PO Solver and GHOST's solver for round bodies are faster, with the same results

- **Version:** `932efc1a`, from the Assembly session. The owner approved it, the session says.

**State: one correction asked for. A tried correction is in [proposed.diff](proposed.diff).**

## What is new

- **PO Solver:** the rays are followed in a small compiled library, for Windows and Linux. Without it, or on another system, NumPy does the same work with the same results.
- **Long PO runs** of more than about 5 seconds are shared out to several processes, as many as there are cores and memory for. The run begins at once, and goes on without the processes if they can't start or end early.
- **Round bodies** (GHOST, also with **Solve the round body with GHOST**): along a straight tube, pieces that lie the same way are integrated once. A tube in a mesh whose rings differ only by rounding is made exactly straight for that.

## Checked

| | Result |
| --- | --- |
| 75 PO cases against `main`: rockets, an aircraft, boxes, corners, plates, coated and bare, with and without bounces ([same_fields.py](../solver_speed/same_fields.py)) | the same within 1.4e-15 of the peak, on Linux and on Windows |
| 20 round bodies against `main`: rocket, tubes, wires, grooves, coated, dielectric, with a surface impedance | the same within 2.7e-10 of the peak, on Linux and on Windows |
| 20 round bodies found in rough meshes, whose rings differ by rounding | 16 the same within 1e-12, the others within 3e-4, which is the solver's own accuracy: it now takes one mesh piece more there |
| The library against a test of every triangle, 1,500 rays through each of 78 bodies, also with needles, triangles without area, and tiny and huge bodies ([every_triangle.py](every_triangle.py)) | not one wrong, and NumPy gives the same bit for bit |
| Built again from its source with the named compiler | the same files, byte for byte |
| Processes that can't start, are killed, meet an error or run out of memory, canceled at 12 moments, two runs at once, from a script ([processes.py](processes.py)) | right with the tried correction, and nothing is left behind |
| In the window: solve, cancel at seven moments, replace an older file, three runs in a row, plots in the meantime, GRIM closed at four moments ([in_window.py](in_window.py)) | right on Linux and Windows. The window never stands still for more than 0.2 s, an older file stays until the new one is complete |

TIMES

## To correct

**A run can end with "Mesh estimate canceled; existing file kept." although nobody canceled it.** It happens when the first process works already and a later one can't start, for lack of memory for example. The first one is told to stop then, and its answer "canceled" is taken for the end of the run. The threads have to do the rest, as when no process starts. *(`processes.py unstarted`)*

## Tests

TESTS
