# UPD-093: the 3-D view of the PO Solver tab draws thin parts without dark flecks

Commit `fb665953` of the Assembly session, on `main` d13e1d60. Corrected in `f204751b`, which came with UPD-100.

**State: right, with the correction in `f204751b`.** The new view is far closer to an exact picture than `main`. As first submitted, a body with very many small thin parts left the view empty. Now all 13 difficult bodies of `how_many.py` fit, `too_many.py` draws the rocket with 1,200 patches, and 60 more random bodies of `any_mesh.py` are drawn. Only needles thinner than about a hundred-thousandth of their length lose a good part of it or vanish, as with the tried patch.

## What is better

`exact_picture.py` draws a finned rocket in the tab and compares it with an exact picture of the same mesh, in which every pixel has the color of the nearest triangle. Share of the rocket's pixels with a wrong color, on average over 4 to 6 views:

| Rocket | `main`, at rest | UPD-093, at rest | `main`, turning | UPD-093, turning |
|---|---|---|---|---|
| 10,176 triangles, even mesh | 16.7 % | 0.09 % | 98 % | 0.03 % |
| 89,824 triangles, even mesh | 26.8 % | 0.22 % | 99 % | 0.12 % |
| 18,636 triangles, as a CAD program exports it | 42 % | 0.9 % | 99.6 % | 0.9 % |
| 56,076 triangles, as a CAD program exports it | 26 % | 0.7 % | 24 % | 0.6 % |

"As a CAD program exports it" means long triangles along the tube, two for each flat face, and most of them on small round parts. With the nose hidden, so that one looks inside, and with an open tube the view is as good.

Reading takes longer, but in the background: the window stands still for about 50 ms, as before.

| Triangles | Shown after: `main` | UPD-093 with the remedy | One picture while turning: `main` | UPD-093 |
|---|---|---|---|---|
| 357,376 | 0.7 s | 1.6 s | 24 ms | 63 ms |
| 1,939,584 | 3.5 s | 9.5 s | 16 ms | 71 ms |

## The fault

`for_the_view` returns "about" 28,000 triangles, and the view takes 30,000. With many small thin parts it returns more than that:

| Body | Triangles | For the view |
|---|---|---|
| Rocket with 1,200 thin patches | 270,720 | 32,976 |
| 400 thin fins | 88,000 | 37,277 |
| 10,000 small boxes | 120,000 | 42,679 |

`add_body_triangles` then drops some of the triangles, but not of `closed` and `color`. `_OutsideCollection.do_3d_projection` stops with "operands could not be broadcast together with shapes (30000,) (32975,)", and the 3-D view stays empty. `too_many.py` shows it in the tab, `how_many.py` counts for 13 difficult bodies.

**Since UPD-097** this code is in `GRIM_Backend/assembly/skin_view.py`, and the fault is still there: the rocket with the patches gives 31,010 triangles, and the view of the PO Solver tab stays empty. The Assembly tab draws the same body, because it limits triangles and marks together. `../UPD-097/tried.diff` has the remedy for the new place and replaces both diffs here. With it all 13 bodies fit, and the rocket is drawn with 26,014 triangles.

**Tried (`tried.diff`):** `for_the_view` thins the mesh again with a smaller aim until it fits. All 13 bodies fit then, and the rocket with the patches is drawn. For a rocket without patches nothing changes.

**Optional (`long_sides.diff`, on top):** long triangles are split after thinning too, not only in small meshes. That is one line less, and it halves the wrong pixels of the large CAD rocket: from 0.9 to 0.6 %, with the nose hidden from 1.7 to 0.4 %. What is wrong there now is a strip at the root of a fin, which the long triangles of the tube cover.

## Also checked, with both diffs unless noted

| Check | Result |
|---|---|
| `any_mesh.py`: 170 random bodies of one to 3,000 pieces, open, turned over, doubled, with corners slightly off, triangles without an area, loose ones, units from 1e-6 to 1e6 (90 of them without `long_sides.diff`) | No error, never too many triangles. The outline stays whole, except for parts thinner than about a hundred-thousandth of the body |
| Clicks, colors, hidden blocks, a coated part: `../UPD-078/colors_and_eyes.py`, 103 random steps (`tried.diff` only) | Right |
| Rays with bounces through the transparent body: `../UPD-068/rays_window.py` (`tried.diff` only) | Right |
| Windows, 1920 x 1080, at 100 and 150 percent: `exact_picture.py`, `too_many.py`, `speed.py` (`tried.diff` only) | At most 0.5 % wrong pixels in any view; 63 ms for a picture while turning, with 357,376 triangles |
| All tests and probes, with UPD-091 to 096 as submitted | Linux 86 of 86 files; Windows 72 of 72 files and 14 of 14 probes, 7,966 random actions without an error. All 2,330 recorded results are identical |
