# UPD-155: GRIM says when GHOST solved a part lying on its side, and offers to stand it up

- **Version:** `c1287cfb`, corrected in `4d3add91`, from the Assembly session. The owner asked for the message and for a box that is not checked by itself.

**State: right, and merged into `main` as `0adfe0b9`.**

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

## Corrected on the way

1. **A file that Phase Center moved off the axis of the part gave a wrong result without a word.** Now such a file can't be stood up, and GRIM says why.
2. Two whole round bodies with a CSV of points are refused in the window, with the reason. Before, the CSV was dropped without a word.
3. `add_3d_part` refuses `stand_up`, `mirror` and `onto_surface` without a CSV. Before, they were ignored.
4. "Stand it up" can be read whole in a window 1,100 pixels wide.
5. If angles are missing for a part that is stood up, GRIM names the azimuths to solve and no longer elevations.
6. A test of the window failed on Windows without a screen, where Qt has no fonts and each letter is a wide box ([test_without_fonts.diff](test_without_fonts.diff)). In GRIM itself nothing was wrong.

## Small points, as you like

- Older: if a CSV was changed and is chosen again with **Browse…**, nothing happens, while the page asks to read it again. **Read it again** works.

## Tests

New tests for the message, the box, the fields against exact ones, and each point above. The complete runs on Linux and Windows are on the page of [UPD-156](../UPD-156/README.md).
