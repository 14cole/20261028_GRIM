# UPD-057 and UPD-058 (Assembly), and the final test of all six Assembly updates

| | What | Result |
|---|---|---|
| UPD-057 | A build turns closed pieces of the body mesh that are drawn inside out, such as a mirrored wing | Right |
| UPD-058 | The estimate window advises the azimuth step and tells how long the run takes | The step is right. The time is right for bare metal at elevation 0, otherwise too short |

Both share a branch with UPD-042, 043, 045 and 053 (`8fbfae0c`), so the six are tested and merged together.

## Reversed pieces (UPD-057)

`pieces.py CHECKOUT` builds a box with a pod beside it and a seam on the pod, with the mesh drawn in twelve ways. Before the update an inverted pod was refused, now it gives the result of the clean mesh to the last digits, also in millimeters and inches and 9 m from the origin. Hollow bodies, sheets with two sides, open pieces and
pieces with one side drawn the wrong way give the same result as before. The normals that a feature brings along decide which side counts, so a piece that is turned the wrong way can only lead to a refusal, never to a wrong level.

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

The trial looks lie at elevation 0, where a wing shows only its edge, and always count bare metal. "Usually good to a fifth" in the guide holds for that case only. Trial looks at the entered elevations and with the chosen coating would settle it.

**The window** (`dialog_use.py CHECKOUT`): closed or given another mesh while the trial looks run, it stops them within 0.3 s and shows only what belongs to the mesh that is chosen now. Missing and broken meshes, entries such as 0 GHz or elevation 90, and wrapped azimuths are handled. It stood still for at most 0.2 s.

## Together with the other sessions' updates

`estimate_in_use.py CHECKOUT`: an estimated body, bare and coated, goes through the operations of the Datasets tab (UPD-052 of the Plotting session) and then into a build. The mark survives every operation and saving, and the built vehicle is marked too. The nose counts as known only as long as the file holds the looks as they were estimated.
A wing that the mesh holds is refused in every case.
