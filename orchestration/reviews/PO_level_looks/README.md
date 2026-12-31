# PO Solver: looks that lie exactly in the plane of a wing

Found on 2026-12-30 while [UPD-267](../UPD-267/README.md) was reviewed. Not a fault of that update: it was in `main` before. [The patch](half_each.diff) is in `main` since 2026-12-31, with [UPD-272](../UPD-272/README.md); "`main`" below is the version without it.

**At elevation 0 rounding decides which side of a level wing counts, piece by piece.** An edge counts if nothing stands between it and the radar. GRIM asks this over the nearer of the two faces beside the edge. In the plane of a wing both are equally near, and they differ by some 1e-15 radians. Where a fuselage or a pod hides the edge on one side only, some pieces of the edge then count and others don't.

[`level_looks.py`](level_looks.py) compares the field at elevation 0 with the mean of the fields a thousandth of a degree above and below, for random vehicles: a tube with a nose, a wing at any height, up to three pods. Levels within 30 dB of the peak, VV and HH at 1 and 3 GHz:

| | Levels | More than 1 dB off | More than 3 dB off | Most |
| --- | --- | --- | --- | --- |
| `main`, seed 1, 24 vehicles | 4,802 | 52 | 10 | 4.9 dB |
| with the patch | 4,793 | 11 | 2 | 4.5 dB |
| `main`, seed 2, 40 vehicles | 8,034 | 65 | 10 | 6.5 dB |
| with the patch | 8,027 | 20 | 1 | 3.1 dB |
| `main`, seed 3, 40 vehicles | 7,801 | 40 | 2 | 11.3 dB |
| with the patch | 7,795 | 15 | 2 | 11.3 dB |

So it is rare: 22 of 20,637 levels at elevation 0 are more than 3 dB off, with the patch 5. But it jumps with the smallest change of the drawing, and most cuts are taken at elevation 0. Compared with the same vehicle whose wing has many corners along the span, single weak levels were up to 20 dB off (number 28 of [`strips_random.py`](../UPD-267/strips_random.py)).

**The patch:** where both faces are equally near, each counts half. That is the mean of a look from just above the plane and one from just below, as the solver already does for a look along a face. It covers both ways to look: from the front the two angles are the same, from behind they are 0 and 360 degrees. `test_assembly_mesh` passes with it. The patch brings a test of its own, `test_a_look_in_the_plane_of_a_wing_is_like_the_looks_beside_it`: a wing with a round front and a block on one side of it, as drawn and turned in space. It fails on `main` in all four cases, by 0.5 to 1% of the field, and passes with the patch.

**What stays with it:** a pod whose top lies exactly in the plane of the wing's lower face, and which sticks out behind the wing. There the ray itself runs in a face. The two levels of seed 1 are such a case, and so are the two of seed 3.

```
python level_looks.py CHECKOUT SEED COUNT [GHZ=1,3] [show] [ONLY=NUMBER,...]
```
