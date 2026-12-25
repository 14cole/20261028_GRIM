# UPD-053: the body estimate for coated bodies

**The physics is right, confirmed in two independent ways.** The first version (`e429884f`) gave no result for a body without any edge, and took much memory with many frequencies. Both are settled in `8fbfae0c`: `prisms.py`, `round_bodies.py` and all tests are right on Windows and Linux, and the channel below takes 156 MB instead of 935 with 161 frequencies.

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

## What had to be corrected (settled in `8fbfae0c`)

1. **A coated body without an edge ends in an error**, "array of sample points is empty": a sphere, a blended body, a flat plate. Two of the update's own tests (`test_flat_plate`, `test_two_plates_in_a_corner`) fail for the same reason on Windows and here, with the NumPy 2.4.6 of `requirements.txt`. With the patch the sphere is within
   0.9 dB of the exact solution. [`tried_fixes.diff`](tried_fixes.diff) was my remedy.
2. **Memory with many frequencies.** Every ray carries its field for every frequency. A channel with 17,920 start pieces and 161 frequencies takes 0.2 GB for each look that is worked on at the same time, bare metal next to nothing. On a PC with 16 cores and a larger body that can be several GB. Working on about 40 frequencies at a time
   would keep it small, for a tenth more time.

## Checked beside it

- **From FREDDY to the estimate** (`freddy_to_estimate.py CHECKOUT`): four stacks on metal go through FREDDY's solver and its own file into the estimate of a box, seen square to a side of 1 x 1 m. Level and phase follow the reflection from a transfer matrix of mine from 2 to 18 GHz, within 3 % of metal, and at the deepest
  frequencies (-19 to -35 dB) within 0.1 dB. A file for a stack with air behind it is refused.
- GHOST's exact solver for round bodies stops at a coated disc with a sharp, tilted rim (`tilted-rim disc`), with all four impedances: "BoR near meridian quadrature did not converge". That is older than this update and has nothing to do with it. In bare metal the estimate is within 0.3 dB there, and 1.6 dB low from the side.
- On Windows, all six Assembly updates together: see [UPD-057 and UPD-058](../UPD-057_058/README.md).
- The new rule for shallow edges (10 to 30 degrees, from the revision of UPD-043): on balls, ellipsoids and capsules with coarse, irregular triangles it takes up to a third of these sides for edges, but that changes the level by at most 0.1 dB, and the second bounce by at most 0.4 dB (`../UPD-045/false_edges.py`).
