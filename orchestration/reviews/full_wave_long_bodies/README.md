# Full Wave on long bodies at 3 to 10 GHz: why looks near the nose are off, and what cures it

**State, 2027-01-02: trials outside GRIM. Nothing of it is in GRIM yet. That day the owner decided that GRIM keeps its own solver, and that the PO Solver session builds both updates below into the Full Wave tab.**

- On a round body 84 in long, **Full Wave** misses 5 to 12% of the looks from 5 GHz on, most of them near the nose. That holds for bare metal and for a coating that absorbs little; with one that absorbs well it is right. Four causes were found. Each one has a small cure. Together they take next to no memory, and the entries of the matrix take half the time for bare metal.
- With the cures it misses at most 1.1% of them in bare metal from 3 to 10 GHz, and 1.7% with the coatings that absorb little. What is still more than 3 dB off lies below -25 dBsm in bare metal, and below -30 dBsm with coatings.
- The matrix can be kept in packed form, with GRIM's own equations and triangles. The whole finned rocket at 10 GHz, 134,580 unknowns, took 27 minutes and at most 11.4 GB on four cores, and 4 of its 1,448 looks are missed. As a whole its matrix would need 145 GB.

## The body and the rule

The body is 84 in long and 6 in across, with an ogive nose, a boat tail and a flat base ([`round_body.py`](round_body.py)). It is round, so GHOST has an exact answer for it. Full Wave gets it as 4,560 drawn triangles and doesn't know that it is round. 1,448 looks: elevations 0, 10, 20 and 30, azimuth from the nose to the tail in 1-degree steps, VV and HH. A look is missed if it is more than 3 dB off where the right level is -40 dBsm or more, or if it reaches -40 dBsm where it should lie below.

All runs use GRIM's own equations and triangles. Most solve quarters of the body to save memory ([`mirrored.py`](../accuracy_goal/mirrored.py), my script, not part of GRIM).

## What is off, and what the cures bring

Sides of the triangles as the tab takes them. "Near the nose" is within 30 degrees of azimuth from it.

| Skin and frequency | | Missed | Near the nose | More than 3 dB off | Within 1 dB | Most |
|---|---|---|---|---|---|---|
| Bare, 3 GHz | as the tab solves it | 2 | 2 | 0 | 99.6% | 1.3 dB |
| | cured | 1 | 1 | 0 | 100.0% | 0.6 dB |
| Bare, 6 GHz | as the tab solves it | 79 | 63 | 55 | 87.0% | 9.1 dB |
| | cured | 6 | 3 | 0 | 99.1% | 1.9 dB |
| | Codex's solver, finer mesh of its handoff | 36 | 17 | 14 | 85.6% | 4.4 dB |
| Bare, 8 GHz | cured | 5 | 1 | 0 | 99.5% | 1.8 dB |
| Bare, 10 GHz | as the tab solves it | 100 | 74 | 57 | 84.3% | 18.5 dB |
| | cured | 11 | 9 | 5 | 98.9% | 6.3 dB |
| | Codex's solver, finer mesh of its handoff ([from its review](../../cross_review/results/full_wave_solvers/README.md)) | 63 | – | 33 | – | 13.8 dB |
| | the same with its standard fineness, sides of 0.19 wavelengths (from its review) | 43 | – | 15 | – | 10.5 dB |
| Bare, 10.05 GHz | cured | 9 | 2 | 0 | 98.6% | 2.0 dB |
| Dielectric coating all over, 5 GHz (12 + 123j ohm) | as the tab solves it | 171 | 105 | 151 | 67.0% | 22.5 dB |
| | cured | 25 | 17 | 16 | 91.8% | 20.9 dB |
| Dielectric coating all over, 6 GHz (27.5 + 159j ohm) | as the tab solves it | 79 | 62 | 42 | 82.0% | 8.9 dB |
| | cured | 25 | 20 | 13 | 88.4% | 14.2 dB |
| | Codex's solver, finer mesh of its handoff | 33 | 11 | 26 | 82.9% | 7.0 dB |
| Magnetic coating all over, 6 GHz (220 + 262j ohm) | as the tab solves it | 5 | 0 | 0 | 99.1% | 1.7 dB |
| | cured | 5 | 0 | 0 | 99.4% | 1.4 dB |

With the cures no look in bare metal at -40 dBsm or more is more than 3 dB off in this table, but for five between -40 and -25 dBsm at exactly 10.00 GHz. Solved as a whole, the body has none there (see the packed matrix below). What else counts as missed are looks that come out at -40 dBsm or more where they should lie below. With the two coatings that absorb little, 16 and 13 looks between -40 and -30 dBsm are still off. The farthest one in this table, 20.9 dB, lies 5 degrees of azimuth off the nose at elevation 20: -35.5 dBsm by GHOST, -56.4 by Full Wave with the cures.

GRIM's guide says about 99% within 3 dB at 3.5 to 6 GHz, bare and coated, from two shorter round bodies. On this one it is 95.9% bare at 6 GHz and 89.3% with the dielectric coating at 5 GHz.

## Four causes

1. **The sums between triangles that lie apart are too coarse.** They take three points in each triangle. For a wave that runs along the skin this is wrong by a little everywhere, by the fourth power of the side, and it adds up over the length of the body. So it shows near the nose and the tail. Cure: the three points a little nearer to the middle of the triangle and a little lighter ([`three_points.diff`](three_points.diff)). It costs no time. [`wave_along.py`](wave_along.py) shows it within a minute: what a patch of such a wave sends to another patch is 2.6 to 3.1% off with sides of 0.22 wavelengths, depending on how the triangles lie, and 0.02 to 0.5% with the cure. Codex's solver takes the same three points and has the same error (see the finned rocket below).
2. **The triangles are flat.** At 6 GHz they lie up to 0.28 mm beside the round skin. Cure: the field is corrected after the solution, to first order in that distance, with the currents that are there anyway ([`flat_triangles.py`](flat_triangles.py)). It costs next to no time or memory. The formula holds on balls of metal and of coated skin, against exact series ([`moved_ball.py`](moved_ball.py)). On coated skin there is one more term, with the bending of the skin. It holds on tubes, against exact series ([`moved_tube.py`](moved_tube.py)), but changes next to nothing on the long body: 26 looks missed instead of 25 with the dielectric coating at 5 GHz. So it is left out.
3. **The share of the magnetic equation, 0.01.** A closed metal body rings inside at certain frequencies, as a cavity does. Near one of them the electric equation can't tell how much of the ringing current belongs to the answer (a false resonance). The share protects against that, but the magnetic equation is the less accurate one, and every look pays for it. Cure: no share at all. Some rows of the magnetic equation tell only how much of the ringing currents there is ([`ringing.py`](ringing.py), about 140 lines; more under "Ringing" below). It also saves time, because the magnetic half of the matrix isn't needed any more. A share of 0.004 is the simpler cure and nearly as good up to 8 GHz; at 10 GHz it is too weak.
4. **Coatings with little loss: too little loss on the inner side of the skin.** On coated skin Full Wave solves an electric and a magnetic current, and it is free to choose what the skin looks like from the inside. It takes the coating's own impedance with a resistance of at least 0.1 of its size (`_LOSS` in `full_wave.py`). A coating with little loss guides a wave along the skin. With so little loss inside, the same wave also runs along the inner side, in step with the outer one, and irregular triangles let one leak into the other. Cure: a resistance of at least 0.3 of its size. That is one number. Coatings that absorb well don't change.

### One after the other, bare metal at 6 GHz

| | Share | Missed | Near the nose | More than 3 dB off | Within 1 dB | Most |
|---|---|---|---|---|---|---|
| As the tab solves it | 0.01 | 79 | 63 | 55 | 87.0% | 9.1 dB |
| With 1 | 0.01 | 38 | 21 | 16 | 88.7% | 5.4 dB |
| With 1 and 2 | 0.01 | 20 | 10 | 7 | 94.8% | 6.3 dB |
| | 0.004 | 12 | 4 | 1 | 97.4% | 4.3 dB |
| | 0.002 | 9 | 4 | 1 | 98.4% | 3.4 dB |
| | none | 4 | 1 | 0 | 98.4% | 2.5 dB |
| | none, `ringing.py` | 6 | 3 | 0 | 99.1% | 1.9 dB |

### How much loss inside

At 3 GHz with 1.4 + 65j ohm all over, cured of 1 and 2. The sides of 0.22 wavelengths are coarser than the tab's here (0.18, where only 1 look is missed), to bring the error out.

| Resistance inside, at least | Missed | Within 3 dB | Within 1 dB | Most |
|---|---|---|---|---|
| 0.1 of the size of the impedance, as in GRIM | 41 | 97.4% | 80.7% | 10.9 dB |
| 0.2 | 9 | 99.4% | 86.8% | 8.0 dB |
| 0.3 | 9 | 99.5% | 88.2% | 5.7 dB |
| 0.4 | 10 | 99.4% | 88.7% | 4.3 dB |
| 0.6 | 18 | 99.0% | 85.6% | 4.7 dB |

With the dielectric coating at 5 GHz and the tab's sides:

| | Missed | Near the nose | More than 3 dB off | Within 3 dB | Within 1 dB | Most |
|---|---|---|---|---|---|---|
| As the tab solves it | 171 | 105 | 151 | 89.3% | 67.0% | 22.5 dB |
| With 1 and 2 | 182 | 108 | 159 | 88.7% | 66.5% | 10.3 dB |
| With 1, 2 and a resistance inside of 0.35 of the size | 24 | 17 | 16 | 98.9% | 92.6% | 16.7 dB |
| of 0.6 of the size | 38 | 29 | 28 | 98.0% | 82.4% | 10.6 dB |

## Ringing

An earlier version of this page took a share of 0.004. With it the long round body was worse at exactly 10.00 GHz than beside it, near the nose at elevation 0 and, in VV, at the side. The page said that this was no false resonance. That was wrong: both came from false resonances. The larger a body is in wavelengths, the closer they lie, about three in each MHz for this one at 10 GHz. Two of the exact body's lie 0.7 MHz below and 1.0 MHz above 10.00 GHz, with half widths of only 2 and 11 kHz; on triangles they move by a few MHz. By my estimate a share of 0.004 brings such a current down only to what it is 2.5 MHz beside its resonance, and at 10 GHz that isn't enough. A larger share is no cure: with 0.02 the magnetic equation's own error comes in, and 37 looks are missed instead of 21.

What [`ringing.py`](ringing.py) does instead:

1. The matrix holds the electric equation alone.
2. Three solutions for random right sides bring out the currents that the matrix turns into next to nothing. The ringing ones are among them. It takes at least 16 such currents, and more for a large body: 142 for this one at 10 GHz.
3. Some rows of the magnetic equation, 16 for each of these currents, tell how much of them belongs to each look, together with what the electric equation is violated by then.
4. The field comes from an expression whose error is of second order in that of the currents. The correction for the flat triangles takes the cleared currents. It is quadratic in the current, so what rings too much would spoil it.

No row is taken beside a sharp edge. There the magnetic equation is 20 to 40% off on the finned rocket at 1.5 GHz, elsewhere mostly 2 to 3%, also on the thin fins. With rows from anywhere the rocket got worse at 1.5 GHz: 8 looks missed instead of none.

The long round body, bare, solved in quarters, with cures 1 and 2 in both columns. Looks missed, within 1 dB, the farthest off:

| | Share of 0.004 | `ringing.py` |
|---|---|---|
| 6 GHz | 12, 97.4%, 4.3 dB | 6, 99.1%, 1.9 dB |
| 8 GHz | 8, 98.3%, 1.8 dB | 5, 99.5%, 1.8 dB |
| 10.00 GHz | 21, 94.7%, 8.5 dB | 11, 98.9%, 6.3 dB |
| 10.01 GHz | 25, 96.3%, 18.3 dB | 16, 98.5%, 5.7 dB |
| 10.05 GHz | 15, 96.4%, 2.8 dB | 9, 98.6%, 2.0 dB |

At 10.01 GHz four looks between -40 and -30 dBsm are still more than 3 dB off.

From 0.1 to 1.5 GHz both ways are at most 0.7 dB off at -40 dBsm or more.

Without a share the magnetic half of the matrix isn't needed for bare metal. [`electric_only.diff`](electric_only.diff) leaves it out. That takes half the time for the rows, and the result is the same to the last bit.

## Do the cures harm elsewhere?

**False resonances.** At rare, narrow frequencies the electric equation alone goes wrong, and the magnetic one has to protect. Right on them ([`false_resonances.py`](false_resonances.py)), against the mean well beside them, looks above -40 dBsm within 1 dB and the one farthest off:

| | No share | 0.01, as in GRIM | 0.004 | None, with `ringing.py` |
|---|---|---|---|---|
| Vehicle with four canards, 1509.57 MHz | 84.1%, 24.4 dB | 99.9%, 1.1 dB | 100.0%, 1.0 dB | 100.0%, 0.9 dB |
| 1509.73 MHz | 83.4%, 37.8 dB | 99.9%, 1.1 dB | 99.9%, 1.2 dB | 99.9%, 1.3 dB |
| Finned rocket, 1513.94 MHz | 89.7%, 20.7 dB | 100.0%, 0.3 dB | 100.0%, 0.3 dB | 100.0%, 0.1 dB |
| 1513.96 MHz | 91.2%, 12.3 dB | 100.0%, 0.4 dB | 100.0%, 0.4 dB | 100.0%, 0.0 dB |
| 3001.80 MHz | 93.7%, 22.3 dB | 99.4%, 1.5 dB | 99.9%, 1.0 dB | 99.6%, 2.0 dB |
| 3001.84 MHz | 93.2%, 24.1 dB | 98.9%, 1.5 dB | 99.7%, 1.2 dB | 99.4%, 2.2 dB |

The same holds for small bodies, against GHOST's exact answer ([`partly_coated.py`](partly_coated.py)). A flat disk, 0.3 m across and 6 mm thick, rings at 2030.65 MHz, with the field across its thickness: up to 15 dB off without a share, at most 0.2 dB in the other three ways. A short tube with a coated nose or a coated ring is right in every way, because the coating damps the ringing: at most 1.6 dB off.

**Short bodies with coatings that absorb next to nothing.** Two disks, a tube with flat ends and a cone with a round base, 0.75 to 3 GHz, against GHOST's exact answers; 11 cases each, both with the three points of 1:

| Coating in ohm | Within 3 dB, 0.1 as in GRIM | Within 3 dB, 0.3 | Within 1 dB, 0.1 | Within 1 dB, 0.3 |
|---|---|---|---|---|
| 5 - 150j | 92.4% | 92.3% | 65.7% | 67.6% |
| 0.5 + 188j | 99.8% | 99.8% | 96.8% | 96.9% |
| 60 + 170j, 30 - 60j (not changed by it) | 100.0% | 100.0% | 99.1%, 99.8% | 99.1%, 99.8% |

So short bodies stay as they are. The first coating stays GRIM's weak spot.

**Finned vehicles at 1.5 and 3 GHz.** The twelve cases of [the four vehicles](../codex_full_wave/README.md), against much finer solutions, 17,376 looks:

| | Full Wave as it is | Cured | Codex's solver, its normal meshes |
|---|---|---|---|
| Bare, 1.5 GHz, 5,792 looks | 8 missed, 98.6% within 1 dB | 6, 98.9% | 8, 98.9% |
| Bare, 3 GHz, 5,792 looks | 39, 95.2% | 20, 97.3% | 12, 97.7% |
| Coated, 1.5 GHz, 5,792 looks | 9, 98.4% | 13, 98.4% | 4, 98.7% |

In each group at least 99.5% are within 3 dB. What is left here comes from edges and tips, and Codex's solver has more triangles there.

**The finned rocket at 6 GHz.** 96 in long, 8 in across, bare metal, 1,448 looks, against the cured equations on finer triangles (112,100 instead of 53,684 unknowns):

| | Missed | Near the nose | More than 3 dB off | Within 3 dB | Within 1 dB | Most |
|---|---|---|---|---|---|---|
| Full Wave as it is | 35 | 20 | 26 | 98.2% | 89.2% | 10.7 dB |
| With 1 and a share of 0.004 | 17 | 5 | 8 | 99.4% | 92.4% | 4.2 dB |
| With 1, 2 and a share of 0.004 | 3 | 0 | 0 | 100.0% | 97.2% | 3.0 dB |
| Cured: 1, 2 and `ringing.py` | 5 | 1 | 0 | 100.0% | 98.3% | 2.7 dB |

The whole rocket with the packed matrix (below) misses 5, none near the nose. At elevation 0, drawn with [`over_azimuth.py`](over_azimuth.py):

![Level and difference over azimuth for the finned rocket at 6 GHz](finned_rocket_6.png)

The reference comes from the same equations, so it could share an error with them. So Codex's solver was asked as well, with its own code and its own triangles ([`referee.py`](referee.py)): mesh B of its handoff with finer fins and tips, 53,547 unknowns.

| | Codex's solver as it is set | With six points in each triangle (`near_tolerance=0.01`) |
|---|---|---|
| Against the reference it misses | 23, 14 of them near the nose | 10, 2 of them near the nose |
| Against it, Full Wave as it is misses | 26 | 31 |
| Against it, Full Wave cured misses (the whole rocket) | 23 | 8 |
| Where these two differ by more than 3 dB (31 looks), it is nearer to the cured one on | 12 | 28 |
| Time and memory on four cores | 8.0 minutes, 7.0 GB | 15.5 minutes, 5.5 GB |

As it is set, it takes the same three points for triangles that lie apart (`quadrature('three')` in its `assembly.py`). So it has the error of cause 1 near the nose and the tail, too, and is no judge of it. With six points it confirms the cures. On the long round body at 6 GHz, where the right answer is known, six points take it from 36 missed looks to 28, and from 17 to 10 near the nose. Flat triangles (cause 2) it has in both settings.

## A packed matrix

Full Wave keeps its whole matrix in memory. That sets the highest frequency that fits. Codex's solver keeps a compressed one. [`packed_matrix.py`](packed_matrix.py) does that for GRIM's own equations, in about 330 lines of NumPy and SciPy. It cuts the body in two, and each part in two again, always where the cut meets the least skin: across the body between two sets of fins, or along the root of a wing. What the two sides of a cut do to each other is kept as the product of two thin matrices. The equations are still solved directly, so every further look costs little, and nothing is iterated.

Without a share of the magnetic equation the matrix is its own transpose. On coated skin it is, too, once the magnetic rows have their signs turned. So what the two sides of a cut do to each other is computed, squeezed and kept only once. That halves the work for the rows of the matrix and the memory of the thin matrices. The quarters in the tables above were solved before that, with both halves.

- [`whole_body.py`](whole_body.py) has it, and all the cures, inside GRIM's own class `System`. It needs no mirror plane.
- [`packed_planes.py`](packed_planes.py) uses mirror planes, too.

Against the whole matrix, the same triangles:

| | Unknowns | Whole matrix | Packed | Farthest apart at -40 dBsm or more |
|---|---|---|---|---|
| The long round body, 3 GHz, `tol=3e-4` | 16,461 | 2.17 GB | 0.36 GB | 0.02 dB |
| `tol=1e-3` | | | 0.32 GB | 0.07 dB |
| `tol=1e-3 half` (the thin matrices in 16 bits) | | | 0.25 GB | 0.06 dB |
| `tol=3e-3` | | | 0.29 GB | 0.27 dB |
| 84 in vehicle with four canards and four tail fins, 3 GHz, `tol=3e-4` | 17,931 | 2.57 GB | 0.40 GB | 0.03 dB |

What the tolerance and the storage cost, each by itself: the long round body at 6 GHz (30,918 unknowns, 7.65 GB as a whole) against the strictest solution, `tol=1e-4` in 32 bits:

| Tolerance | Thin matrices | Packed | Farthest apart at -40 dBsm or more |
|---|---|---|---|
| 3e-4 | in 32 bits | 1.03 GB | 0.05 dB |
| 1e-3 | in 32 bits | 0.91 GB | 0.12 dB |
| 1e-3 | in 16 bits, as they are | 0.65 GB | 1.81 dB |
| 1e-3 | **in 16 bits, turned** | 0.65 GB | 0.19 dB |

So the thin matrices can't just be rounded to 16 bits. At 3 GHz that doesn't show (at most 0.06 dB), at 6 GHz it does. Half a closed body by itself is an open hull, and fields ring in it. That makes the matrix behind a cut many times stronger than what it does to the whole body, where the ringing cancels. `turned` in `packed_matrix.py` cures it: each thin matrix becomes one with columns at right angles and a small triangular one. Only the first is rounded; the other goes into the small matrices of the cut. That takes no more memory, and the time is about the same.

The quarters in the tables above and the four runs below were made with 16 bits as they are. With the turned ones the round body at 6 GHz misses 1 look instead of 6, and the finned rocket at 6 GHz 3 instead of 5. Those at 10 GHz are being solved again.

Whole bodies of bare metal with all cures, without any mirror plane, on four cores with nothing else running (`tol=1e-3 half at_once=4`):

| | Unknowns | Whole matrix | Packed | At most in use | Time, 724 directions | Missed | Within 1 dB | Most |
|---|---|---|---|---|---|---|---|---|
| The long round body, 6 GHz | 30,918 | 7.7 GB | 0.7 GB | 2.4 GB | 1.5 min | 6 | 99.2% | 2.1 dB |
| The finned rocket, 6 GHz | 51,342 | 21.1 GB | 1.3 GB | 3.9 GB | 3.6 min | 5 | 98.2% | 2.3 dB |
| The long round body, 10 GHz | 82,491 | 54.4 GB | 2.5 GB | 6.3 GB | 10.6 min | 8 | 98.5% | 2.7 dB |
| The finned rocket, 10 GHz | 134,580 | 144.9 GB | 5.1 GB | 11.4 GB | 27.4 min | 4 | 98.4% | 2.1 dB |

The time counts from the drawn mesh to the corrected fields. The round body is held against GHOST's exact answer, the rocket at 6 GHz against the cured equations on finer triangles (112,100 unknowns), and at 10 GHz against sides of 0.15 wavelengths, solved in quarters.

The finned rocket at 10 GHz, 1,448 looks, as the tab would solve it today and with everything above. Today's was solved in quarters, so that it fits:

| | Missed | Near the nose | More than 3 dB off | Within 3 dB | Within 1 dB | Most |
|---|---|---|---|---|---|---|
| Full Wave as it is, whole matrix of 145 GB | 48 | 39 | 36 | 97.4% | 87.1% | 14.7 dB |
| Cured and packed, 11.4 GB | 4 | 2 | 0 | 100.0% | 98.4% | 2.1 dB |

![Level and difference over azimuth for the finned rocket at 10 GHz](finned_rocket_10.png)

The long round body at 10 GHz, elevation 0, the hardest one:

![Level and difference over azimuth for the long round body at 10 GHz](round_body_10.png)

For the rocket at 6 GHz the tab tells 23 GB and about 13 minutes today, on three of four cores. Codex's solver took 8.0 minutes, 7.0 GB and several GB of disk for it, with 53,547 unknowns.

What it would take on a PC, told from the drawn skin ([`on_a_pc.py`](on_a_pc.py)). These are estimates: 32 GB with 26 GB free, four threads, and no finer triangles for the coating. A run takes 1.25 times the packed matrix, the rows of 1,024 unknowns in each thread, and 0.6 GB. That was right to 0.2 GB in all nine packed runs above. The highest frequency in GHz, bare / coated all over:

| | Whole matrix, as in GRIM | Packed | Packed, thin matrices in 16 bits | Memory for 10 GHz bare, in 16 bits |
|---|---|---|---|---|
| Finned rocket, 96 in | 6.0 / 4.1 | 11.6 / 7.2 | 13.8 / 8.7 | 12.6 GB |
| Four canards and four tail fins, 84 in | 5.7 / 3.8 | 11.2 / 6.7 | 13.4 / 8.2 | 13.5 GB |
| Straight wings and a tail, 96 in | 4.8 / 3.2 | 9.6 / 5.8 | 11.3 / 7.0 | 19.7 GB |
| Mid wings and tail fins, 100 in | 4.6 / 3.1 | 8.9 / 5.3 | 10.7 / 6.6 | 22.3 GB |
| The long round body, 84 in | 8.0 / 5.6 | 15.2 / 9.6 | 17.8 / 11.5 | 6.9 GB |

For the finned rocket at 10 GHz that is 12.6 GB told and 11.4 GB taken. It got 134,580 unknowns instead of the 146,626 told.

## Why no fast multipole method (FMM)?

An FMM makes the product of the matrix with a set of currents cheap, and it needs far less memory. It doesn't solve the equations. An iteration has to do that, from the start for each look and polarization. Full Wave solves directly, so every further look costs little: for the finned rocket at 10 GHz 23 minutes, and 3 more for 724 looks in both polarizations. How many steps an iteration (GMRES) needs for each of them instead ([`iteration_steps.py`](iteration_steps.py)), to a residual of 0.001, the middle of 16 and their range, with two aids:

| Finned rocket | Equations | Blocks of up to 256 unknowns solved exactly | All within half a wavelength solved exactly |
|---|---|---|---|
| 1.5 GHz, 5,526 unknowns | the electric one, as with the cures | over 500 | 56 (33 to 118) |
| | an even mix of electric and magnetic | 19 (17 to 22) | 8 (7 to 11) |
| 3 GHz, 16,341 unknowns | the electric one | not tried | over 350 (89 to over 350) |
| | an even mix of electric and magnetic | 18 (17 to 20) | 10 (9 to 13) |

- With the electric equation the number of steps grows with the frequency: 56 at 1.5 GHz, more than 350 at 3 GHz. Even if 56 were enough at 10 GHz, a step could take only 0.02 s to be as fast as the direct solution. I estimate that an FMM would take several times that for 134,580 unknowns on four cores.
- The even mix is quick, but it has the error of cause 3 at its largest. At 3 GHz, on the tab's triangles in quarters (`../accuracy_goal/mirrored.py … share=1`), 97.6% of the finned rocket's looks at -40 dBsm or more are within 3 dB of the finer reference and 73.1% within 1 dB, 13.0 dB at most. With the share of 0.01 these are 99.8%, 95.4% and 4.4 dB.
- Codex tried a simple FMM in its solver ([its results](https://github.com/14cole/20261028_GRIM/blob/codex/full-wave-solver/tools/FULL_WAVE/results/FMM.md)). A finned rocket at 1 GHz with 64 looks took 18.3 s, and 10.1 s solved directly.

It would be worth another look for bodies whose packed matrix doesn't fit, and then for few looks.

## How it would stand in GRIM

1. **Accuracy.** `native/full_wave.c`: the three points of [`three_points.diff`](three_points.diff), and the electric part alone where nothing else is asked for ([`electric_only.diff`](electric_only.diff)). `full_wave.py`: no `_SHARE` any more, the ringing currents cleared on bare skin (`Cleared` in [`ringing.py`](ringing.py), made after `factor` and used in `fields`), and `_LOSS` 0.3. The correction for the flat triangles: how far the drawn skin lies outside each triangle, at seven points, comes from `even_mesh.c`, which has the search tree for it (`nearest`); `System.fields` adds the rest from the cleared currents (`Corrected` in [`whole_body.py`](whole_body.py)).
2. **The packed matrix.** A module of its own, and a class beside `System` whose `fill` does nothing and whose `factor` does the work (`Compressed` in `whole_body.py`). `Plan` tells its memory from the drawn skin: how many unknowns each cut meets, times 2.3 for the rank ([`on_a_pc.py`](on_a_pc.py)), and what a run takes beside the packed matrix (above). Worth it from about 12,000 unknowns on. It needs 1 first, because with a share the matrix isn't its own transpose. One trap: SciPy's `lu_solve` adds one to the row numbers of the factors while it works and takes it off again. Two threads that solve with the same factors at the same time write outside their arrays, and the program ends. So each call needs its own copy of the row numbers (`lu_solved` in `packed_matrix.py`). Nothing in GRIM solves that way today.

## To repeat it

```
git -C CHECKOUT apply three_points.diff electric_only.diff      # and build the library: GRIM_Backend/po/calculation/native/build.py
python round_body.py make body.npy
python round_body.py exact CHECKOUT 6 exact.npz                 # coat=27.5+159j for a coated one
python flat_triangles.py CHECKOUT body.npy 6 nose=y side=0.22 share=0.004 out=found.npz
python packed_planes.py CHECKOUT body.npy 6 nose=y side=0.22 loss=0.3 tol=3e-4 out=found.npz
python whole_body.py CHECKOUT body.npy 6 nose=y loss=0.3 tol=1e-3 half at_once=4 threads=4 out=whole.npz
python round_body.py score exact.npz found.npz found_fixed.npz
python false_resonances.py CHECKOUT ../accuracy_goal/drawings/cad_canards.npy 1.5095
python partly_coated.py CHECKOUT disk=0.15,0.006 ghz=2.0306
python on_a_pc.py CHECKOUT 26 ../accuracy_goal/drawings/cad_canards.npy
python iteration_steps.py CHECKOUT ../accuracy_goal/drawings/cad_codex.npy 1.5
```

The first takes a `main` from 2027-01-01 on. Without `tol` the matrix is kept whole and has the share of the magnetic equation that `share` gives. With `tol` it is packed, has no share, and the ringing currents are cleared. For coated skin give the side that the tab takes (`finer_for` in `full_wave.py`); `side=tab` leaves that out but for `whole_body.py`. Files named `_fixed` hold the field corrected for the flat triangles. `at_once` is how many threads of `whole_body.py` solve parts of the body side by side; run it with `OPENBLAS_NUM_THREADS=1` then.
