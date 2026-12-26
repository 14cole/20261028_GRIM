# Assembly: the 8 findings, repeated

[Report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085932947) on `3a7772b8`. The numbers are those of the report. Scripts: [`assembly_findings.py`, `assembly_window.py`, `assembly_parts_name.py`, `german_entry.py`](../scripts).

## Wrong or lost results

**4. Body or parts missing from Results. Confirmed, older than the updates.**
A body file with VV, HH and HV: under VH, "Body" is missing in Results and on the Interference page. A body file with VV, HH, VH and HV, as solvers write it: under HV, "All added parts" is missing in Results. The message is "cut sample 'VH' is not stored exactly once". The saved vehicle is right. Expected: the lookup goes by the same names as the build. One HV stands for VH, and the added parts are the same for both.

**5. Two vehicles, one parts file. Confirmed for runs without a window, came with UPD-097.**
Recipes that write `x_vehicle.grim` and `x.grim` both save `x_parts.grim`. Both runs end with exit code 0, and the parts of the first vehicle are gone. With the old names (`…_features_only.grim`) the two files were different. The tab asks before it replaces the file. Expected: a run without a window refuses, or says so, when the parts file belongs to another vehicle.

**2. A line that reaches further on one side. Confirmed, in a new function.**
A line from x = −0.16 to 0.18 m with "Also on the other side" is taken as its own mirror image. The missing 20 mm are not built (0.5 dB of this line at the look in the report), and nothing says so. From −0.158 m on it is refused as it should be. `_line_images` looks at eight points, the first one a sixteenth of the length from the end, so up to a sixteenth can be missed. Expected: the ends count too.

**3. The last sample of a closed sweep. Confirmed, in a new function.**
With azimuths 0 to 360°, a click at 359° or a step up from 330° goes to 0° instead of 360°. That matters when the two samples differ, as in measured data: −29.0 instead of −23.0 dBsm in the example. With −180 to 180° it is the same at 180°.
Tried: when two samples are equally near, take the one whose number is nearer. That is right for both kinds of sweep.

**1. "Correct slanted looks" ends at 60°. Confirmed.**
The limit is as old as the calculation. New is the tick on the tab, whose tooltip doesn't mention it. Beyond a slant of 60° the section stays at half the frequency. Saved field against the rule in the tooltip, for the wing of the report:

| Slant | VV | HH |
|---|---|---|
| 60° | 0.0 dB | 0.0 dB |
| 65° | +1.3 dB | +1.0 dB |
| 70° | +2.8 dB | +2.9 dB |
| 75° | +4.5 dB | +6.8 dB |
| 80° | +6.5 dB | +14.2 dB |
| 85° | +8.9 dB | +27.1 dB |

The wing is weak there, 30 dB and more below its broadside. Expected: the tooltip says that looks slanted by more than 60° are taken as at 60°. The limit itself can stay.

## Small

- **6. Two messages, one shown.** Confirmed: with two 3-D files and one 2-D file dropped together, only the message about the 2-D file appears. Expected: both.
- **7. Two points on top of each other.** Confirmed: the click takes the first one in the CSV, from above and from below. Expected: the nearer one.
- **8. A test that prints `IndexError`.** Confirmed, harmless for the user. The test asks for HV in a result with three channels. The test should be put right.
- **Decimal azimuths on a German Windows** (found by the orchestrator). The angle boxes of the Interference page and of Results show "47.5" with a point, but read it by the rules of the system. On a German Windows, Enter without typing anything turns 47.5° into 475°. Cause: `textFromValue` in `_StoredAngle` and `_AngleBox` uses a point always. Expected: the box can read what it shows.
