# UPD-155: GRIM says when GHOST solved a part lying on its side, and offers to stand it up

- **Version:** `c1287cfb`, from the Assembly session. The owner asked for the message and for a box that is not checked by itself.

**State: small corrections asked for. A tried correction is in [proposed.diff](proposed.diff).**

## What is new

- GHOST's round-body page lays the axis of a part flat, toward azimuth 0. A copy at a point needs it pointing out of the skin. GRIM now says so, in the window that adds a part and on the page of the part, and offers **Stand it up**. It is never checked by itself.
- One sweep, azimuths 0 to 90 degrees at elevation 0, is enough for all looks.
- The record of the build says whether a part was stood up, and `add_3d_part(…, stand_up=True)` does it in a script.

## Checked

Against exact fields of a round part with different strengths along and across its axis, in the real window ([stand_up.py](stand_up.py)):

| | Result |
| --- | --- |
| Sixteen ways to sweep: 0 to 90, −90 to 90, 0 to 360, elevation sweeps, full grids | Within 0.07 percent of the peak, or refused with the reason if angles are missing |
| Two metal spheres on the axis, solved with GHOST's own page and subtracted | Within 0.03 percent of the exact series |
| 160 random vehicles: places, mirrored, seen from outside or from every direction, stood up or not | The field is exact, or GRIM refuses with the right reason |
| Around a tube that leans to two sides | Within 0.02 percent |
| By script, from the command line, and with dropped files | The same field, and the box is not checked |
| A vehicle saved with `main` | Is built as before, and the record says how the part lies |
| Files that Plotting cropped, turned, offset or thinned out | Right or refused |

## To correct

1. **New, and a wrong result without a word: a file that Phase Center moved off the axis of the part.** For a part that lies on its side the axis is along x. With 0, 0, z, as the guide has it for other parts, the sweep from 0 to 90 degrees doesn't change at all, and with 0, y, 0 its change can't be told from another part. The copies stand about the old origin: 0.7 and 2.0 of the peak off for 0.03 m, while the record says "Its origin is now there." Moved along x it is right. *(`stand_up.py … moved`)*
2. **Two whole round bodies and a CSV of points,** in the window that adds a 3-D part: the CSV, **Mirror** and **Stand it up** are dropped without a word, a gap all around the body is added, and the build fails with a text about the vehicle's own round body. The CSV was dropped before, too. *(`stand_up.py … pair`)*
3. **`add_3d_part(…, stand_up=True)` without a CSV** is ignored without a word, and so are `mirror` and `onto_surface`. *(`stand_up.py … script`)*
4. **At a window width of 1,100** the page of the part is wider than its place as long as the box is checked for a file that doesn't lie on its side: the last letters of "Stand it up" are cut off. *(`stand_up.py … looks`)*

## Small points, as you like

- `"placed" in history` is also true for "replaced" and "misplaced". GRIM itself writes no names into the history, so nobody meets it today. The tried correction looks for GHOST's own words.
- A part that is stood up and seen from every direction, with a sweep from 0 to 90 only: GRIM says "Solve it at elevations -90 to 90 deg.", which leads to the same message again. It takes azimuths 0 to 180.
- In the same way, a sweep with wide steps in azimuth is said to have too wide steps "in elevation": "(30 deg in elevation) … Steps of about 24 deg in elevation would keep that near 5%." The file holds only elevation 0.
- Older: if a CSV was changed and is chosen again with **Browse…**, nothing happens, while the page asks to read it again. **Read it again** works.
