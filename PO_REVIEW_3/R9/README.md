# R9 · Turning, mirroring and flipping diagonals

**The combined trial removed 22 changes over 3 dB in 308 turn, mirror and diagonal checks, but moving just two faces in the input order introduced a new 3.608 dB change.**

Run `bash PO_REVIEW_3/R9/run.sh` at the repository root on Linux with GRIM's dependencies. To rebuild the summaries and figures from the saved complex fields run `python -B PO_REVIEW_3/R9/score.py`.

[Every sampled level and difference](levels.csv) · [Gain and loss by mesh and polarization](summary.csv) · [By transformation](by_test.csv) · [Counts by depth](depth.csv) · [Changes on the original input](baseline.csv) · [Resource measurements](cost.csv)

## Test design

Codex built the [preprocessors](prepare.py) and the [comparison harness](solve.py) outside GRIM. Each calculation uses the unmodified `MeshShape` and `MeshBody.fields` at `c7edff98`, bare metal, automatic bounces and one worker. Every test uses 10 GHz and VV and HH in the radar basis. No fields are reused between the base and transformed solves.

- Turn both the mesh and azimuth through +33° about z. For the mirror test negate x and use 180° minus azimuth. For diagonals exchange disjoint, strictly convex coplanar triangle pairs using the [R2 procedure](../R2/regressions.py). The expected physical level change is exactly 0 dB in each case.
- The comparator is the same method's original cut. Depth uses the peak over its sampled azimuths at fixed polarization, frequency and elevation. The summary bins use stock depth, 10 dB wide, including the lower bound. Trial depths and the shift in the untransformed prediction are reported separately. Keep all weak levels. A stock-to-trial shift is a numerical change. Neither solve is an absolute electromagnetic reference.
- The [R11 fixtures](../../PO_REVIEW_2/R11/shapes.py) use original coordinates, before random pose and rounding. Their azimuths are 0°, 11°, 37°, 62°, 79.5°, 90°, 103°, 131°, 161°, 178°, 213°, 258°, 270°, 308°. The [example](../../GRIM_Backend/po/example/rocket.exo), converted from inches, uses 0°, 3°, 12°, 30°, 45°, 60°, 81°, 89°, 90°, 144°, 222°, 265°, 270°, 310°. These extra samples change the depth of some R2 examples.
- Mesh 39 and the example reproduce earlier failures. Meshes 101 and 136 were held out for the initial alignment and diagonal trials. They supply new field comparisons on a swept pair and two sets of panels. The mirror extension reuses those geometries. The four-solid mesh 39 has shared interfaces, so only the frame trials run on it.

| Mesh | Triangles | Solids | Elevation | Input diagonal flips |
|---|---:|---:|---:|---:|
| 39, irregular | 840 | 4 | 13° | — |
| Example | 3,664 | 1 | 60° | 1,082 |
| 101, irregular | 620 | 1 | 29° | 245 |
| 136, regular | 944 | 1 | 29° | 452 |

## Isolated numerical changes

**Horizontal alignment** (`align`). Compute the horizontal center and covariance by exact quadratic surface quadrature on the triangles. Rotate the longer end of the principal horizontal axis toward +y and rotate the look by the same amount. Round horizontal coordinates to multiples of 2⁻³² m and angles to 0.000000001°. Keep the vertical coordinate. Reject ambiguous axes, uncertain axial sign and rounded vertex collisions. A frame fixed for the entire mesh avoids choosing a new orientation as the look moves.

**Constrained diagonal exchange** (`planar`). The [earlier F6 experiment](https://github.com/14cole/20261028_GRIM/blob/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/integrity/REPORT.md) tried retriangulating whole flat regions. This trial changes only interior diagonals. It checks coplanarity by distance in both directions within 10⁻¹³ of the bounding-box diagonal and checks the connected patch against a plane within 10⁻¹². Project each patch by dropping the dominant normal coordinate. On an integer grid, use local Delaunay tests in that projection and resolve cocircular ties by vertex order. Reject nonconvex or nearly collinear exchanges. Verify each patch's boundary edges, vertices and area. Sort the faces and let GRIM orient the closed surface. The vertices themselves stay fixed. The `both` trial uses original coordinates to recognize planes, then the aligned coordinates to select the projected diagonals.

**Handedness** (`hand` with alignment, `signed` with both changes). Compare the aligned vertex set with its x reflection in lexicographic order. Pick the same representation and adjust the radar azimuth if the reflection wins. An exactly symmetric vertex set leaves an ambiguity. The fallback compares the supplied vertex order, which is vulnerable to reordering. This checks only co-polar levels. It gives no result for the sign of a cross-polar field.

## Outcome

For the [combined comparison](selected.csv), use `hand` for the multi-solid case and `signed` on the three single solids. All 308 paired levels then agreed at the recorded precision. This includes all [46 R2 comparisons](r2.csv). The extended runs reproduced both saved stock levels on every R2 row within 0.00000001 dB. Their seven original changes over 3 dB became zero.

| Test | Stock VV >3 dB | Stock HH >3 dB | Combined >3 dB | Recovered | Lost |
|---|---:|---:|---:|---:|---:|
| Turn | 2/56 | 5/56 | 0/112 | 7 | 0 |
| Mirror | 2/56 | 4/56 | 0/112 | 6 | 0 |
| Diagonal | 5/42 | 4/42 | 0/84 | 9 | 0 |

By stock depth the misses were 0/25 at 0–10 dB, 0/50 at 10–20, 0/98 at 20–30, 2/62 at 30–40, 9/49 at 40–50, 7/20 at 50–60 and 4/4 at 60–70. The two new shapes had 8/168 large shifts on stock, all on 101. Shape 136 had none with either method. These transformations reuse the same base levels and measure consistency. Their counts give no frequency of failure in ordinary use.

| Mesh | Test | Az / el | Pol | Stock original dBsm | Stock changed dBsm | Difference dB | Depth dB | Combined, both dBsm | Original shift dB |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| 39 | Turn | 79.5° / 13° | VV | −49.166 | −39.551 | +9.615 | 65.463 | −44.774 | +4.392 |
| 39 | Mirror | 79.5° / 13° | VV | −49.166 | −55.991 | −6.825 | 65.463 | −44.774 | +4.392 |
| Example | Turn | 222° / 60° | HH | −42.484 | −59.120 | −16.636 | 55.672 | −35.472 | +7.012 |
| Example | Diagonal | 270° / 60° | VV | −36.839 | −30.207 | +6.632 | 50.781 | −32.844 | +3.995 |
| 101 | Turn | 62° / 29° | HH | −40.312 | −32.800 | +7.512 | 51.169 | −33.812 | +6.500 |
| 101 | Mirror | 213° / 29° | HH | −41.866 | −46.363 | −4.497 | 52.723 | −49.422 | −7.556 |
| 101 | Diagonal | 213° / 29° | VV | −38.375 | −32.453 | +5.921 | 49.908 | −34.186 | +4.189 |

**Three costs to the result.**

1. **Untransformed answers changed.** On 10/112 distinct original levels the combined result moved by more than 3 dB. At 213°/29° HH on mesh 101, turning stock changed the level by only +0.076 dB. The trial moved its starting value by −7.556 dB. Mesh 39 started 21,056 tubes and after turning started 31,376. The frame trial used 21,062 for both. The same discrete calculation repeated twice cannot determine which value is physically correct.
2. **The isolated trials can regress.** [Alignment alone](turn.png) fixed all seven turn discrepancies. On mirrors it recovered four and lost two, leaving 4/112. [Planar exchange alone](diagonal.png) fixed all nine diagonal discrepancies. On mirrors of the single solids it recovered one and lost seven, taking 4/84 to 10/84. The largest trial change was −10.352 dB on mesh 101 at 213°/29° HH. [Both changes without handedness](both.png) still left 2/84 mirror discrepancies. [Adding handedness to alignment](mirror.png) resolved all six on the complete mirror cut.
3. **A new order dependency appeared.** The example's mirrored vertex sets tie. In the [adversarial control](tie.py) swapping just faces 0 and 26 changed stock by at most 0.000000000001 dB. The combined trial changed 1/28 levels by over 3 dB. At 89°/60° HH it gave −28.331 to −31.940 dBsm, −3.608 dB at 41.470 dB below the trial peak. [Every order comparison](order.csv). A symmetric shape needs a rule independent of serialization before using this approach.

## Cost and limits

Each row compares the same inputs. Each method ran once in a separate single-worker process. CPU totals include preprocessing, mesh setup, fields and polarization conversion. They exclude fixture generation, file output and the extra order test. The Linux RSS columns are process high-water marks through the last matched input. Small differences include host load and allocator variation.

| Method | Calls | Added preparation, CPU s | Stock → trial total CPU s | Stock → trial peak MiB |
|---|---:|---:|---:|---:|
| [Alignment](cost_align.csv) | 12 | 0.088 | 11.81 → 10.69 | 151.1 → 141.3 |
| [Planar exchange](cost_planar.csv) | 9 | 0.442 | 7.92 → 8.19 | 151.1 → 142.8 |
| [Both](cost_both.csv) | 12 | 0.750 | 11.32 → 10.43 | 151.1 → 142.4 |
| [Alignment and handedness](cost_hand.csv) | 12 | 0.145 | 11.81 → 9.91 | 151.1 → 141.7 |
| [All on single solids](cost_signed.csv) | 12 | 0.899 | 11.32 → 11.32 | 151.1 → 143.7 |

[Stock counts and costs](cost_stock.csv). Combining the three calls on mesh 39 with the 12 single-solid calls took 13.85 CPU s including 0.92 s of preparation, versus 14.35 CPU s stock. Mesh area agreed within a relative tolerance of 10⁻⁸ and component counts were unchanged. Timings cannot establish systematic savings.

**Decision.** Keep these as repeatability experiments. The extra order failure and the large changes to otherwise unchanged results rule out claiming a general correction. No accuracy improvement follows without a physical reference. Scope is limited to horizontal rigid turns, the specified reflection, bare closed surfaces and selected triangulations. Coating boundaries, open meshes, arbitrary three-axis rotations and geometry near the rounding thresholds were outside the test.

![Combined trial under rigid turns](final_turn.png)

![Combined trial under reflection](final_mirror.png)

![Combined trial under diagonal changes](signed.png)
