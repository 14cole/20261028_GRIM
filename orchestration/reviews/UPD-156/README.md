# UPD-156: the PO Solver and GHOST's solver for round bodies are faster, with the same results

- **Version:** `932efc1a`, corrected in `6eb5012f` and `61574842`, from the Assembly session. The owner approved it, the session says.

**State: right, and merged into `main` as `c1dce628`.**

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
| Processes that can't start, are killed, meet an error or run out of memory, canceled at 12 moments, two runs at once, from a script ([processes.py](processes.py)) | right, and nothing is left behind |
| A process ended from outside at the worst moments, and at 50 random ones ([killed_again.py](killed_again.py)) | every run ends with the right result, on both Windows versions and on Linux |
| In the window: solve, cancel at seven moments, replace an older file, three runs in a row, plots in the meantime, GRIM closed at four moments ([in_window.py](in_window.py)) | right on Linux and Windows. The window never stands still for more than 0.2 s, an older file stays until the new one is complete |

Times in the window, on 4 cores, with the example rocket at 10 GHz and 360 azimuths ([in_window.py](in_window.py)):

| | `main` before | Now |
| --- | --- | --- |
| Elevation 0 | 31.6 s | 4.1 s |
| Elevations 0, 5 and 10 deg | 102 s | 11.1 s |
| Elevations 0 to 10 deg in steps of 1 deg | 371 s | 40.2 s |
| 21 frequencies from 8 to 12 GHz | 67.8 s | 14.4 s |
| Solved as a round body with GHOST | 77.1 s | 29.3 s |

The time that the tab tells before a run fits, too: the runs took between 0.7 and 1.0 of it.

## Corrected on the way

1. **A run could end with "Mesh estimate canceled; existing file kept." although nobody canceled it**, if its first process worked already and a later one couldn't start, for lack of memory for example. Now the run goes on without the processes ([proposed.diff](proposed.diff)).
2. **A run could wait forever if one of its processes was ended from outside**, by the Task Manager or a virus scanner for example. There were two causes, and both needed a bad moment: 4 to 7 of 50 runs on Windows. A process that was ended while it asked whether to stop kept a lock that the run then waited for. And Python's own pool of processes waits for good for a process that was just being started when another one ended ([no_lock.diff](no_lock.diff)).
3. **Older, in `main` since [UPD-078](../UPD-078/README.md): with two or more blocks hidden, choosing another mesh in the PO Solver tab ended in an error** (`KeyError`). Now all blocks are shown again when another mesh is chosen ([another_mesh.py](../UPD-078/another_mesh.py)).
4. A new test counted too strictly and failed on a slow Windows machine.

## Tests

The nine updates UPD-148, 151 and 153 to 159 were tested together, as they are in `main` now.

| | Result |
| --- | --- |
| Complete run on Linux | 96 of 96 files, 1,127 tests, 46 of them new. All 2,309 recorded results are the same as before |
| Complete run on Windows | 82 of 82 test files, 14 of 14 probes |
| GHOST's folder alone on Windows, with Python 3.13 | 457 tests right |
| Random use of the whole window on Windows | 8,961 actions without an error |
| The shares of a long run, with processes ended from outside, on Windows 10 and 11 ([on_windows.py](on_windows.py), [on_windows_killed.py](on_windows_killed.py), [on_windows_started.py](on_windows_started.py)) | right on both |
