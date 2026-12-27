# UPD-129: the body file has the axes of its mesh, unless it says otherwise

- **First version:** `7acdb311`, one commit on `main` 460a9a27. The owner decided on this default.

**State: right for points, lines, gaps and older vehicles. One correction is needed for a SENTRi part that stays in place on a body with a turn.**

## What is new

- A body file is taken to have the axes of its mesh: azimuth 0 is +x and 90 is +y, as in SENTRi. Before, azimuth 0 was taken to be at +y unless a nose azimuth was entered.
- **Turned from mesh (deg)** under the body's More options replaces **Nose azimuth**. It is only needed if the model was turned before it was solved.
- The PO solver's files, GHOST's files and finished vehicles say themselves how they lie, and that counts.
- A vehicle that was saved by an earlier version keeps its direction and says so when it opens.

## Compared with exact fields

A body with a flat deck and a raised block, three points, a bent line and a part in place, whose fields are known for every look. "Off by" is a share of the peak of what the parts add.

| Case | Result |
| --- | --- |
| SENTRi body with the axes of the mesh, nothing entered | Right, off by 2e-4 or less |
| SENTRi body whose model was turned by 37, -90, 180 or 270, entered | Right |
| Parts mirrored to the other side; body cropped, joined, subtracted, moved or on a finer step in Plotting | Right |
| Body from the PO solver, from GHOST, or a finished vehicle, nothing entered | Right |
| Another turn entered than a PO or GHOST body records | Refused, and the message says what to do |
| File that doesn't say how it counts azimuth | Taken to have the axes of the mesh. The build lists that among the things to check, with the right remedy |
| 16 vehicles saved by `main`: nose azimuth blank, 0, 90, 200 or -270; every kind of body; points, line, gap, part in place | The same field to 14 digits, in the window, after saving again, and on the command line |

Scripts: [body_axes.py](body_axes.py) (58 cases), [round_body.py](round_body.py) (round bodies from GHOST), [older_vehicles.py](older_vehicles.py), [window_route.py](window_route.py) (the real window).

## To correct: a SENTRi part in place on a body with a turn

A SENTRi part that stays where it was solved is turned to fit the body, unless a turn of the body was entered. That exception is right only if the body comes from SENTRi too.

| Case | `main` | UPD-129 | Proposed correction |
| --- | --- | --- | --- |
| Body from another program, -90 entered as GRIM asks, SENTRi part in place | Off by 0.6, not told | **Off by 0.6, not told** | Right |
| SENTRi body shifted by -90 in Plotting, -90 entered, SENTRi part in place | Off by 0.6, not told | **Off by 0.6, not told** | Right |
| Round body from GHOST, with the turn entered that its file records anyway, SENTRi part in place | Off by 1.8, told | **Off by 1.8, told**, but right if nothing is entered | Right |
| Vehicle built on a SENTRi model that was turned, then a part from the same model, nothing entered | Right | **Refused** | Right |

[proposed.diff](proposed.diff) holds the correction as it was tried:

1. The part is turned unless the body itself counts azimuth as SENTRi does. What was entered no longer plays a role.
2. The build writes into the vehicle how its body counts azimuth, and that the vehicle's azimuths are as the parts were placed. A vehicle on a body that says nothing then keeps its direction for the next build. Now that next build is off by 1.0 with nothing entered, though told as a thing to check.
3. A turn that was entered stays when another body file is chosen, and nothing shows it: More options is closed. In the proposal More options opens, and the build says that the file is taken as turned, as entered.

With it, all 253 tests of Assembly pass, and so do all cases of the four scripts. One older vehicle changes, with a note: a body that says nothing, with points and a SENTRi part in place. Points and part then have the same axes, which they did not have before.

## Tests

- Linux: 93 of 93 files, 1,054 tests. All 2,312 recorded results are the same as in `main`.
- Windows: 79 of 79 test files and 14 of 14 probes. GHOST's folder alone is right. Random use: 5,941 actions without an error.
