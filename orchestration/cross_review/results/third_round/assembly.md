# Third round, Assembly

Four of the five findings are confirmed as faults. Values are dBsm, VV, 3 GHz unless noted.

## 1. A straight seam on a round body is hidden by its own flat triangle at low elevations (this morning too)

The guide says that "a faceted curved surface does not hide the line lying on it". That holds along the seam only, not across it. The example rocket with `seam.grim` along the tube, 1 degree off the top, seen square to the seam (azimuth 0). Right is the 2-D response over the length of the seam:

| Elevation | 1 | 1.5 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- | --- |
| Right | -21.1 | -20.6 | -20.2 | -19.3 | -18.4 |
| Now | -20.9 | none | none | none | -18.3 |
| This morning | none | none | none | none | -18.3 |

Since a line counts edge-on, a sweep over elevation now jumps twice. Script: [assembly_seam_on_tube.py](scripts/assembly_seam_on_tube.py).

How often it happens for a seam along a tube of 3 inches radius, at 20 places across a facet, lost from one side ([assembly_seam_places.py](scripts/assembly_seam_places.py)):

| Sides of the tube | 0.5 degrees up | 1 | 2 | 3 | 5 |
| --- | --- | --- | --- | --- | --- |
| 24 | 90% | 90% | 70% | 60% | 30% |
| 36 | 90% | 80% | 60% | 40% | 0 |
| 72 | 80% | 60% | 20% | 0 | 0 |
| 120 | 70% | 30% | 0 | 0 | 0 |

A 3-D part at the same places is never lost there: since UPD-196 its shadow rays start level with the corners of its triangle (`_point_shadow_origin`).

**Cause:** `_line_shadow_origins` (`assembly/calculation/workflow.py`) lifts a line only above the skin right under it, and `trace_lines` lifts only looks within 0.25 degrees.

## 2. A seam that starts at the tip of a cone reads differently from the left and the right (this morning too)

Cone 20 inches long with a base radius of 5 inches, meshed with triangles from the tip to the base, seam along an edge of the mesh from the tip back, elevation 0. By symmetry both sides are the same, -23.3 as for a seam in the middle of a triangle:

| Sides of the cone | From the right | From the left |
| --- | --- | --- |
| 24 | -19.8 | none |
| 36 | -21.0 | -55.7 |
| 72 | -22.2 | -42.7 |
| 180 | -22.9 | -34.9 |

Script: [assembly_seam_from_tip.py](scripts/assembly_seam_from_tip.py).

**Cause:** at the tip `Skin.outward` returns the direction of one of the flat triangles there. A line with two points turns from it to the right one along its whole length. For a line, the direction at a tip is the one just behind the tip along the line.

## 3. An open vehicle is stuck when its saved file of points is gone (new today)

Save a vehicle as A, delete `A.assembly.points.csv` outside of GRIM. **Save**, **Save as**, reading the original CSV again, adding a part and removing the part all stop with "was not found". This morning all of that worked. Script: [assembly_points_deleted.py](scripts/assembly_points_deleted.py).

**Cause:** since the vehicle reads its own saved files (`_save_to` in `assembly/vehicle_file.py`), there is no second copy. A vehicle opened from its file was stuck this morning too.

## 4. Edge-on, one frequency depends on the others in the body's file (new today for lines)

Seam of 12 inches on a flat deck, 0.3 inch wall 8 inches away, elevation 0, 2 GHz: -35.9 if the body holds 2 GHz alone, nothing if it holds 2 and 3 GHz. Right is -35.9 (the wall is 0.05 wavelengths high). A 3-D part did the same this morning. Script: [assembly_two_frequencies.py](scripts/assembly_two_frequencies.py).

**Cause:** the shadow rays along the skin start 1/16 wavelength up, of the highest frequency. It takes a low step beside the part to notice: the example vehicle changes by 0.1% of its peak.

## Not a fault

A 2-D response from 1 to 179 degrees is refused for a seam on a flat top in a cut at elevation 0, "needs [0, 180] deg". This morning such a vehicle was built, with the seam missing without a word. The guide says to solve 0 to 180 degrees.

## Checked and right

Lines on a plate, on tubes of 24 to 180 sides in inches and meters, on a fin, over the edge of a box and beside blocks: within 0.3% of the peak of an own sum. Closed rings within 2 to 9%, random curves on an ellipsoid within 7%. Parts and lines add up exactly. Save as and back, two vehicles in one folder, moved and copied folders, files found again, one CSV in two parts, parts left out. Build times are within 20%.
