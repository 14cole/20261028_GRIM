# UPD-123 and 124: one "3-D part" option in the Assembly tab, and parts seen edge-on

- **UPD-123:** `d50e10f7`, the whole branch. It contains UPD-124 (`a6a74ab1`).

**State: right, both of them.** I read all changed code, guides and tests, and compared the new results with exact fields of my own.

## What is new

- **+ Add part** offers Body, 3-D part and Line expansion. A 3-D part is one subtracted file. Alone it stays where it was solved, as an inlet does. With a CSV of points it stands at each point, as latches and fasteners do. The CSV has `x, y, z`, and `angle` for a part that isn't round.
- A part that the radar sees exactly edge-on, or up to 0.25 degrees below its skin, counts with its response at elevation 0 (UPD-124, asked for by the owner).
- New lines, and copies without `nx, ny, nz`, are turned with the round shape of the body, no longer with the flat triangles of its mesh.

## Compared with exact fields

| Case | Largest difference, of the peak |
| --- | --- |
| Copies on top, below, on sides, on a slanted body, around a tube, mirrored, on walls ([copies.py](copies.py)) | 2.9e-4 |
| Straight down, straight on, in place, and back in place ([more_copies.py](more_copies.py)) | 1.2e-4 |
| Edge-on, up to 0.5 degrees above and below the skin, hidden or not ([edge_on.py](edge_on.py)) | 2.5e-4. Up to UPD-123 looks along the skin were left out, and they can be the strongest ones |
| Points on round bodies that the body hides ([round_shadow.py](round_shadow.py)) | Exact. The version before left out points at 1.5 to 3.2 percent of the looks, by up to 15 percent of the peak |
| A line along a tube ([round_lines.py](round_lines.py)) | Exact, up to 3.1 percent before. Slanted around a tube of 24 strips: 4.0 percent, 12.9 before |
| Copies anywhere on a round body, on average ([round_copies.py](round_copies.py)) | Tube of 48 strips: 1.9 percent, 7.7 before. Tube of 24 strips: 2.3 percent, 12.4 before. Ogive: 3.3 percent, 8.3 before |

What is left on round bodies comes from looks within half a degree of a copy's own horizon, where a copy switches on or off at once.

## Results that change

- Vehicles that `main` saved open and build bit for bit the same numbers ([older.py](older.py)), except where a part is seen edge-on (such as elevation 0 for a part on top) and where a point on a round body was hidden by its own flat triangle. There the new numbers are the exact ones.
- When their CSV is read again, copies and lines on round bodies get the direction of the round shape.
- A build stops when the file of a part starts above elevation 0 and the radar sees that part edge-on. The message says to solve it at elevations 0 to 90.

## Found in the review, and corrected in `d50e10f7`

1. A CSV whose names are not all different could not be read again.
2. A vehicle dropped as a whole lost three of its seven files, and the message about it was replaced at once.
3. The page of a part from an older vehicle said "stays where it was solved" beside "3 points".

Smaller ones: a response without one of the body's frequencies is told at once, no longer only by the build. The same 3-D response can't be added twice at the same point.

## For later, not new

- Dropping a line's CSV together with its 2-D file a second time opens the window for a new line. **Add** there puts the same line in twice. `main` did the same before.
- A changed CSV of a 3-D part that is dropped together with its response is refused, because the part is there already. Dropped alone it is read again, and so it is with **Read it again**.

## All together

| Check | Result |
| --- | --- |
| Linux | 92 of 92 files, 1,029 tests, 23 of them new. 2,307 recorded results are the same as on `main` and 3 equal to rounding. 2 have changed, both only where a part is seen edge-on, and there the new numbers are the exact ones. Only tests and results of the removed parts are gone |
| Windows | 78 of 78 test files, 14 of 14 probes. GHOST's folder alone: 425 tests right |
| Random use on Windows | 7,528 actions without an error |
| The scripts below, on Windows | 99 right, 0 wrong. The rocket built there is the same as on Linux to 5e-14 of the peak |
| The same saved vehicle with 200 points at 2,520 looks, in `main` and in the new version | 2.3 and 2.2 s. The two differ at 28 looks, all within 0.25 degrees of a point's own skin. Everywhere else they agree to 2e-16 of the peak |
| The new version copied over a folder of `5dd22e0a`, with 105 old files left behind | Every tab opens and looks the same, dropped files work, and GRIM's own diagnosis says READY |

## Scripts

Scripts of the review. All of them take a checkout and an output folder, and need `PYTHONPATH=orchestration/checks`; those marked * also run on the version before, to compare.

| Script | What it checks |
| --- | --- |
| `copies.py` | Copies of one part through the window, against the exact field of the turned and moved part: top, below, sides, slanted body, tube, mirrored, roll columns, millimeters, moved onto the skin |
| `more_copies.py` | Straight down and straight on; a part in place that becomes copies and goes back; the same without the window. With `po`: a part solved by the PO solver (100 s) |
| `edge_on.py` | UPD-124: looks exactly along the skin of a part and up to 0.5 degrees above and below, on a flat top, on walls and on a tube; hidden or not; a file that starts above elevation 0 |
| `round_skin.py` | The outward direction on flat triangles against that of the true shape (tube, cone, ogive, sphere, flat ellipsoid), and on boxes, thin plates and bends. `PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST` |
| `round_copies.py`, `round_lines.py` | Copies and lines at any place on round bodies, against the exact field with the true direction |
| `round_shadow.py` * | Points on round bodies with their directions given, hidden by the body or not |
| `older.py` * | Vehicles saved by the version before open and build bit for bit the same (`make` in the version before, `open` in the new one). At elevation 0, where parts on top are seen edge-on, the new cut is compared with the exact field |
| `same_names.py` | A CSV whose names are not all different, read again after a change |
| `csv_cases.py` | Odd CSV files: empty cells, letters in numbers, other encodings, missing files, many points |
| `window_cases.py` | Units, missing elevations, polarizations, a moved vehicle, points left out |
| `drop.py` | Files dropped on the tab, all at once and one by one. Needs the folder of `rocket_files.py` |
| `drop_names.py` | Files dropped together whose names only resemble each other: which CSV goes with which response, and is everything told that was left out? |
| `rocket_files.py`, `rocket_window.py` | A finned rocket with an inlet, latches and a joint, and pictures of the window with it |
| `pc_files.py` | The folder `pc` for the check on a real PC: these files, the expected results, and `same.py`, which compares |
| `pc_try.py` | The steps for a real PC in the PO Solver and Plotting tabs, done here in the window with the files of `pc` |
| `on_windows.py` | Runs all of them on GitHub's Windows machine, with pictures at 150 percent |

What `round_skin.py` can't decide: two flat panels that meet at less than 20 degrees look like a round surface. Within one triangle of such a bend the direction is the mean of both.
A look exactly along the skin of a part did not count up to UPD-123. Since UPD-124 it reads the part's response at elevation 0, also up to 0.25 degrees below the skin. The scripts follow the version that they check (`seen_from` in `checks/probes/probe_assembly.py`).
