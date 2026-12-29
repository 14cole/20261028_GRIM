# Thin rounded front edges: found in a coarse mesh, missed in a fine one

- **Version:** `main` `c01fce49`. Nothing in GRIM was changed for this page. The owner asked on 2026-12-29 whether a sharp front edge is more accurate, and whether that is like edge detection.
- **Exact answers:** from GHOST, which is part of GRIM: its 2-D solver for long fins and wings, its solver for round bodies for the round plate. Bare metal, PO without bounces.

## What was found

The PO solver already looks for edges in the mesh. Where two neighboring triangles bend by more than 30°, it adds what an edge returns (from 10 to 30° only for a single bend). A rounding that is meshed in steps of 30° or less goes on turning, so it counts as curved skin and gets no edge return.

For a nose or a body that is right. For the front edge of a thin fin it is not: a rounding much thinner than the wavelength is an edge to the radar. So the same fin reads differently by how finely its front edge is meshed, and **the finer mesh gives the wrong answer**, in the field along the edge. That is HH for a level wing or fin, and VV for an upright one.

![One fin, meshed finely and coarsely around its front edge](thin_edge.png)

HH less exact, averaged from 0 to 30° from the plane of a long fin, 12 in deep, with a half-round front edge:

| Thickness | Frequency | Thickness in wavelengths | 3 to 5 steps around the edge | 6 steps or more |
| --- | --- | --- | --- | --- |
| 0.25 in | 1.5 GHz | 0.03 | -1.4 to +0.5 dB | **-15.3 dB** |
| 0.25 in | 3 GHz | 0.06 | -1.4 to +0.1 dB | **-9.7 dB** |
| 0.25 in | 6 GHz | 0.13 | -1.1 to -0.3 dB | **-5.4 dB** |
| 0.25 in | 10 GHz | 0.21 | -0.5 to -0.4 dB | -2.9 dB |
| 0.5 in | 1.5 GHz | 0.06 | -1.2 to +0.3 dB | **-10.0 dB** |
| 0.5 in | 3 GHz | 0.13 | -1.1 to -0.3 dB | **-5.4 dB** |
| 0.5 in | 6 GHz | 0.25 | -0.4 to -0.2 dB | -2.2 dB |
| 0.5 in | 10 GHz | 0.42 | +0.1 to +0.5 dB | -0.3 dB |
| 1 in | 1.5 GHz | 0.13 | -0.8 to 0.0 dB | **-4.9 dB** |
| 1 in | 3 GHz | 0.25 | -0.3 to -0.2 dB | -2.2 dB |
| 1 in | 6 GHz | 0.51 | +0.1 to +0.4 dB | 0.0 dB |
| 1 in | 10 GHz | 0.85 | -0.4 to -0.2 dB | 0.0 dB |

With 3 to 5 steps, every look from 0 to 60° is within 3 dB in all twelve cases. A front edge cut square is as good up to a quarter of a wavelength of thickness.

- **In 3-D it is the same.** A round plate, 12 in across and 0.25 in thick, whose rim is seen at every slant. HH within 3 dB of exact, meshed finely → coarsely: 25 → 67% of looks at 1.5 GHz, 2 → 74% at 3 GHz, 15 → 100% at 6 GHz, 49 → 100% at 10 GHz.
- **One swept fin** (front edge 10 in long, 0.25 in thick) seen square to its front edge, 52° from the nose: exact (from the 2-D solution, for an edge this long) -15.9 dBsm at 1.5 GHz and -15.2 at 3 GHz. Fine mesh -30.2 and -24.5, coarse mesh -16.8 and -16.8.
- **Airfoils** follow the same rule: 16 in deep and 6% thick, HH at 1.5 GHz is within 2.4 dB with 8 to 40 points on each side, and 6.2 dB too low with 60.

## What it does not mend

**The field across the fin** (VV for a level fin) is too high near the plane of the fin. For the fin in the picture, from 0 to 10° it is 15 dB too high on average, and finding the edge makes that 21 dB: 57 → 36% of its looks are within 3 dB. For the round plate it helps a little up to 6 GHz. No shape of the front edge that was tried puts it right.

In a trial with the edge's return for the field along it only (not in GRIM), HH on the round plate is as good as with all of it, and VV stays about as it is today.

**A whole vehicle was not compared with an exact answer.** On a 96 in rocket with four such fins, finding the edges moves single looks by up to 17 dB in HH and 25 dB in VV, most of all from 30 to 60° from the nose. That shows how much is at stake, not that the whole rocket gets closer.

## What follows

- **With GRIM as it is:** mesh the rounding of a thin fin or wing in 3 to 5 steps from one side to the other, or cut it square. Tested up to 1 in of thickness and 10 GHz.
- **A possible change, for the owner to decide:** take a rounding much thinner than the wavelength for one edge, however finely it is meshed. Before that goes into `main`, a whole vehicle should be compared with a full-wave solution.

## To run it again

- [thin_edges.py](thin_edges.py) `CHECKOUT facets|airfoils|plate|fin`, or `CHECKOUT curves CURVES.npz` for the picture, which [edge_plot.py](edge_plot.py) `CURVES.npz OUT.png` draws. Each part takes less than a minute.
- [rocket_fins.py](rocket_fins.py) `CHECKOUT GHZ`: the whole rocket.
