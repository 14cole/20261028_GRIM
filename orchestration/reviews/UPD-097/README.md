# UPD-097 and 098: files dropped on the Assembly tab, a solid body, and an Interference page with one row per part

Commits `516a5dc6` and `0b5d9ced` of the Assembly session, on top of UPD-093, 095 and 096. Corrected in `f204751b`, which came with UPD-100.

**State of both: right, with the corrections in `f204751b`.** As first submitted, they had five faults and a number of smaller ones. Every point below is corrected. The checks were repeated on the eight open updates together (tree `c1d6ac45`):

| Check of the corrected version | Result |
|---|---|
| `wing_sides.py`, Linux and Windows | No wrong pixels on any of the eight wings |
| `explorer_drop.py` on Windows, with Shift held | The original stays, on both tabs and everywhere else in GRIM (see `../shift_drop/README.md`) |
| `answers.py`, Linux and Windows | Right: 18 of 18 |
| `drop.py` and `interference.py` on Windows, at 100, 125 and 150 percent | Right: 69 of 69 and 24 of 24 |
| `turning.py` on Windows | With eight wings a picture takes 74 ms while the view turns, and 51 ms without wings |
| The scripts of the second reviewer: files dropped again, broken files, odd names, a German Windows, a body from another program, questions that stay open | No error, and every file goes where it belongs |
| 40,000 separate small pieces in one mesh | 27,349 triangles in the view, after 4 s in the background |
| All tests and probes | Windows: 74 of 74 files, 14 of 14 probes, 422 tests in the GHOST folder alone, 7,535 random actions without an error. Linux: every test passes |

For the wings the session chose another remedy than `tried.diff`: the skin is turned where it is made. That is better, because the tried patch would have shaded an open inlet duct in a body mesh wrongly.

One test, `test_the_chosen_angle_goes_the_short_way_round`, prints an `IndexError` and passes. It asks the window for single points for a polarization that the vehicle doesn't have. Nobody can do that in GRIM: another vehicle clears the window first.

What follows is the review of the version that was first submitted.

## Had to be corrected

### 1. Wings are drawn inside out (097)

The body is no longer half transparent, so it matters which side of a triangle is its outside. `for_the_view` turns closed pieces the right way round. The skin of a wing is open at its root and tip, so it keeps the direction in which its outline was drawn. GHOST's guide says that an outline of TYPE 2 or 3 is normally drawn clockwise, and that way the skin comes out inside out. The tab then shows the far side of the wing, with dark stripes.

`wing_sides.py` compares the pixels of each wing with an exact picture:

| Outline | Wrong pixels, as submitted | With `tried.diff` |
|---|---|---|
| Clockwise, one or two sections, left and right | 52 to 100 % | 0.0 % |
| Counterclockwise, the same four wings | 0.0 % | 0.0 % |

**Tried:** an open piece is turned by the sign of its volume, as long as that volume is not next to nothing.

### 2. With Shift held, dropped files disappear from their folder (097)

While Shift is held, Explorer proposes to move the files. The tab accepts that proposal, so Explorer removes its own files after the drop. GRIM has loaded them by then, so nobody notices. `explorer_drop.py` drags real files out of a real Explorer window (Windows Server 2025, the build of Windows 11 24H2):

| Dropped with Shift held on | Original gone, as submitted | With `drop.diff` |
|---|---|---|
| Assembly tab | in 3 of 3 runs | in 0 of 2 |
| PO Solver tab | in 3 of 3 | in 0 of 2 |

Without a key the file always stayed.

Local files were in the recycle bin. A file from a network path was not there either.

`main` has the same lines in the PO Solver tab, in the tree of the Assembly tab and in four other places, see `../shift_drop/README.md`. UPD-097 brings them to the whole Assembly tab.

**Tried:** each handler answers "copy", whatever was proposed.

### 3. A body from the PO solver becomes the response of a point (097)

If a point is selected, for example because its CSV was just read, a body from the PO solver that is dropped on the 3-D view is taken as the response of that point. Build then refuses, with a message about the phase reference. The vehicle's own body goes there too when it is dropped again, for example after it was solved again.

**Tried:** a file that carries the solver's mark is never the response of a point, and the body of the vehicle stays the body.

### 4. Files are lost while a question is open (097)

- When the preview of a mesh ends, the next files are handed out, although the question about the file before is still open. A second question opens over the first and asks the wrong thing: "Which one is the body: antenna.grim, probe.grim?" These responses are then lost.
- "Add" is refused while a large mesh is read: "Wait for the current operation before changing parts." The points are not added.

**Tried:** the next file waits for the answer, and "Add" waits for the preview.

### 5. A typed azimuth goes to the wrong angle (098)

The nearest stored angle is looked for as if the circle ended at its first and last angle:

| Stored azimuths | Typed | Goes to | Right |
|---|---|---|---|
| 0 to 345 | -90 | 0 | 270 |
| 0 to 345 | 359 | 345 | 0 |
| -180 to 180 | 270 | 180 | -90 |

**Tried:** the distance is taken the short way round.

## Came with it

**Several wings (097).** Each wing is split relative to its own size, a small one as finely as the body: 7,680 triangles for a wing of 60 points. `turning.py` measures a picture while the mouse turns the view:

| Wings | As submitted | With `tried.diff` |
|---|---|---|
| 0 | 44 ms | 43 ms |
| 2 | 73 ms | 39 ms |
| 4 | 136 ms | 53 ms |
| 8 | 249 ms | 60 ms |

At rest a picture with eight wings takes 88 instead of 449 ms. The wings look the same: 0.28 instead of 0.21 % wrong pixels.

`solid_skin` keeps its last four drawings. From the fourth wing on, the drawing of the body is thrown away at every change and worked out again. With a body of 357,376 triangles, moving the tip of a wing then takes 2.6 to 3.4 s instead of 1.0 to 1.5 s (`redraw.py`). Tried: wings are split no finer than the largest surface in the view needs, and 32 drawings are kept.

**A response that fits nothing keeps the others out (097).** With a 2-D response whose CSV of lines was forgotten, the body that was dropped with it is not used either. Right with `drop.diff`.

**A response whose CSV can't be read becomes the body (097).** If the CSV of the points has a bad number, `vent.grim` is taken as the body of the vehicle, and the output is called `vent_vehicle.grim`. No patch.

**The same file dropped again (097).** Paths are compared as text. On Windows a dropped file is called `C:/…`, but the same file in an opened vehicle is called `C:\…`. So GRIM takes the CSV of an opened vehicle for another one and asks whether to add its points, and "Add" doubles them. Right with `drop.diff`, which compares files with `_path_key`.

**The body solved again under its name (097).** When it is dropped again, the old mesh and its units stay, although a body under a new name brings its own along. Build says so: it refuses other units and warns about another mesh. Right with `drop.diff`.

**The chosen angle after a new build (098).** When the new body has other azimuths, the page moves to 40°, but the dashed line in Results stays at 45°. Right with `drop.diff`.

**The window "Single points and lines" (098).** A second press while the last angle is still worked out does nothing, so the window shows another angle than the page. Enter puts typed strengths back to 1, which it does not do on `main`. Both are right with `drop.diff`.

## Small

- Of two meshes that are dropped together, the second is left out without a word. A mesh that is dropped together with a body from the PO solver is replaced by the body's own mesh.
- A mesh and its binding file (`box.stl.assembly.json`) dropped together: the binding file is taken for a vehicle, and nothing is read.
- A CSV that Excel saved in the ANSI code page, with an umlaut or a degree sign in it, is told to have other column names.
- In the window for single points HV is shown as VH, with the same numbers.
- The phase column of the Interference page can show "-0".

## What was checked

| Check | Result |
|---|---|
| `answers.py`: files dropped while questions stay open for two seconds, files dropped again, and typed angles | 14 of 18 checks wrong as submitted, all right with `drop.diff` |
| `drop.py files`: every kind of file, one at a time and many at once, dropped through Qt on the tab, the list and the 3-D view | Right: 14 of 14 |
| `drop.py boxes`: the same on each of the 22 entry boxes | Right: no box takes the file name as text |
| `drop.py busy`: drops while a vehicle is built | Right: nothing changes until it is done |
| Names of the files that a build writes | Never the name of an input |
| `old_vehicle.py`: a vehicle that `main` saved, opened and built again | The same result, to the last bit |
| `clicks.py`: 2,000 clicks on a body with wings, points and lines | Each names the part that is nearest to the viewer |
| `heavy.py`: a body of 1,200 thin patches | Drawn |
| `page_look.py`: all pages in four themes, 1500 x 950 and 1280 x 720 | No text cut |
| Random use of the Assembly tab | 1,198 actions, no error |
| `interference.py` (098): 3,456 numbers of the page at every stored angle, elevation and polarization, against vehicles that were built without the part | All agree |
| The page after a click in Results | At the stored angle that is nearest to the click, before a click at the highest peak |
| The arrows of the page | Add up to the arrow of the vehicle |
| Windows, 1920 x 1080, at 100, 125 and 150 percent, with the patches: `drop.py`, `interference.py`, `wing_sides.py`, `turning.py` | Right: 93 of 93 checks, no wrong pixels on the wings |
| `answers.py` on Windows with the patches | Right: 17 of 17 checks |
| All tests and probes, UPD-093 to 100 with the patches | Linux: every test passes, and all 2,330 recorded results are identical to `main`. Windows: 14 of 14 probes and 421 GHOST tests right, 7,533 random actions without an error |

One test expected fault 3: `test_dropped_files_become_the_parts_of_the_vehicle` used copies of a PO result as the responses of a point. With the correction it waits forever at the question about the body. `drop.diff` gives it real point responses.

A second reviewer, who knew none of this, looked for faults on their own. Their findings are among those above. Each was repeated before it was written down here.
