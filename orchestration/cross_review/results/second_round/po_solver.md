# PO Solver, the numbers: the findings, repeated

Plates, dihedrals, trihedrals and flat-walled ducts agree with a separate ray tracer in level, phase and all polarizations; spheres solved with GHOST within 0.06 dB. Coatings with bounces, moved and turned rockets, 14 random round bodies, one and two processes, and the solver with and without its C library are right.

**1. Looks into a round pipe read up to 13 dB too low. Confirmed.**
A missile 4 m long with an open tailpipe 0.24 m wide and 0.6 m deep, 10 GHz, 72 sides, against GHOST's exact solution of the same pipe:

| Off the tail | Exact, VV / HH | GRIM less exact |
|---|---|---|
| 3 to 15° | 9.1 / 6.8 dBsm | −4.1 / +0.4 dB |
| 18 to 30° | 0.0 / 1.7 dBsm | −1.6 / −5.1 dB |
| 33 to 45° | 1.9 / −3.8 dBsm | −11.2 / −2.7 dB |
| 48 to 63° | −6.7 / −4.0 dBsm | −10.6 / −13.4 dB |

43 % of the rays that enter at 40° off the tail are lost, 78 % at 56°, and GRIM says nothing. A finer mesh makes it worse. A tube of rays that lands on a curve is split into four, and the four go on from the plane of the triangle that the middle one hit. On a hollow wall that is behind the neighboring triangles, so they count as met from inside. Ducts with flat walls are right.
With the four put back on the skin (a trial outside GRIM), at most 1 % is lost, and the two worst rows become −4.7 / +3.6 and +4.3 / −2.3 dB.

**2. "Solve the round body with GHOST" can take only a part of the body. Confirmed.**
A rocket body 1.6 m long whose nose is a separate solid, with a shoulder in the bored tube, as CAD assemblies are often drawn. GRIM finds two outlines and solves the longer one, the tube alone: within 30° of the nose +16.9 / +14.0 dB (VV / HH) at 1.5 GHz, no look within 3 dB, and no message. PO alone is within +2.5 / −2.2 dB there. If the two solids only touch with other triangles: +2.0 / +0.1 dB.
Until this is corrected, export the nose and the tube as one solid.

**3. Too few shadow rays on long bodies. Confirmed, smaller.**
From 20,000 pieces of skin on, GRIM checks the shadow of fewer points than its own limit allows: 2,157 instead of 20,000 on a finned rocket 3.2 m long at 10 GHz. 72 % of the looks are within 3 dB of the answer with four times finer pieces, 82 % with every piece checked, for 2 seconds more.

All three went to the PO Solver session.

Scripts: `po_pipe.py`, `po_pipe_exact.py`, `po_lost_rays.py`, `po_other_frequencies.py`, `po_reland.py` (1), `po_two_solids.py` (2), `po_shadow_rays.py x 10 3.2 72,0.05` (3); start them with `x` as the first argument.
