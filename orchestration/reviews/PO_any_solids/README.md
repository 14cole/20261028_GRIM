# PO Solver: any bodies, drawn as one solid or as several

Not a submission, but a check of `main` (`b0a1b1e3`, later with UPD-263 and UPD-265 on top of it) for a whole class of faults: PO alone should
return the same for a vehicle drawn as several solids that touch or go into each other as for their exact union drawn as one.
The union comes from a library that isn't part of GRIM.

**Result: 233 of 236 random vehicles agree. The other three show a new fault, and it is the ONE solid that is wrong.**
All three have pods under a wing.

| Vehicles (1.5 and 4 GHz, 1.2 to 2.4 m long) | Levels within 30 dB of the peak that are over 3 dB apart |
| --- | --- |
| nothing on the tube; fins on it, across a joint or behind the rear; a wing; a pipe in the rear | 15 of 101,700 |
| a fairing along the tube | 13 of 23,700 |
| a wing with pods on pylons | 146 of 33,300, of these 126 in three vehicles, by up to 10.5 dB |

## The fault: a long edge is judged at its middle only

GRIM decides once for each side of a triangle whether it counts as an edge: it follows the skin from the *middle* of that side.
CAD writes the straight front edge of a wing or plate as one long side. If something small stands on the skin beside its
middle, such as a pylon, a post, an antenna or a strut, or if a small pocket is cut in there, GRIM takes the edge for the rim of a low step, and
**the whole edge loses its strength**, from one end to the other. A little farther along it counts in full. The part has to stand within about a tenth of a
wavelength of the edge: the post below takes strength away up to 30 mm behind it at 1 GHz, not at 45 mm, and at 3 GHz not at 20 mm.

Plate 300 x 1000 x 15 mm, on it a post 20 x 20 x 60 mm, both one solid. "Counts" is the strength of the front edge, 1.00 is right.
The levels are those of the same shape with one more corner on that edge.

| | Counts | VV over 3 dB off | HH over 3 dB off |
| --- | --- | --- | --- |
| Post 5 mm behind the middle of the edge, 1 GHz | 0.50 | 10%, up to 9 dB | 37%, up to 5 dB |
| the same, 3 GHz | 0.00 | 10%, up to 14 dB | 18%, up to 5 dB |
| Post 12 mm behind it, 1 GHz | 0.26 | 14%, up to 15 dB | 40%, up to 5 dB |
| Pocket 10 mm deep, 5 mm behind it, 1 GHz | 0.46 | 6%, up to 6 dB | 14%, up to 3 dB |
| Half-round front edge, plate 6 mm thick, post 2 mm behind it, 1.5 GHz | 0.00 | 12%, up to 14 dB | 55%, up to 12 dB |
| the same, 3 GHz | 0.00 | 6%, up to 10 dB | 46%, up to 10 dB |
| Any of the posts a quarter of the span farther along | 1.00 | none, at most 0.9 dB | none, at most 0.6 dB |

Against a full-wave solution (a solver of the reviewer, not part of GRIM), sharp plate at 1 GHz, post 5 mm behind the edge: in HH 41% of the looks are within 3 dB as one piece, and
66% with the additional corner; the typical error falls from 3.5 to 1.4 dB. VV is typically 8 to 9 dB off either way, 7 and 12% within 3 dB: PO alone can't do VV at so thin a plate.

(Corrected on 2026-12-30: VV and HH had changed places in this table, because the script named them about the plate's span and not about the vertical, and the first comparison with
full wave had set PO's VV beside the other solver's HH. The fault and its remedy stay as they were.)

It is in every version since the rule for small roundings (UPD-212). Older versions count sharp edges in full, but not the rounded ones.

**Until it is corrected:** draw the pylon, post or antenna as a solid of its own that touches the skin or goes into it, or
give long edges more corners, such as one every tenth of the span. A body whose mesh is fine everywhere isn't affected.

## A remedy, tried

[long_edges.diff](long_edges.diff), against UPD-263's commit `1790bfb6` (it fits UPD-265's `153e3a44` too): a side longer than 1/80 of the body is cut into pieces for this rule, and each piece is judged by what
stands beside *it*. The mesh, the number of edges that GRIM shows and the edges of fine meshes stay as they are.

- A long side of a cone has one radius, that of its middle. Pieces nearer the tip must not be taken for small roundings. So a piece counts no
  more than the middle does, or the nearest piece to it that nothing stands beside. (A first form without this failed the session's own test
  `test_where_there_is_no_such_edge`.)
- Only sides whose middle counts, or has something beside it, are looked at piece by piece. That keeps the time down.
- An edge can run the other way than its pieces, as bare metal comes last at a seam.

| Check | `main` or UPD-263 | With the remedy |
| --- | --- | --- |
| All rows of the table above | see there | counts 0.97 to 1.01, at most 0.9 dB apart |
| Half-round front edge of a plate 12 mm thick, 1.5 GHz, post 2 and 6 mm behind it | 0.00 and 0.23 instead of 1.01 | 1.01 and 1.01 |
| The three vehicles | 27 of 850, 73 of 807 and 26 of 841 levels over 3 dB | 0 of 845, 0 of 802 and 1 of 833 |
| Nose cone, tube and boat tail in strips over their whole length, a post on one strip ([post_on_strips.py](post_on_strips.py)) | no side of a strip counts | the same; at most 1.7 dB from the two solids |
| Bodies without such edges, in long strips and in rows ([no_edge.py](no_edge.py)) | | the same shares on all 12 meshes |
| 160 random vehicles (`any_solids.py`, seed 2), levels over 3 dB apart, one solid and several | 57 of 113,400 | 24 of 113,400, with the correction of UPD-265 as well |
| The 92 tests in `test_assembly_mesh.py`, the 12 of the class `SmallRoundings` among them | pass | pass |
| Time to find the edges, tube of 3 m with 360 sides in one row, 0.1 / 0.3 / 1 / 3 GHz ([long_time.py](long_time.py)) | 0.60 / 0.52 / 0.52 / 0.4 s | 1.15 / 0.77 / 0.74 / 0.4 s, once per run |

## Start

```
python any_solids.py CHECKOUT SEED COUNT CSG=FOLDER          # FOLDER holds manifold3d
python post_on_edge.py CHECKOUT [CHECKOUT ...] [GHZ=1,3] [BACK=5,12] [ROUND=8 PLATE=300,1000,6] [SIZE=20,20,-10]
python post_on_strips.py CHECKOUT CSG=FOLDER [SIDES=24,48]
```
