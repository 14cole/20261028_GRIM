# UPD-057 and UPD-058 (Assembly), and the final test of all six Assembly updates

| | What | Result |
|---|---|---|
| UPD-057 | A build turns closed pieces of the body mesh that are drawn inside out, such as a mirrored wing | Right for pieces that stand alone. Two cases to correct (points 2 and 5 below) |
| UPD-058 | The estimate window advises the azimuth step and tells how long the run takes | The step is right. The time is not (point 4) |

Both share a branch with UPD-042, 043, 045 and 053 (`8fbfae0c`), so the six are tested and merged together. All tests passed on Linux and Windows, but an independent review found five points that no test had covered. I confirmed each with a check of my own, on `8fbfae0c` and
on `5257def2` (UPD-059, the next update of the branch). **The six wait for their correction.**

**Corrected in `49a17267`**, on top of `5257def2`: all five points, and the smaller ones except the time for coated bodies with many frequencies. Every check below that said WRONG says right there: 200 of 200 sheet positions, all touching solids, the right coating files, the finely meshed open pod, and the told time is 0.6 to 1.8 times the real one (4.4 times too short for a coated body with
101 frequencies at elevation 15).

## What has to change before the merge

| | What happens | Seen with | Tried in `tried_fixes.diff` |
|---|---|---|---|
| 1 | **Fins and wings without thickness lose their edges, without a word.** The guide asks for them to be drawn from both sides. Then the normals at a rim are opposite, their cross product is zero but for rounding, and rounding decides whether the rim counts as an inner edge. | `sheet_rims.py`: of 200 positions of one plate only 42 keep all four rims, and the level comes out up to 17.4 dB too low. A body with three fins has 24 sharp edges in meters and 22 in inches. The review found up to 12.5 dB in averages over 10 degrees for a small aircraft | `mesh_estimate.py`: inner only if the product is below `-1e-3 * length`. All rims in all 200 positions, equal levels in all units |
| 2 | **Two closed solids that share a face count as open**, so one that is drawn inside out stays so. A mirrored half and a pylon on a hull are drawn like that. The message advises Flip mesh normals, which moves the fault to the other half. | `touching_solids.py`: one side of a mirrored body reads -23.8 instead of -2.9 dBsm | Leave out faces that both solids draw and that have solid on both sides. A wall across a duct is drawn the same way, but can be seen, so it has to stay: the script checks that too |
| 3 | **The window offers the coating of another vehicle** when both files have the same name, because it tries the last one used first. | `dialog_answers.py CHECKOUT coating` | Compare the `sha256` that the record holds, then take the file beside the body. The same for the coated area of UPD-059 |
| 4 | **The told time is 3 to 5 times too long.** While the trial looks run, the window loads the module with the rules seven times a second, 50 ms each, and that slows the trial looks. | `dialog_answers.py CHECKOUT time`: told 80 s, took 18 s | Load it once. Told 18 s, took 17 s, and the answer comes after 4 s instead of 16 s |
| 5 | **A vehicle that `main` builds is refused**: an open mesh whose finely meshed side is drawn the wrong way. The side that most triangles have wins, not the side that most of the skin has. | `pieces.py`: "open pod, that side finely meshed" | Vote by area |

With all five in place, the 173 Assembly tests pass and every check of mine ends right.

Smaller, at the same time if it is cheap:

- With point 4 settled, the time is right for bare metal, but too short for a coated body with many frequencies: 1.6 times at elevation 0 and 2.7 times at elevation 15. Trial looks with the coating and at the entered elevations would settle it. Or the guide says so; "usually good to a fifth" holds for bare metal only.
- The button "Use 0.9°" replaces two sectors by one sweep over everything between them, and an entry that it cannot read, such as `-30:30`, by a full circle (`dialog_use.py`). In the patch it stays away in these cases.
- The two notes below: the count for a sheet with two sides, and peaks at the advised step.
- Very long runs read "1.1e+02 hours".

## The final test of all six

On `main` `8622e73d` with `8fbfae0c`, tree `7416429b`.

- **Linux:** 71 of 71 test files. Of 2,329 recorded results 2,326 are identical to `main`. The other three are the seam around a tube, which no longer fades toward edge-on unless asked to: that is UPD-042, and the owner agreed.
- **Windows:** 57 of 57 test files, 14 of 14 area checks, the GHOST folder alone, and 10,446 random actions without an error. The own checks of all six end as on Linux.
- A coating from FREDDY reaches the estimate with the right level and phase, on both systems (`../UPD-053/freddy_to_estimate.py`).

## Reversed pieces (UPD-057)

`pieces.py CHECKOUT` builds a box with a pod beside it and a seam on the pod, with the mesh drawn in fourteen ways. Before the update an inverted pod was refused, now it gives the result of the clean mesh to the last digits, also in millimeters and inches and 9 m from the origin. Hollow bodies, sheets with two sides and open pieces
give the same result as before. The normals that a feature brings along decide which side counts, so a piece that is turned the wrong way can only lead to a refusal, never to a wrong level.

Small: a curved sheet drawn from both sides has no volume, and rounding decides its sign. The note for the record then says "256 of the 280 triangles of the surface mesh faced inward", which isn't so. Nothing else changes. A volume below about 1e-9 of the area to the power 1.5 could count as none.

## Azimuth step and run time (UPD-058)

**Step.** Half a wavelength over the width is the right rule: up to it the average over a full turn is exact for a field with this bandwidth. With my bodies (`steps_and_time.py CHECKOUT steps`) it is within 0.1 dB at one lobe and up to 1.3 dB off at two. The highest level can still be missed by up to 4 dB, where a look falls
halfway between a flash and its first null. Half the advised step brings that to 1 dB. The guide could say so, because "follow every lobe" sounds as if peaks were right too.

**Time** (`steps_and_time.py CHECKOUT time`), what the window tells against the run itself on 4 processors:

| Body | Skin | Elevation 0 | Elevation 5 to 15 |
|---|---|---|---|
| Winged body | bare metal | 0.8 to 0.9 times | **1.6 to 1.7 times as long** |
| Winged body | coated, 1 frequency | 0.8 times | 1.3 to 1.5 times |
| Winged body | coated, 41 to 161 frequencies | 1.4 times | **3.2 to 4.8 times as long** |
| Ellipsoid | bare metal and coated | 0.6 to 1.3 times | |

This is what the calculation tells when it runs alone. The window makes it slower and so tells 3 to 5 times more (point 4). The trial looks lie at elevation 0, where a wing shows only its edge, and always count bare metal.

**The window** (`dialog_use.py CHECKOUT`): closed or given another mesh while the trial looks run, it stops them within 0.3 s and shows only what belongs to the mesh that is chosen now. Missing and broken meshes, entries such as 0 GHz or elevation 90, and wrapped azimuths are handled. It stood still for at most 0.2 s.

## Together with the other sessions' updates

`estimate_in_use.py CHECKOUT`: an estimated body, bare and coated, goes through the operations of the Datasets tab (UPD-052 of the Plotting session) and then into a build. The mark survives every operation and saving, and the built vehicle is marked too. The nose counts as known only as long as the file holds the looks as they were estimated.
A wing that the mesh holds is refused in every case.
