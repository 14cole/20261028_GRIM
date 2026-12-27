# UPD-123 and 124: one "3-D part" option in the Assembly tab, and parts seen edge-on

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
