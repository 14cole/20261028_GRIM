# The 15 GHz twin stall and a 60 µm gap

**The dominant TE error on the 0.30 mm twin comes from representing the boundary trace opposite the other conductor's tips.** I reproduced the stall with Claude's code, changed solely integration accuracy at fixed collocation nodes, then changed solely the positions of points on the two facing edges. Just two new panel boundaries, at the projections of the opposing endpoints, reduced the TE error from 7.06e−5 to 3.17e−7. A 60 µm gap provided a more demanding independent test.

## Fixtures, method and reference

Both PEC rectangles retain their literal straight edges and are 40 mm tall. Their ends are offset by 5 mm, leaving 35 mm of facing length. For the 60 µm case I translated the right rectangle left by 0.24 mm, retaining the widths and length of overlap. At 15 GHz the free-space wavelength is 19.99 mm. The review ran the survey's TM combined field and direct TE plus extinction least squares, for 180 incidences (0, 2, …, 358°), with the same original polygon vertices and 64 interior rows (32 per body). All panel manipulations take place inside the mesher, so adding a smooth breakpoint leaves those interior constraints and the underlying shape fixed. Each fresh job retains complex TE and TM arrays in angular order.

Error is the maximum absolute complex field difference divided by the reference peak for that polarization. For the original gap I used the independent, refined 3,816-unknown Galerkin field in the sibling references study. Its denser controls and uncertainty are reported there. For the narrow gap, I constructed a separate Galerkin reference with both facing edges split at the projections, then resolved the corners and projections using a different polynomial basis and quadrature. The P3 ladders had 454, 602 and 798 panels. The last two differed by 1.82e−9 TE and 4.87e−10 TM. A different P2 reference on 890 panels differed from final P3 by 1.34e−7 and 4.22e−8. These checks indicate numerical precision; none is a rigorous bound. References, per-run gap geometry, complex fields and timing are in results/. All jobs used Linux and one BLAS thread on a contended four-core container. Times are diagnostic for that setting.

## What changed when only one factor moved?

| 15 GHz geometry and operation | Unknowns | TE error | TM error |
|---|---:|---:|---:|
| 0.30 mm, original order 8, depth 8 | 1,360 | 7.06e−5 | 3.50e−7 |
| Same nodes, near quadrature 32 → 64 | 1,360 | 7.06e−5 | 3.50e−7 |
| Same nodes, special integration radius 0.9 → 3 panel lengths | 1,360 | 7.06e−5 | 3.50e−7 |
| Double the base panel count on the two entire facing edges | 1,440 | 7.12e−5 | 3.15e−7 |
| Quadruple the base count on both faces | 1,600 | 1.97e−6 | 2.82e−7 |
| One additional panel boundary on each facing edge, opposite neighboring tip | 1,376 | 3.17e−7 | 3.21e−7 |
| Additional dyadic rings about the same two projections | 1,568 | 3.56e−7 | 3.21e−7 |
| Projected rings and 12 corner layers | 2,080 | 1.44e−8 | 7.25e−9 |
| Dyadic rings shifted 2.8 mm toward each nearby physical corner | 1,584 | 1.12e−6 | 3.21e−7 |
| 0.06 mm, original order 8, depth 8 | 1,360 | 4.70e−4 | 3.88e−7 |
| Same nodes, near quadrature 32 → 64 | 1,360 | 4.70e−4 | 3.88e−7 |
| One additional panel boundary on each facing edge opposite neighboring tip | 1,376 | 2.23e−6 | 3.19e−7 |
| Additional dyadic rings about the same two projections | 1,632 | 3.38e−7 | 3.19e−7 |
| Same projection grading plus 12 corner layers instead of 8 | 2,144 | 2.11e−8 | 7.32e−9 |
| Same graded mesh geometry, local polynomial order 10, near quadrature 48 | 2,680 | 6.70e−9 | 3.89e−9 |

Dropping the 64 extinction rows from the nominal stock order-8/depth-8 grid worsened TE error from 7.06e−5 to 3.53e−4. The plain boundary operator had condition number about 3,314. The added interior equations help on this fixture; their presence does not account for the residual floor on the unaligned grid. The original 0.30 mm twin TE field moved only 2.99e−11 when the integration order doubled, and 2.06e−10 when the radius for using the close rule increased. The 60 µm field moved 2.53e−8 when the integration order doubled, still much smaller than its baseline discrepancy of 4.70e−4. Claude's near rule already splits at the target projection and uses a fourth-power transformation to integrate interpolated layer densities. Increasing its quadrature cannot add degrees of freedom to resolve a density varying along the facing panel. At the original settings the projected tip lies strictly inside a 4 mm panel on the opposite face, about 13 gap widths for the nominal twin and 67 for the narrow one. A breakpoint there lets the approximating polynomial change independently on either side. The shifted-ring control also helped, with 208 more unknowns than the two-breakpoint mesh and 3.5 times the TE error. Sufficiently fine, unaligned meshes can work.

On this 60 µm fixture, increasing the corner depth became effective after the projections were resolved. The 2,144-node result agrees with refined P3 to 2.11e−8 TE, within the spread to the coarser P2 reference. The optional dyadic additions cover the nearby tangential distance from one base panel down to at most one third of the gap. That setting was chosen for this investigation. Its modest extra benefit on the 60 µm test does not establish an automatic production threshold.

## Acceptance and remaining limits

On the 60 µm body the (6,6) → (8,8) two-dimensional refinement had a TE change of 9.54e−4 and a fine TE error of 4.70e−4. The ratio 0.493 exceeds the largest 0.44 in Claude's 16 pairs. Both fields still meet 1e−3 in that example. At fixed order 8, increasing corner depth from 8 to 12 changed TE by only 3.33e−7 yet the finer TE error was 4.70e−4, a factor of 1,412. This would incorrectly pass either a 1e−4 or a 1e−5 mesh-change test. For (8,8) → (10,10) the TE ratio was 0.292. These data support continuing to vary order and depth for empirical checking. A change limit has no derived field-error bound. The held-out comparisons below are additional diagnostics.

On 2,000 new boundary points per facing edge, I evaluated the native TE trace equation using its solved trace interpolant and 48-point close quadrature. The nominal stock defects reached 0.0204 and 0.0156 (unit incident field); both maxima were about 1 mm from the projected endpoint on their respective edges. The two-breakpoint operation reduced the maxima to 0.00172 and 0.00120. The narrow stock defects peaked at the same locations, reaching 0.0664 and 0.0510. The two new breakpoints lowered them to 0.00254 and 0.00132. These sampled boundary defects indicate where to put resolution; their units and normalization differ from the far-field error. Coordinates, angle-max curves, and detector settings are included.

At 0.30 mm the single stock, two-breakpoint and projection-graded runs cost 27.2 s / 240 MiB, 17.2 s / 244 MiB and 19.6 s / 289 MiB. At 0.06 mm the respective costs were 30.5 s / 240 MiB, 36.1 s / 244 MiB and 41.7 s / 307 MiB. Shared CPU and varying contention preclude a speed ranking. The small nominal alignment change increases the matrix dimension just 1.18%. The survey uses a dense least-squares TE solve and calculates a dense condition estimate after each solve. Both are included in fresh Nyström job timing. Lossy/dielectric interfaces, nonparallel/curved/multiple gaps, junctions, polarization-dependent corner singularities, automatically selected targets, Windows and a physical 32 GB desktop need separate experiments. These two inputs identify a mesh construction rule worth testing prospectively; promoting it into production would require independent geometry detection, occlusion handling and validation on held-out inputs.

## Reproduction

Set GRIM_ROOT to a clean main 0ebf027. Set CLAUDE_TREE to Claude's 0914b0a tree (the audits layout is required) if it is not ../claude. For the one GHOST wrapper, STUDY_DIR may also specify the discretization-study path. Install the project pins; the research uses NumPy/SciPy. A fresh output directory is advisable because the scripts write results under their own directory. Run the reference study in ../references first for the original-gap independent reference. From this directory run:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash run.sh
bash extra.sh
python score.py
python verify.py
```

slot_case.py uses Claude's Bodies with controlled edits via the mesh or integration hook. trace_check.py holds out independent edge-evaluation points. ghost_slot.py creates the exact narrow-gap Galerkin mesh, runs GHOST P2/P3 and retains all angular fields. score.py independently recalculates the errors and pair shifts from complex arrays. The independently refined references quantify these fixed geometries. Choosing the physical mechanism and interventions after reading Claude's reported stall makes the remedial mesh study diagnostic.
