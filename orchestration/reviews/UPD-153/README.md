# UPD-153: a fin without thickness has two sides

- **Version:** `4ba2418e`, corrected in `4d3add91`, from the Assembly session. The owner approved it, the session says.

**State: right, and merged into `main` as `0adfe0b9`.**

## What is new

- A fin that the mesh draws as a sheet counts from both sides. A seam or a 3-D part on one side can be mirrored across the plane of the fin, and its image lies on the other side.
- The columns `nx, ny, nz` of the CSV say which side a point is on, also if the mesh draws the fin from the other side only.

## Checked

In the window, on a rocket whose four fins are sheets ([two_sides.py](two_sides.py)), and the surface by itself against a calculation of my own ([sheet_surface.py](sheet_surface.py)):

| | Result |
| --- | --- |
| A seam and a 3-D part on one side of a fin, mirrored across the plane of the fin | The field is that of a CSV with both sides, and what the image adds is the mirror image of the field |
| The same with a fin drawn from one side, from the other and from both | The same field |
| A feature on a flat side of a closed body in the mirror plane | Refused, and GRIM says why |
| 6,000 random meshes with 240,000 places, and 1,200 random closed bodies whose sides are divided differently ([parted_bodies.py](parted_bodies.py)) | The outward direction is right, and the inside of a body is never given |
| Nine vehicles saved with `main`, opened and built again ([saved_before.py](saved_before.py)) | The same fields. With **Mirror** on a fin in the mirror plane, the image on the other side counts now, as announced |

## Corrected on the way

1. In a body whose sides share no corners, each side was taken for a fin, and a CSV that points into the body was followed. Now a fin has to be open to both sides.
2. At the root of a fin, the side depended on how the fin is drawn. Now the CSV decides.
3. On a bent fin drawn from both sides, the outward direction was up to 1.14 degrees off on one side. Now it is 0.14 on both.
4. One CSV can have a 3-D part on each side of a fin at the same place.

## For later

A seam along the root of a fin, whose CSV gives the direction along the fin's own plane, counts on one of its sides, and which one depends on the drawing. The directions of the CSV say nothing about the side there. GRIM doesn't mention it.

## Tests

New tests for the two sides of a fin, for bodies whose sides share no corners, and for each point above. The complete runs on Linux and Windows are on the page of [UPD-156](../UPD-156/README.md).
