# UPD-129: the body file has the axes of its mesh, unless it says otherwise

- **First version:** `7acdb311`, one commit on `main` 460a9a27. The owner decided on this default.
- **Revised version:** `d467c63e`.

**State: the revised version is right in all tests and in every case of the first review. One rare case is new and needs a small correction, because GRIM says nothing there.**

## What is new

- A body file is taken to have the axes of its mesh: azimuth 0 is +x and 90 is +y, as in SENTRi. Before, azimuth 0 was taken to be at +y unless a nose azimuth was entered.
- **Turned from mesh (deg)** under the body's More options replaces **Nose azimuth**. It is only needed if the model was turned before it was solved.
- The PO solver's files, GHOST's files and finished vehicles say themselves how they lie, and that counts.
- A vehicle that was saved by an earlier version keeps its direction and says so when it opens.
- A SENTRi part that stays in place fits every body, also one with a turn.
- On Windows Classic, the texts of the tab that say what is to do are darker.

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
| Vehicles built in three steps, with the turn entered only in the first | Right |
| The parts file of one vehicle as a part in place on another body | Right |
| 16 vehicles saved by `main`: nose azimuth blank, 0, 90, 200 or -270; every kind of body; points, line, gap, part in place | The same field to 14 digits, in the window, after saving again, and on the command line. One changes on purpose, see below |

Scripts: [body_axes.py](body_axes.py) (58 cases), [several_steps.py](several_steps.py), [round_body.py](round_body.py) (round bodies from GHOST), [older_vehicles.py](older_vehicles.py), [window_route.py](window_route.py) (the real window), [colors.py](colors.py), [entry_in_plotting.py](entry_in_plotting.py).

## Found in the first version, and corrected: a SENTRi part in place on a body with a turn

A SENTRi part that stays where it was solved is turned to fit the body. In the first version that was left out as soon as a turn was entered, which is right only if the body comes from SENTRi too.

| Case | `main` | First version | Revised version |
| --- | --- | --- | --- |
| Body from another program, -90 entered, SENTRi part in place | Off by 0.6, not told | Off by 0.6, not told | Right |
| SENTRi body shifted by -90 in Plotting, -90 entered, SENTRi part in place | Off by 0.6, not told | Off by 0.6, not told | Right |
| Round body from GHOST, with the turn entered that its file records anyway, SENTRi part in place | Off by 1.8, told | Off by 1.8, told | Right |
| Vehicle built on a SENTRi model that was turned, then a part from the same model, nothing entered | Right | Refused | Right |

**One kind of older vehicle changes, with a note:** a body that doesn't say how it counts azimuth, with points and a SENTRi part in place. Points and part now have the same axes, which they did not have before.

## To correct in the revised version: a statement that is out of date counts again

The revised version writes the entry `assembly_angular_coordinate_contract` into every vehicle. It means that nothing has moved the azimuths since the file's statements about its direction were written. In a vehicle, that is true only for what the build itself wrote. A body can hold older statements that don't count anymore because its azimuths were shifted.

1. Shift the azimuths of a PO solver's body by -60 in Plotting. Its statement "+y is at 90" stays in the file but no longer counts, because the entry is gone.
2. In Assembly, enter -60 for it, add points, and build. The entry is there again. The record of the build says that +y is at 30, and that has the last word.
3. Join two such vehicles in Plotting, such as two halves or two bands. Join drops the record of the build and keeps the entry.
4. Use the result as the body of another vehicle, with nothing entered. Now "+y is at 90" counts again.

| | `main` | First version | Revised version | Proposed correction |
| --- | --- | --- | --- | --- |
| A line that is added in step 4 | Off, told | Off, told | **Off by 1.6, not told** | Off, told |

The same happens with a GHOST file that has its direction in its history.

[proposed.diff](proposed.diff) holds the correction as it was tried. The build writes its own direction into the history, as GHOST does. Two different statements then mean that the file says nothing, and GRIM asks. If the direction was only assumed, the build doesn't add the entry. With it, all 256 tests of Assembly pass, and so do all cases of all scripts.

## Also checked

- Sixteen operations of Plotting give the same numbers and the same messages with and without the entry.
- A turn that was entered for one body can be seen when another body file is chosen, and the build says that it is used. A result that comes from the PO Solver tab clears it.
- Windows Classic: the orange text had a contrast of 2.1, now 4.6, also when GRIM starts with this theme. A change of the theme during a build changes nothing else.

## Tests of the revised version, on `main` aeed4cb4

- Linux: 94 of 94 files, 1,069 tests. All 2,312 recorded results are the same as in `main`.
- Windows: 80 of 80 test files and 14 of 14 probes. GHOST's folder alone is right. Random use: 7,564 actions without an error. My scripts: 129 cases right on Windows Server 2022 and 2025.
