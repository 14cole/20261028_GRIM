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

## Trials of 2026-12-29 for fault 2, and what remains (orchestrator)

**Fault 2, a round body made of several solids.** `scripts/po_solids_trial.diff` (for `round_body.py`, on `main` with UPD-212) joins the outlines of solids that touch, overlap or fit into each other within a thousandth of the body's length. `_cut` follows each solid by itself where several meet at one corner, collects loops that do not reach the axis (pipes) as well, and `_joined` keeps only what no other solid covers. If no joined line goes from axis to axis, the longest outline is used as today.

- `scripts/po_assembled_outline.py x`: 14 bodies, such as a nose that touches the tube, a nose with a shoulder and 0 to 0.5 mm of play, a pipe with a nose and a tail plug, separate fins. `main` finds the whole outline in 3 of them. The trial finds it in all 14.
- `scripts/po_assembled_levels.py x 1.5`: "Solve the round body with GHOST" against GHOST's solution of the whole outline, 1.5 GHz, 0 to 180 degrees. Nose and tube with the same triangles at the joint, and a nose with a shoulder without play: 100% of looks within 3 dB. A pipe with a bulkhead, open at the rear: 95% (PO alone 39%). Other triangles on both sides of the joint: 63 to 68%, see below.
- `scripts/po_assembled_coated.py x 1.5`: the nose with a coating of its own (100 ohm). `main` solves the bare tube alone where the nose is a solid of its own, up to 24 dB off. With the trial the coating is on the right part in all 12 bodies, at most 0.1 dB off.
- `scripts/po_assembled_same.py`: 40 random rockets of one solid, with and without separate fins, regular and irregular: outline, axis and skin the same to the last digit.
- Finding the body takes 0.7 to 1.7 s for these meshes, 0.3 to 0.7 s in `main`.

**What remains there: hidden rims return like edges.** Where two solids touch and their triangles differ, the rim of each hidden end face counts as a 90 degree edge, although the skin outside is smooth. `scripts/po_joint_rims.py x GHZ`, PO alone, average within 30 degrees of the nose, against the same body in one solid:

| GHz | two solids | without the two hidden faces |
| --- | --- | --- |
| 1.5 | +2.8 / +4.0 dB | 0.0 / 0.0 dB |
| 3 | +3.4 / +5.2 dB | 0.0 / 0.0 dB |
| 6 | +3.9 / +5.8 dB | 0.0 / 0.0 dB |

An edge is none if one of its two faces is covered right beside it by a skin that faces it, within the play of a joint. A rim that stands out over the other solid keeps its edge, because its face is free beside it.

**UPD-216 (commit db234b34), as submitted.** Nine of the 14 bodies of `po_assembled_outline.py` get the whole outline. The other five have solids that share points at the joint, and there it is as in `main`:

- A nose, a pipe of 2 mm and a tail plug, in one or two pipes: the plug alone, 0.2 m of 1.6 m, is solved as the round body, and nothing says so. 62% of looks within 3 dB (`po_assembled_levels.py x 1.5 "tail plug"`). With a bulkhead in an open pipe it is the 4 mm disk alone.
- A nose with a shoulder without play: "this mesh has none".
- A nose that touches the tube with the same triangles is found once GRIM has read it from a file, because it leaves out faces that lie on each other.

Cause: `_cut` ends an outline where more than two pieces meet (`while len(at[knot]) == 2`), so both solids lose theirs, and `round_ones` never learns of them. `scripts/po_shared_points_trial.diff`, on top of UPD-216, goes on there along the piece that stays outside of both solids (the solid lies to the right of the way, so it is the one furthest to the left): 14 of 14 outlines, and the pipes 100% within 3 dB. A shoulder without play, read from an STL file, is then refused by GHOST with "Duplicate primitive", since the outline runs into the joint and back; `po_solids_trial.diff` gets that one right too.
