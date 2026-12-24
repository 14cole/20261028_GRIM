# UPD-053: the body estimate for coated bodies

**The physics is right, confirmed in two independent ways. One fault has to go first: a body without any edge gives no result.** A tried patch is in [`tried_fixes.diff`](tried_fixes.diff). It applies to `e429884f` and also holds my open points of [UPD-045](../UPD-045/README.md).

## Against exact solutions

**Prisms** (`prisms.py CHECKOUT`). A long prism seen square to its axis returns the 2-D field of its cross-section, which GHOST 2-D solves exactly with the same impedance. Six impedances from 15+10j to 900+300j ohm, eight cross-sections with wedges of 20 to 120 degrees and four kinds of inner corners. The submission had no such
comparison for bodies with corners.

| Cross-section | All looks | Into the inner corner |
|---|---|---|
| Wedges of 20 and 70 degrees, box, pentagon | within 0.1 dB | |
| Step | within 0.1 dB | within 0.4 dB |
| Wing on a body | within 0.7 dB | within 0.3 dB |
| Channel | within 0.8 dB | within 1.1 dB |
| Groove of 60 degrees (three reflections) | within 0.2 dB | within 0.9 dB |

The phases agree too. Bare metal is no better on the same shapes.

**Round bodies** (`round_bodies.py CHECKOUT`), against GHOST's exact solver for them: a sphere, a frustum, a chamfered cylinder and a double cone with 60-200j, 900+300j, 377 and 40+90j ohm. Here every edge is seen at every slant. Average levels within 1.3 dB, mostly within 0.5. The looks within 30 degrees of a cone's tip reach
2.3 dB. For the wave along the skin at 40+90j ohm the double cone is 1.9 dB high from the side.

## To correct

1. **A coated body without an edge ends in an error**, "array of sample points is empty": a sphere, a blended body, a flat plate. Two of the update's own tests (`test_flat_plate`, `test_two_plates_in_a_corner`) fail for the same reason on Windows and here, with the NumPy 2.4.6 of `requirements.txt`. With the patch the sphere is within
   0.9 dB of the exact solution.

## Smaller

- **Memory with many frequencies.** Every ray carries its field for every frequency. A channel with 17,920 start pieces and 161 frequencies takes 0.2 GB for each look that is worked on at the same time, bare metal next to nothing. On a PC with 16 cores and a larger body that can be several GB. Working on about 40 frequencies at a time
  would keep it small, for a tenth more time.

## Checked beside it

- On Windows, all four Assembly updates together: 54 of 55 test files (the other one is the fault above), all 14 area checks, `old_vehicle.py`, `estimate_cases.py` and `wing_places.py`.
- The new rule for shallow edges (10 to 30 degrees, from the revision of UPD-043): on balls, ellipsoids and capsules with coarse, irregular triangles it takes up to a third of these sides for edges, but that changes the level by at most 0.1 dB, and the second bounce by at most 0.4 dB (`../UPD-045/false_edges.py`).
