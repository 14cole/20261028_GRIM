# UPD-153: a fin without thickness has two sides

- **Version:** `4ba2418e`, from the Assembly session. The owner approved it, the session says.

**State: four small corrections asked for. A tried correction is in [proposed.diff](proposed.diff).**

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
| Nine vehicles saved with `main`, opened and built again ([saved_before.py](saved_before.py)) | The same fields. With **Mirror** on a fin in the mirror plane, the image on the other side counts now, as announced |

## To correct

1. **New, and a wrong result without a word.** In a body whose sides are divided differently and share no corners, each side is an open piece of its own, and `is_sheet` takes it for a sheet. If the directions of the CSV point into the body, they are followed: a seam counts on the inside, and a 3-D part is built there. Before, the seam went on the outside and the 3-D part was refused with the reason. *(`two_sides.py … cracks`, `sheet_surface.py … cracks`)*
2. **The root of a fin.** Where faces are equally near, `nearest` takes the one whose drawn normal fits best. On a fin drawn from the other side the worse one wins: a seam along the root, whose CSV gives the side of the fin, faces out of the body instead. In 484 of 120,000 random places the side depends on the drawing. It was so before, but the update says that the CSV decides. *(`two_sides.py … root`, `sheet_surface.py … root nearest=3000`)*
3. **A bent fin drawn from both sides.** `Skin.outward` rounds the facets off on one of the two sides only. On the other the outward direction is 0.46 degrees off on average and up to 1.14, in place of 0.07 and 0.14 (facets of 2.4 degrees). *(`sheet_surface.py … rounded`)*
4. **A 3-D part on both sides of a fin at the same place** is refused in one CSV: "Rows 2 and 3 of both.csv are the same point." A CSV of lines is accepted. *(`two_sides.py … together`)*

With the tried correction, 6,000 random meshes with 240,000 places are right, and so is everything above.

## For later

A seam along the root of a fin, whose CSV gives the direction along the fin's own plane, counts on one of its sides, and which one depends on the drawing. The directions of the CSV say nothing about the side there. GRIM doesn't mention it.
